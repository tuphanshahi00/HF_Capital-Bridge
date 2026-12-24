from decimal import Decimal

from cryptography.fernet import Fernet
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.campaigns.models import Campaign, CampaignRewardTier
from apps.finance.models import DonationIntent
from .models import RewardOrder, RewardSurveyQuestion
from .serializers import BackerRewardOrderSerializer, CreatorRewardOrderSerializer
from .services import (
    create_reward_order_for_confirmed_donation,
    submit_shipping_address,
    submit_survey,
    update_fulfilment_status,
)


PASSWORD = "Bridge-Fulfilment-Test-Password-2026!"


def verified_user(email):
    user = User.objects.create_user(email=email, password=PASSWORD)
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at"])
    return user


class RewardOrderCreationTests(APITestCase):
    def setUp(self):
        self.creator = verified_user("fulfilment-creator@example.test")
        self.supporter = verified_user("fulfilment-supporter@example.test")
        self.campaign = Campaign.objects.create(
            creator=self.creator,
            title="Reward fulfilment test",
            slug="reward-fulfilment-test",
            short_description="A reward based campaign.",
            story="Campaign story.",
            campaign_model=Campaign.Model.REWARD,
            category="community",
            beneficiary_name="Community",
            goal_amount=Decimal("100000.00"),
            currency="NPR",
            status=Campaign.Status.ACTIVE,
            payment_eligibility=Campaign.PaymentEligibility.ENABLED,
        )
        self.tier = CampaignRewardTier.objects.create(
            campaign=self.campaign,
            title="Printed supporter pack",
            description="A printed pack.",
            amount=Decimal("1000.00"),
            requires_shipping=True,
            is_active=True,
        )
        self.donation = DonationIntent.objects.create(
            campaign=self.campaign,
            supporter=self.supporter,
            reward_tier=self.tier,
            amount=Decimal("1000.00"),
            currency="NPR",
            status=DonationIntent.Status.SUCCEEDED,
            idempotency_key="fulfilment-confirmed-donation-test",
            provider="esewa",
            provider_reference="ESEWA-ORDER-1000",
            confirmed_at=timezone.now(),
        )

    def test_reward_order_is_created_only_for_confirmed_reward_donation(self):
        order, created = create_reward_order_for_confirmed_donation(donation=self.donation)
        self.assertTrue(created)
        self.assertEqual(order.supporter_id, self.supporter.pk)
        self.assertEqual(order.campaign_id, self.campaign.pk)
        self.assertEqual(order.status, RewardOrder.Status.ADDRESS_REQUIRED)
        duplicate, created_again = create_reward_order_for_confirmed_donation(donation=self.donation)
        self.assertFalse(created_again)
        self.assertEqual(duplicate.pk, order.pk)

    def test_unconfirmed_donation_cannot_create_reward_order(self):
        self.donation.status = DonationIntent.Status.PENDING
        self.donation.confirmed_at = None
        self.donation.save(update_fields=["status", "confirmed_at", "updated_at"])
        with self.assertRaises(Exception):
            create_reward_order_for_confirmed_donation(donation=self.donation)
        self.assertEqual(RewardOrder.objects.count(), 0)


class RewardPrivateDataTests(RewardOrderCreationTests):
    @override_settings(PRIVATE_DATA_ENCRYPTION_KEY="")
    def test_private_fields_fail_closed_without_encryption_key(self):
        from django.core.exceptions import ImproperlyConfigured
        order, _ = create_reward_order_for_confirmed_donation(donation=self.donation)
        with self.assertRaises(ImproperlyConfigured):
            submit_shipping_address(
                order=order,
                supporter=self.supporter,
                address={
                    "recipient_name": "Asha", "address_line1": "Ward 4",
                    "city": "Banepa", "district": "Kavre", "phone": "+9779812345678",
                    "country": "Nepal",
                },
            )

    def test_shipping_data_is_encrypted_and_hidden_from_backer_serializer(self):
        key = Fernet.generate_key().decode("ascii")
        with override_settings(PRIVATE_DATA_ENCRYPTION_KEY=key):
            order, _ = create_reward_order_for_confirmed_donation(donation=self.donation)
            submitted = submit_shipping_address(
                order=order,
                supporter=self.supporter,
                address={
                    "recipient_name": "Asha", "address_line1": "Ward 4",
                    "city": "Banepa", "district": "Kavre", "phone": "+9779812345678",
                    "country": "Nepal",
                },
            )
            self.assertNotIn(b"Banepa", bytes(submitted.shipping_ciphertext))
            backer_data = BackerRewardOrderSerializer(submitted).data
            self.assertNotIn("shipping_address", backer_data)
            creator_data = CreatorRewardOrderSerializer(submitted).data
            self.assertEqual(creator_data["shipping_address"]["city"], "Banepa")

    def test_survey_validates_required_email_and_choice_values(self):
        key = Fernet.generate_key().decode("ascii")
        email_question = RewardSurveyQuestion.objects.create(
            campaign=self.campaign, reward_tier=self.tier, label="Contact email",
            field_type=RewardSurveyQuestion.FieldType.EMAIL, required=True, created_by=self.creator,
        )
        choice_question = RewardSurveyQuestion.objects.create(
            campaign=self.campaign, reward_tier=self.tier, label="Pack colour",
            field_type=RewardSurveyQuestion.FieldType.CHOICE,
            options=[{"value": "blue", "label": "Blue"}, {"value": "green", "label": "Green"}],
            required=True, created_by=self.creator,
        )
        with override_settings(PRIVATE_DATA_ENCRYPTION_KEY=key):
            order, _ = create_reward_order_for_confirmed_donation(donation=self.donation)
            from django.core.exceptions import ValidationError
            with self.assertRaises(ValidationError):
                submit_survey(order=order, supporter=self.supporter, answers={str(email_question.pk): "not-an-email", str(choice_question.pk): "red"})
            updated = submit_survey(order=order, supporter=self.supporter, answers={str(email_question.pk): "asha@example.test", str(choice_question.pk): "blue"})
            self.assertIsNotNone(updated.survey_ciphertext)
            self.assertIsNotNone(updated.survey_submitted_at)

    def test_reward_order_freezes_survey_questions_at_creation(self):
        first = RewardSurveyQuestion.objects.create(
            campaign=self.campaign, reward_tier=self.tier, label="Choose a colour",
            field_type=RewardSurveyQuestion.FieldType.CHOICE,
            options=[{"value": "blue", "label": "Blue"}, {"value": "green", "label": "Green"}],
            required=True, created_by=self.creator,
        )
        order, _ = create_reward_order_for_confirmed_donation(donation=self.donation)
        first.is_active = False
        first.save(update_fields=["is_active"])
        RewardSurveyQuestion.objects.create(
            campaign=self.campaign, reward_tier=self.tier, label="New question after order",
            field_type=RewardSurveyQuestion.FieldType.TEXT, required=False, created_by=self.creator,
        )
        serialized = BackerRewardOrderSerializer(order).data["survey_questions"]
        self.assertEqual(len(serialized), 1)
        self.assertEqual(serialized[0]["id"], str(first.pk))
        self.assertEqual(serialized[0]["label"], "Choose a colour")
        key = Fernet.generate_key().decode("ascii")
        with override_settings(PRIVATE_DATA_ENCRYPTION_KEY=key):
            submitted = submit_survey(order=order, supporter=self.supporter, answers={str(first.pk): "blue"})
        self.assertIsNotNone(submitted.survey_submitted_at)

    def test_new_order_with_no_questions_keeps_empty_survey_snapshot(self):
        order, _ = create_reward_order_for_confirmed_donation(donation=self.donation)
        RewardSurveyQuestion.objects.create(
            campaign=self.campaign, reward_tier=self.tier, label="Question added later",
            field_type=RewardSurveyQuestion.FieldType.TEXT, required=True, created_by=self.creator,
        )
        self.assertEqual(BackerRewardOrderSerializer(order).data["survey_questions"], [])

    def test_shipped_transition_requires_tracking_number(self):
        order, _ = create_reward_order_for_confirmed_donation(donation=self.donation)
        key = Fernet.generate_key().decode("ascii")
        with override_settings(PRIVATE_DATA_ENCRYPTION_KEY=key):
            order = submit_shipping_address(
                order=order,
                supporter=self.supporter,
                address={
                    "recipient_name": "Asha", "address_line1": "Ward 4",
                    "city": "Banepa", "district": "Kavre", "phone": "+9779812345678",
                    "country": "Nepal",
                },
            )
        order.status = RewardOrder.Status.READY_TO_SHIP
        order.save(update_fields=["status", "updated_at"])
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            update_fulfilment_status(order=order, actor=self.creator, next_status=RewardOrder.Status.SHIPPED)


class CreatorSurveyManagementAPITests(APITestCase):
    def setUp(self):
        self.creator = verified_user("survey-manager@example.test")
        self.other = verified_user("survey-outsider@example.test")
        self.reward_campaign = Campaign.objects.create(
            creator=self.creator,
            title="Reward Survey Campaign",
            slug="reward-survey-campaign",
            short_description="A reward campaign for survey management.",
            story="Campaign story.",
            campaign_model=Campaign.Model.REWARD,
            category="community",
            beneficiary_name="Community",
            goal_amount=Decimal("50000.00"),
            currency="NPR",
        )
        self.donation_campaign = Campaign.objects.create(
            creator=self.creator,
            title="Donation Only Campaign",
            slug="donation-only-campaign",
            short_description="A donation-only campaign.",
            story="Campaign story.",
            campaign_model=Campaign.Model.DONATION,
            category="community",
            beneficiary_name="Community",
            goal_amount=Decimal("50000.00"),
            currency="NPR",
        )

    def test_creator_survey_campaign_list_contains_only_manageable_reward_campaigns(self):
        self.client.force_authenticate(self.creator)
        response = self.client.get("/api/v1/fulfilment/creator/survey-campaigns/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([row["slug"] for row in response.data["results"]], [self.reward_campaign.slug])

    def test_creator_can_create_and_deactivate_campaign_survey_question(self):
        self.client.force_authenticate(self.creator)
        response = self.client.post(
            f"/api/v1/fulfilment/campaigns/{self.reward_campaign.slug}/survey-questions/",
            {"label": "Preferred pack size", "field_type": "choice", "options": ["Small", "Large"], "required": True},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        question_id = response.data["id"]
        self.assertEqual(response.data["options"][0]["value"], "Small")
        patch = self.client.patch(
            f"/api/v1/fulfilment/campaigns/{self.reward_campaign.slug}/survey-questions/{question_id}/",
            {"is_active": False},
            format="json",
        )
        self.assertEqual(patch.status_code, 200)
        self.assertFalse(patch.data["is_active"])

    def test_non_creator_cannot_list_or_create_survey_questions(self):
        self.client.force_authenticate(self.other)
        response = self.client.get("/api/v1/fulfilment/creator/survey-campaigns/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])
        create = self.client.post(
            f"/api/v1/fulfilment/campaigns/{self.reward_campaign.slug}/survey-questions/",
            {"label": "Preferred pack size", "field_type": "text", "required": False},
            format="json",
        )
        self.assertEqual(create.status_code, 403)

    def test_donation_campaign_cannot_accept_reward_survey_questions(self):
        self.client.force_authenticate(self.creator)
        response = self.client.post(
            f"/api/v1/fulfilment/campaigns/{self.donation_campaign.slug}/survey-questions/",
            {"label": "Preferred pack size", "field_type": "text", "required": False},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

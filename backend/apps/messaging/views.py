from django.db.models import Count, OuterRef, Q, Subquery
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsEmailVerified
from apps.campaigns.models import Campaign
from apps.campaigns.views import PUBLIC_CAMPAIGN_STATUSES
from .contact_filter import find_contact
from .models import Conversation, Message


def mine(user):
    return Conversation.objects.filter(Q(investor=user) | Q(campaign__creator=user))


def safe_name(user):
    name = user.display_name or ""
    return "Member" if not name or find_contact(name) else name


class ConversationsView(APIView):
    permission_classes = [IsEmailVerified]

    def get(self, request):
        last = Message.objects.filter(conversation=OuterRef("pk")).order_by("-id").values("body")[:1]
        qs = mine(request.user).select_related("campaign__creator", "investor").annotate(
            last=Subquery(last),
            unread=Count("messages", filter=Q(messages__read_at__isnull=True) & ~Q(messages__sender=request.user)),
        ).order_by("-updated_at")[:100]
        return Response({"results": [{
            "id": str(c.id), "campaign_title": c.campaign.title,
            "other_name": safe_name(c.campaign.creator if c.investor_id == request.user.pk else c.investor),
            "last": c.last or "", "unread": c.unread,
            "campaign_slug": c.campaign.slug, "updated_at": c.updated_at,
        } for c in qs]})

    def post(self, request):
        field = serializers.UUIDField()
        campaign_id = field.run_validation(request.data.get("campaign_id"))
        campaign = get_object_or_404(Campaign, pk=campaign_id, status__in=PUBLIC_CAMPAIGN_STATUSES)
        if campaign.creator_id == request.user.pk:
            raise ValidationError({"campaign_id": "You cannot message yourself."})
        convo, _ = Conversation.objects.get_or_create(campaign=campaign, investor=request.user)
        return Response({"id": str(convo.id)})


class MessagesView(APIView):
    permission_classes = [IsEmailVerified]
    throttle_scope = "message_send"

    def get_throttles(self):
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    def get(self, request, pk):
        convo = get_object_or_404(mine(request.user), pk=pk)
        convo.messages.filter(read_at__isnull=True).exclude(sender=request.user).update(read_at=timezone.now())
        rows = list(convo.messages.order_by("-id")[:200])[::-1]
        return Response({"results": [{"id": m.id, "body": m.body, "mine": m.sender_id == request.user.pk, "created_at": m.created_at, "read": m.read_at is not None} for m in rows]})

    def post(self, request, pk):
        convo = get_object_or_404(mine(request.user), pk=pk)
        body = str(request.data.get("body") or "").strip()
        if not body or len(body) > 2000:
            raise ValidationError({"body": "Write a message of up to 2000 characters."})
        found = find_contact(body)
        if not found and any(c.isdigit() for c in body):
            # Catch a number split over several messages.
            recent = list(convo.messages.filter(sender=request.user).order_by("-id").values_list("body", flat=True)[:5])[::-1]
            found = find_contact(" ".join(recent + [body]))
        if found:
            raise ValidationError({"body": f"Message not sent: it looks like it contains a {found}. Sharing contact details is not allowed."})
        m = Message.objects.create(conversation=convo, sender=request.user, body=body)
        convo.save(update_fields=["updated_at"])
        return Response({"id": m.id}, status=201)

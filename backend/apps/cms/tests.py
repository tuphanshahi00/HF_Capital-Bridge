import io
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import StaffRoleAssignment, User
from apps.adminops.models import AdminAuditEvent
from django.utils import timezone

from .models import CmsEntry, CmsMediaAsset

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


def make_user(email, role=None):
    user = User.objects.create_user(email=email, password="Str0ng-Passphrase-1!")
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at"])
    if role:
        boss = User.objects.filter(is_superuser=True).first() or User.objects.create_superuser(email="root@example.com", password="Str0ng-Passphrase-1!")
        StaffRoleAssignment.objects.create(user=user, role=role, granted_by=boss, reason="test grant for cms tests")
    return user


@override_settings(CMS_REQUIRE_INDEPENDENT_PUBLISH=True)
class CmsApiTests(APITestCase):
    def setUp(self):
        self.moderator = make_user("mod@example.com", "moderator")
        self.admin = make_user("admin@example.com", "administrator")
        self.admin2 = make_user("admin2@example.com", "administrator")
        self.member = make_user("member@example.com")
        self.blocks = [{"type": "hero", "title": "Build bridges", "cta_label": "Start", "cta_href": "#/discover"}]

    def create_page(self, slug="about", actor=None):
        self.client.force_login(actor or self.moderator)
        response = self.client.post("/api/v1/cms/manage/pages/", {"slug": slug, "title": "About us", "blocks": self.blocks}, format="json")
        self.assertEqual(response.status_code, 201, response.content)
        return response.data

    def test_member_and_anonymous_cannot_manage(self):
        self.assertEqual(self.client.get("/api/v1/cms/manage/pages/").status_code, 403)
        self.client.force_login(self.member)
        self.assertEqual(self.client.get("/api/v1/cms/manage/pages/").status_code, 403)
        self.assertEqual(self.client.post("/api/v1/cms/manage/pages/", {"slug": "x-page", "title": "Bad"}, format="json").status_code, 403)

    def test_draft_is_not_public_until_published(self):
        page = self.create_page()
        self.client.logout()
        self.assertEqual(self.client.get("/api/v1/cms/pages/about/").status_code, 404)
        self.client.force_login(self.moderator)
        r = self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/transition/", {"to": "in_review"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/transition/", {"to": "published"}, format="json").status_code, 403)
        self.client.force_login(self.admin)
        r = self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/transition/", {"to": "published"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.client.logout()
        public = self.client.get("/api/v1/cms/pages/about/")
        self.assertEqual(public.status_code, 200)
        self.assertEqual(public.data["blocks"][0]["title"], "Build bridges")
        self.assertNotIn("last_editor_name", public.data)

    def test_independent_publish_is_enforced(self):
        page = self.create_page("solo", actor=self.admin)
        self.client.force_login(self.admin)
        r = self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/transition/", {"to": "published"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.client.force_login(self.admin2)
        r = self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/transition/", {"to": "published"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_moderator_cannot_edit_live_content(self):
        page = self.create_page("live")
        self.client.force_login(self.admin2)
        self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/transition/", {"to": "published"}, format="json")
        self.client.force_login(self.moderator)
        r = self.client.patch(f"/api/v1/cms/manage/pages/{page['id']}/", {"title": "Changed live"}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_blocks_reject_unsafe_links_and_unknown_fields(self):
        self.client.force_login(self.moderator)
        bad_href = [{"type": "cta", "title": "x", "label": "go", "href": "javascript:alert(1)"}]
        r = self.client.post("/api/v1/cms/manage/pages/", {"slug": "evil", "title": "Evil page", "blocks": bad_href}, format="json")
        self.assertEqual(r.status_code, 400)
        bad_field = [{"type": "text", "body": "x", "html": "<script>"}]
        r = self.client.post("/api/v1/cms/manage/pages/", {"slug": "evil2", "title": "Evil page", "blocks": bad_field}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/api/v1/cms/manage/pages/", {"slug": "evil3", "title": "Evil page", "blocks": [{"type": "script"}]}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_revisions_restore_and_audit(self):
        page = self.create_page("history")
        self.client.patch(f"/api/v1/cms/manage/pages/{page['id']}/", {"title": "History v2"}, format="json")
        revisions = self.client.get(f"/api/v1/cms/manage/pages/{page['id']}/revisions/").data["results"]
        self.assertEqual([r["version"] for r in revisions], [2, 1])
        r = self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/revisions/1/restore/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["title"], "About us")
        self.assertEqual(r.data["version"], 3)
        actions = set(AdminAuditEvent.objects.values_list("action", flat=True))
        self.assertTrue({"cms.created", "cms.updated"} <= actions)

    def test_slug_unique_per_kind_and_frozen_when_published(self):
        page = self.create_page("same")
        r = self.client.post("/api/v1/cms/manage/pages/", {"slug": "same", "title": "Dup page", "blocks": self.blocks}, format="json")
        self.assertEqual(r.status_code, 400)
        r = self.client.post("/api/v1/cms/manage/articles/", {"slug": "same", "title": "Same slug article", "body": "Hello world"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.client.force_login(self.admin)
        self.client.post(f"/api/v1/cms/manage/pages/{page['id']}/transition/", {"to": "published"}, format="json")
        r = self.client.patch(f"/api/v1/cms/manage/pages/{page['id']}/", {"slug": "renamed"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_articles_public_list_and_detail(self):
        self.client.force_login(self.moderator)
        a = self.client.post("/api/v1/cms/manage/articles/", {"slug": "first-story", "title": "First story", "summary": "s", "body": "word " * 450, "category": "stories", "tags": ["Nepal", "nepal", "hope"]}, format="json")
        self.assertEqual(a.status_code, 201, a.content)
        self.assertEqual(a.data["tags"], ["hope", "nepal"])
        self.assertEqual(a.data["reading_minutes"], 2)
        self.client.force_login(self.admin)
        self.client.post(f"/api/v1/cms/manage/articles/{a.data['id']}/transition/", {"to": "published"}, format="json")
        self.client.logout()
        listing = self.client.get("/api/v1/cms/articles/?category=stories").data["results"]
        self.assertEqual(len(listing), 1)
        self.assertNotIn("body", listing[0])
        self.assertEqual(self.client.get("/api/v1/cms/articles/first-story/").status_code, 200)

    def test_page_rejects_body_and_article_rejects_blocks(self):
        self.client.force_login(self.moderator)
        self.assertEqual(self.client.post("/api/v1/cms/manage/pages/", {"slug": "p-body", "title": "Page body", "body": "x"}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/v1/cms/manage/articles/", {"slug": "a-blocks", "title": "Article blocks", "blocks": self.blocks}, format="json").status_code, 400)

    def test_cannot_publish_empty_content(self):
        self.client.force_login(self.moderator)
        a = self.client.post("/api/v1/cms/manage/articles/", {"slug": "empty-one", "title": "Empty one"}, format="json").data
        self.client.force_login(self.admin)
        r = self.client.post(f"/api/v1/cms/manage/articles/{a['id']}/transition/", {"to": "published"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_media_upload_validates_signature_and_serves_with_safe_headers(self):
        self.client.force_login(self.moderator)
        bad = SimpleUploadedFile("evil.png", b"<html><script>alert(1)</script>", content_type="image/png")
        self.assertEqual(self.client.post("/api/v1/cms/manage/media/", {"file": bad, "title": "x"}, format="multipart").status_code, 400)
        good = SimpleUploadedFile("hero.png", PNG, content_type="image/png")
        r = self.client.post("/api/v1/cms/manage/media/", {"file": good, "title": "Hero", "alt_text": "A bridge"}, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        self.client.logout()
        served = self.client.get(r.data["url"])
        self.assertEqual(served.status_code, 200)
        self.assertEqual(served["X-Content-Type-Options"], "nosniff")
        self.assertEqual(served["Content-Type"], "image/png")
        b"".join(served.streaming_content)
        CmsMediaAsset.objects.get(pk=r.data["id"]).file.delete(save=False)

    def test_me_reports_capabilities(self):
        self.client.force_login(self.moderator)
        self.assertEqual(self.client.get("/api/v1/cms/manage/me/").data, {"can_edit": True, "can_publish": False})
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get("/api/v1/cms/manage/me/").data["can_publish"], True)

    def test_delete_requires_admin_and_non_live(self):
        page = self.create_page("deleteme")
        self.assertEqual(self.client.delete(f"/api/v1/cms/manage/pages/{page['id']}/").status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.delete(f"/api/v1/cms/manage/pages/{page['id']}/").status_code, 204)
        self.assertFalse(CmsEntry.objects.filter(pk=page["id"]).exists())

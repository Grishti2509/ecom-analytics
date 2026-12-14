import tempfile

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from .models import Dataset

DEMO = settings.BASE_DIR / "data" / "demo" / "demo_orders.csv"
PASSWORD = "pw-for-tests"


class BaseTestCase(TestCase):
    """Creates one analyst and one viewer before every test."""

    def setUp(self):
        analyst_group = Group.objects.create(name="Analyst")
        viewer_group = Group.objects.create(name="Viewer")
        self.analyst = User.objects.create_user("analyst", password=PASSWORD)
        self.analyst.groups.add(analyst_group)
        self.viewer = User.objects.create_user("viewer", password=PASSWORD)
        self.viewer.groups.add(viewer_group)


class AccessTests(BaseTestCase):
    def test_login_required(self):
        response = self.client.get("/")
        self.assertRedirects(
            response, "/accounts/login/?next=/", fetch_redirect_response=False
        )

    def test_viewer_cannot_open_upload(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get("/upload/").status_code, 403)

    def test_analyst_can_open_upload(self):
        self.client.force_login(self.analyst)
        self.assertEqual(self.client.get("/upload/").status_code, 200)

    def test_viewer_cannot_switch_to_demo(self):
        self.client.force_login(self.viewer)
        self.assertEqual(self.client.get("/use-demo/").status_code, 403)


class PageTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.viewer)

    def test_overview_shows_demo_dataset(self):
        response = self.client.get("/")
        self.assertContains(response, "Demo dataset (synthetic)")

    def test_filters_narrow_the_list(self):
        response = self.client.get("/reorder/?flag=Reorder+now&abc=A")
        rows = response.context["rows"]
        self.assertGreater(len(rows), 0)
        for r in rows:
            self.assertEqual(r["flag"], "Reorder now")
            self.assertEqual(r["abc"], "A")

    def test_csv_matches_the_page(self):
        query = "?flag=At+risk"
        page = self.client.get("/reorder/" + query)
        export = self.client.get("/reorder/export.csv" + query)
        self.assertTrue(export["Content-Type"].startswith("text/csv"))
        lines = export.content.decode().strip().splitlines()
        self.assertTrue(lines[0].startswith("sku,class,flag"))
        self.assertEqual(len(lines) - 1, len(page.context["rows"]))

    def test_unknown_product_is_404(self):
        self.assertEqual(self.client.get("/product/NOPE/").status_code, 404)

    def test_product_page_and_chart(self):
        sku = self.client.get("/reorder/").context["rows"][0]["sku"]
        self.assertEqual(self.client.get(f"/product/{sku}/").status_code, 200)
        chart = self.client.get(f"/charts/demand/{sku}.png")
        self.assertEqual(chart.status_code, 200)
        self.assertEqual(chart["Content-Type"], "image/png")
        self.assertTrue(chart.content.startswith(b"\x89PNG"))


class UploadTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        # Save uploaded files in a temporary folder, not your real uploads/
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(override_settings(MEDIA_ROOT=tmp))
        self.client.force_login(self.analyst)

    def test_file_with_missing_columns_is_rejected(self):
        bad = SimpleUploadedFile(
            "bad.csv", b"a,b\n1,2\n", content_type="text/csv")
        response = self.client.post("/upload/", {"file": bad})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Missing columns")
        self.assertEqual(Dataset.objects.count(), 0)

    def test_upload_becomes_the_shared_dataset(self):
        good = SimpleUploadedFile(
            "demo.csv", DEMO.read_bytes(), content_type="text/csv"
        )
        response = self.client.post("/upload/", {"file": good})
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertTrue(Dataset.objects.get().is_active)

        # A different user (the viewer) now sees the uploaded dataset too
        self.client.logout()
        self.client.force_login(self.viewer)
        self.assertContains(self.client.get("/"), "Uploaded: demo.csv")

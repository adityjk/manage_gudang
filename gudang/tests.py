from datetime import date, timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Barang


def make_barang(nama="Indomie", kadaluarsa_tahun=1, halal=True, stok=10):
    return Barang.objects.create(
        nama=nama,
        tempat_produksi="PT Indofood",
        halal=halal,
        tanggal_kadaluarsa=date.today() + timedelta(days=365 * kadaluarsa_tahun),
        stok=stok,
    )


class BarangModelTests(TestCase):
    def test_kadaluarsa_false_for_a_future_date(self):
        self.assertFalse(make_barang().kadaluarsa)

    def test_kadaluarsa_true_for_a_past_date(self):
        barang = Barang.objects.create(
            nama="Susu",
            tempat_produksi="Ultra",
            halal=True,
            tanggal_kadaluarsa=date.today() - timedelta(days=1),
            stok=1,
        )
        self.assertTrue(barang.kadaluarsa)


class AccessTests(TestCase):
    def setUp(self):
        self.pekerja = User.objects.create_user("pekerja", password="x")
        self.pekerja.userprofile.role = "pekerja"
        self.pekerja.userprofile.save()

        self.viewer = User.objects.create_user("viewer", password="x")

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse("daftar_barang"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_viewer_cannot_open_the_add_form(self):
        self.client.force_login(self.viewer)
        response = self.client.get(reverse("tambah_barang"))
        self.assertRedirects(response, reverse("daftar_barang"))

    def test_viewer_cannot_delete(self):
        barang = make_barang()
        self.client.force_login(self.viewer)
        response = self.client.post(reverse("hapus_barang", args=[barang.id]))
        self.assertRedirects(response, reverse("daftar_barang"))
        self.assertTrue(Barang.objects.filter(id=barang.id).exists())

    def test_delete_requires_post(self):
        barang = make_barang()
        self.client.force_login(self.pekerja)
        response = self.client.get(reverse("hapus_barang", args=[barang.id]))
        self.assertEqual(response.status_code, 405)
        self.assertTrue(Barang.objects.filter(id=barang.id).exists())


class BarangViewTests(TestCase):
    def setUp(self):
        self.pekerja = User.objects.create_user("pekerja", password="x")
        self.pekerja.userprofile.role = "pekerja"
        self.pekerja.userprofile.save()
        self.client.force_login(self.pekerja)

    def test_list_renders_and_marks_halal(self):
        make_barang(nama="Indomie", halal=True)
        response = self.client.get(reverse("daftar_barang"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Indomie")
        self.assertContains(response, "Halal")

    def test_add_form_opens_on_get(self):
        response = self.client.get(reverse("tambah_barang"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "form")

    def test_add_creates_the_item(self):
        response = self.client.post(
            reverse("tambah_barang"),
            {
                "nama": "Beras",
                "tempat_produksi": "CV Tani",
                "halal": "on",
                "tanggal_kadaluarsa": (date.today() + timedelta(days=90)).isoformat(),
                "stok": 25,
            },
        )
        self.assertRedirects(response, reverse("daftar_barang"))
        self.assertTrue(Barang.objects.filter(nama="Beras", stok=25).exists())

    def test_invalid_form_re_renderes_instead_of_dropping_the_input(self):
        response = self.client.post(reverse("tambah_barang"), {"nama": "", "stok": -1})
        self.assertEqual(response.status_code, 200)

    def test_delete_removes_the_item(self):
        barang = make_barang()
        response = self.client.post(reverse("hapus_barang", args=[barang.id]))
        self.assertRedirects(response, reverse("daftar_barang"))
        self.assertFalse(Barang.objects.filter(id=barang.id).exists())

    def test_expired_items_sort_first(self):
        make_barang(nama="Segar")
        expired = Barang.objects.create(
            nama="Basi",
            tempat_produksi="X",
            halal=False,
            tanggal_kadaluarsa=date.today() - timedelta(days=5),
            stok=1,
        )
        response = self.client.get(reverse("daftar_barang"))
        daftar = list(response.context["barang_list"])
        self.assertEqual(daftar[0].id, expired.id)

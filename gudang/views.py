from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import BarangForm
from .models import Barang


def _can_edit(user):
    """Only the 'pekerja' role may change stock; admin and viewer are read-only."""
    profile = getattr(user, "userprofile", None)
    return profile is not None and profile.role == "pekerja"


@login_required
def daftar_barang(request):
    # Expired first (True before False), then the nearest expiry: the warehouse
    # wants to see what to pull off the shelf before anything else.
    barang_list = sorted(Barang.objects.all(), key=lambda b: (not b.kadaluarsa, b.tanggal_kadaluarsa))
    return render(
        request,
        "gudang/daftar_barang.html",
        {"barang_list": barang_list, "user_role": getattr(request.user.userprofile, "role", None)},
    )


@login_required
def tambah_barang(request):
    if not _can_edit(request.user):
        return redirect("daftar_barang")

    if request.method == "POST":
        form = BarangForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("daftar_barang")
    else:
        form = BarangForm()

    return render(request, "gudang/form_barang.html", {"form": form, "edit_mode": False})


@login_required
def edit_barang(request, barang_id):
    if not _can_edit(request.user):
        return redirect("daftar_barang")

    barang = get_object_or_404(Barang, id=barang_id)
    if request.method == "POST":
        form = BarangForm(request.POST, instance=barang)
        if form.is_valid():
            form.save()
            return redirect("daftar_barang")
    else:
        form = BarangForm(instance=barang)

    return render(request, "gudang/form_barang.html", {"form": form, "edit_mode": True})


@login_required
@require_POST
def hapus_barang(request, barang_id):
    if not _can_edit(request.user):
        return redirect("daftar_barang")

    get_object_or_404(Barang, id=barang_id).delete()
    return redirect("daftar_barang")

from django.db import models
from django.contrib.auth.models import AbstractUser


class CoSo(models.Model):
    ten_co_so = models.CharField(max_length=100)
    dia_diem = models.CharField(max_length=255)
    mo_ta = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.ten_co_so


class NguoiDung(AbstractUser):
    first_name = None
    last_name = None
    ROLE_CHOICES = [
        ('ADMIN', 'Admin'),
        ('MANAGER', 'Manager'),
        ('STAFF', 'Staff'),
    ]

    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('LOCKED', 'Locked'),
    ]

    ho_ten = models.CharField(max_length=100)

    vai_tro = models.CharField(max_length=20, choices=ROLE_CHOICES)

    trang_thai = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ACTIVE'
    )

    co_so = models.ForeignKey(
        CoSo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username


class CaTruc(models.Model):

    ten_ca = models.CharField(max_length=50)

    gio_bat_dau = models.TimeField()
    gio_ket_thuc = models.TimeField()

    co_so = models.ForeignKey(CoSo, on_delete=models.CASCADE)

    tao_boi = models.ForeignKey(NguoiDung, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return self.ten_ca


class PhanCa(models.Model):

    STATUS_CHOICES = [
        ('DA_PHAN', 'Đã phân'),
        ('CHO_XAC_NHAN', 'Chờ xác nhận'),
        ('HOAN_THANH', 'Hoàn thành'),
    ]

    ngay_truc = models.DateField()

    trang_thai = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='DA_PHAN'
    )

    ca = models.ForeignKey(CaTruc, on_delete=models.CASCADE)

    nhan_vien = models.ForeignKey(NguoiDung, on_delete=models.CASCADE)

    class Meta:
        unique_together = ['ngay_truc', 'ca', 'nhan_vien']

    def __str__(self):
        return f"{self.nhan_vien} - {self.ca} - {self.ngay_truc}"


class XinDoiCa(models.Model):

    STATUS_CHOICES = [
        ('CHO_NGUOI_NHAN', 'Chờ người nhận'),
        ('TU_CHOI', 'Từ chối'),
        ('CHO_ADMIN', 'Chờ admin duyệt'),
        ('DA_DUYET', 'Đã duyệt'),
        ('DA_HUY', 'Đã hủy'),
    ]
    
    phan_ca = models.ForeignKey(PhanCa, on_delete=models.CASCADE)

    nguoi_xin = models.ForeignKey(
        NguoiDung,
        related_name="doi_ca_gui",
        on_delete=models.CASCADE
    )
    ca_muon_doi = models.ForeignKey(
        PhanCa,
        on_delete=models.CASCADE,
        related_name="ca_doi",
        null=True
    )
    nguoi_doi = models.ForeignKey(
        NguoiDung,
        related_name="doi_ca_nhan",
        on_delete=models.CASCADE
    )

    ly_do = models.TextField(null=True, blank=True)  # 🔥 thêm

    trang_thai = models.CharField(max_length=30, choices=STATUS_CHOICES)

    ngay_gui = models.DateTimeField(auto_now_add=True)
    ngay_phan_hoi = models.DateTimeField(null=True, blank=True)

    nguoi_duyet = models.ForeignKey(
        NguoiDung,
        related_name="doi_ca_duyet",
        on_delete=models.SET_NULL,
        null=True
    )

class XinNghiCa(models.Model):

    STATUS_CHOICES = [
        ("CHO_DUYET", "Chờ duyệt"),
        ("CHAP_NHAN", "Chấp nhận"),
        ("TU_CHOI", "Từ chối"),
        ('DA_HUY', 'Đã hủy'),
    ]

    trang_thai = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="CHO_DUYET"
    )

    phan_ca = models.ForeignKey(
        PhanCa,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    nhan_vien = models.ForeignKey(NguoiDung, on_delete=models.CASCADE)
    ly_do = models.CharField(max_length=255)
    ngay_ca = models.DateField(null=True, blank=True)
    ten_ca = models.CharField(max_length=100, null=True, blank=True)
    ngay_gui = models.DateTimeField(auto_now_add=True)
    ngay_duyet = models.DateTimeField(null=True, blank=True)
    tu_ngay = models.DateField(null=True, blank=True)
    den_ngay = models.DateField(null=True, blank=True)
    nguoi_duyet = models.ForeignKey(
        NguoiDung,
        related_name="nghi_ca_duyet",
        on_delete=models.SET_NULL,
        null=True
    )


class PasswordReset(models.Model):

    user = models.ForeignKey(NguoiDung, on_delete=models.CASCADE)

    token = models.CharField(max_length=255)

    expired_at = models.DateTimeField()

    used = models.BooleanField(default=False)

    def __str__(self):
        return f"Reset password {self.user}"


class ThongBao(models.Model):

    tieu_de = models.CharField(max_length=255)

    noi_dung = models.TextField()

    co_so = models.ForeignKey(
        CoSo,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    nguoi_tao = models.ForeignKey(NguoiDung, on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.tieu_de
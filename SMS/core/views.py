from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from .models import *
from django.contrib.auth.hashers import make_password
from django.contrib.auth import update_session_auth_hash
from django.http import JsonResponse
from django.contrib import messages
from django.contrib.auth import authenticate
from django.shortcuts import render,redirect,get_object_or_404
from datetime import datetime, timedelta, date
from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse

# ================= LOGIN =================
def login_view(request):

    if request.method == "POST":

        username_or_email = request.POST.get("username")
        password = request.POST.get("password")

        # nếu nhập email thì tìm username tương ứng
        try:
            user_obj = NguoiDung.objects.get(email=username_or_email)
            username = user_obj.username
        except NguoiDung.DoesNotExist:
            username = username_or_email

        user = authenticate(request, username=username, password=password)

        if user is not None:

            if user.trang_thai == "LOCKED":
                return render(request, "login.html", {
                    "error": "Tài khoản đã bị khóa"
                })

            login(request, user)
            return redirect("thongbao")

        else:
            return render(request, "login.html", {
                "error": "Sai tài khoản hoặc mật khẩu"
            })

    return render(request, "login.html")

# ================= LOGOUT =================
@login_required
def logout_view(request):

    logout(request)

    return redirect("login")

# ================= THÔNG BÁO =================
def thongbao(request):

    coso_list = CoSo.objects.all()

    user = request.user

    if user.vai_tro == "ADMIN":

        thongbao_list = ThongBao.objects.all().order_by("-created_at")

    else:

        thongbao_list = ThongBao.objects.filter(
            models.Q(co_so=user.co_so) | models.Q(co_so=None)
        ).order_by("-created_at")
    paginator = Paginator(thongbao_list,6)

    page = request.GET.get("page")

    thongbao_page = paginator.get_page(page)

    return render(
        request,
        "thongbao.html",
        {
            "coso_list":coso_list,
            "thongbao_page":thongbao_page
        }
    )
def thongbao_detail(request,id):

    tb = ThongBao.objects.get(id=id)

    return render(
        request,
        "thongbao_detail.html",
        {"tb":tb}
    )
def add_thongbao(request):

    if request.method == "POST":

        tieu_de = request.POST.get("tieu_de")
        noi_dung = request.POST.get("noi_dung")
        coso_id = request.POST.get("co_so")

        if coso_id == "all":

            ThongBao.objects.create(
                tieu_de=tieu_de,
                noi_dung=noi_dung,
                co_so=None,
                nguoi_tao=request.user
            )

        else:

            ThongBao.objects.create(
                tieu_de=tieu_de,
                noi_dung=noi_dung,
                co_so_id=coso_id,
                nguoi_tao=request.user
            )

        return redirect("/thongbao/?success=1")

    return redirect("/thongbao/")
def edit_thongbao(request):

    if request.method == "POST":

        id = request.POST.get("id")
        tieu_de = request.POST.get("tieu_de")
        noi_dung = request.POST.get("noi_dung")

        tb = ThongBao.objects.get(id=id)

        tb.tieu_de = tieu_de
        tb.noi_dung = noi_dung
        tb.save()

        return redirect("/thongbao/?success=1")

    return redirect("/thongbao/")
def delete_thongbao(request, id):

    tb = ThongBao.objects.get(id=id)
    tb.delete()

    return redirect("/thongbao/?success=1")

# ================= QUẢN LÝ CA =================
@login_required
def quanlyca(request):

    if request.user.vai_tro not in ["ADMIN","MANAGER"]:
        return HttpResponseForbidden()

    coso_id = request.GET.get("coso")

    if request.user.vai_tro == "ADMIN" and not coso_id:
        first_coso = CoSo.objects.first()
        if first_coso:
            coso_id = first_coso.id

    if request.user.vai_tro == "ADMIN":

        ca_list = CaTruc.objects.filter(
            co_so_id=coso_id
        ).order_by("gio_bat_dau")

        coso_list = CoSo.objects.all()

    else:

        coso_id = request.user.co_so.id

        ca_list = CaTruc.objects.filter(
            co_so=request.user.co_so
        ).order_by("gio_bat_dau")

        coso_list = None

    return render(request,"admin/quanlyca.html",{
    "ca_list":ca_list,
    "coso_list":coso_list,
    "selected_coso":coso_id,
    "ca_times":[
        {
            "start":ca.gio_bat_dau.strftime("%H:%M"),
            "end":ca.gio_ket_thuc.strftime("%H:%M"),
            "name":ca.ten_ca
        }
        for ca in ca_list
    ]
})

@login_required
def add_ca(request):

    if request.method == "POST":

        ten = request.POST.get("ten_ca")
        start = request.POST.get("gio_bat_dau")
        end = request.POST.get("gio_ket_thuc")

        start = datetime.strptime(start,"%H:%M").time()
        end = datetime.strptime(end,"%H:%M").time()

        if request.user.vai_tro == "ADMIN":
            coso = request.POST.get("co_so")
        else:
            coso = request.user.co_so.id

        # check trùng tên
        if CaTruc.objects.filter(co_so_id=coso,ten_ca=ten).exists():
            return redirect(f"/quan-ly-ca/?coso={coso}&error=name")

        ca_list = CaTruc.objects.filter(co_so_id=coso)

        # check trùng giờ
        for ca in ca_list:

            if not (end <= ca.gio_bat_dau or start >= ca.gio_ket_thuc):
                return redirect(f"/quan-ly-ca/?coso={coso}&error=time")

        CaTruc.objects.create(
            ten_ca=ten,
            gio_bat_dau=start,
            gio_ket_thuc=end,
            co_so_id=coso,
            tao_boi=request.user
        )

        return redirect(f"/quan-ly-ca/?coso={coso}&success=1")

@login_required
def edit_ca(request,ca_id):

    ca = get_object_or_404(CaTruc,id=ca_id)

    if request.method == "POST":

        ten = request.POST.get("ten_ca")
        start = request.POST.get("gio_bat_dau")
        end = request.POST.get("gio_ket_thuc")

        start = datetime.strptime(start,"%H:%M").time()
        end = datetime.strptime(end,"%H:%M").time()

        coso = ca.co_so.id

        # check trùng tên
        if CaTruc.objects.filter(
            co_so=ca.co_so,
            ten_ca=ten
        ).exclude(id=ca.id).exists():

            return redirect(f"/quan-ly-ca/?coso={coso}&error=name")

        ca_list = CaTruc.objects.filter(
            co_so_id=coso
        ).exclude(id=ca.id)

        # check trùng giờ
        for c in ca_list:

            if not (end <= c.gio_bat_dau or start >= c.gio_ket_thuc):
                return redirect(f"/quan-ly-ca/?coso={coso}&error=time")

        ca.ten_ca = ten
        ca.gio_bat_dau = start
        ca.gio_ket_thuc = end

        ca.save()

        return redirect(f"/quan-ly-ca/?coso={coso}&success=1")

@login_required
def delete_ca(request,ca_id):

    ca = get_object_or_404(CaTruc,id=ca_id)

    coso = ca.co_so.id

    ca.delete()

    return redirect(f"/quan-ly-ca/?coso={coso}&success=1")

# ================= PHÂN CA =================
def phanca(request):

    # ===== LẤY TUẦN (ISO CHUẨN) =====
    week = request.GET.get("week")

    if week:
        year, week_num = week.split("-W")
        year = int(year)
        week_num = int(week_num)
    else:
        today = date.today()
        year, week_num, _ = today.isocalendar()

    start_week = datetime.fromisocalendar(year, week_num, 1).date()
    end_week = start_week + timedelta(days=6)

    days = [start_week + timedelta(days=i) for i in range(7)]

    # ===== TUẦN TRƯỚC / SAU =====
    prev_year, prev_week, _ = (start_week - timedelta(days=7)).isocalendar()
    next_year, next_week, _ = (start_week + timedelta(days=7)).isocalendar()

    week_prev = f"{prev_year}-W{prev_week:02d}"
    week_next = f"{next_year}-W{next_week:02d}"

    # format cho input week
    week_value = f"{year}-W{week_num:02d}"

    # ===== CHỌN CƠ SỞ =====
    coso_list = CoSo.objects.all()
    coso_id = request.GET.get("coso")

    if request.user.vai_tro == "ADMIN":
        if coso_id:
            coso_id = int(coso_id)
        else:
            coso_id = coso_list.first().id if coso_list.exists() else None

        nhan_vien = NguoiDung.objects.filter(
            vai_tro="STAFF",
            co_so_id=coso_id
        )
    else:
        coso_id = request.user.co_so_id

        nhan_vien = NguoiDung.objects.filter(
            vai_tro="STAFF",
            co_so_id=coso_id
        )

    # ===== LẤY CA TRỰC =====
    phan_ca = PhanCa.objects.filter(
        ngay_truc__range=[start_week, end_week],
        ca__co_so_id=coso_id
    ).select_related('ca', 'nhan_vien')

    ca_list = CaTruc.objects.filter(co_so_id=coso_id)

    # map màu / thứ tự ca
    ca_map = {ca.id: i+1 for i, ca in enumerate(ca_list)}

    # ===== NHÂN VIÊN ĐÃ CÓ CA =====
    nhan_vien_co_ca = PhanCa.objects.filter(
        ngay_truc__range=[start_week, end_week],
        ca__co_so_id=coso_id
    ).values_list("nhan_vien_id", flat=True).distinct()

    context = {
        "nhan_vien": nhan_vien,
        "days": days,
        "phan_ca": phan_ca,
        "ca_list": ca_list,
        "coso_list": coso_list,
        "coso_id": coso_id,
        "week_prev": week_prev,
        "week_next": week_next,
        "week_value": week_value,
        "nhan_vien_co_ca": list(nhan_vien_co_ca),
        "ca_map": ca_map,
        "start_week": start_week,
        "end_week": end_week,
    }

    return render(request, "admin/phanca.html", context)

def sua_ca(request):

    if request.method == "POST":

        nhan_vien = request.POST.get("nhan_vien")
        ngay = request.POST.get("ngay")
        ca_ids = request.POST.getlist("ca")

        # xóa ca cũ
        PhanCa.objects.filter(
            nhan_vien_id=nhan_vien,
            ngay_truc=ngay
        ).delete()

        # tạo ca mới
        for ca in ca_ids:

            PhanCa.objects.create(
                nhan_vien_id=nhan_vien,
                ca_id=ca,
                ngay_truc=ngay,
                trang_thai="DA_PHAN"
            )
    week = request.POST.get("week")
    coso = request.POST.get("coso")
    return redirect(f"/phan-ca/?week={week}&coso={coso}")

def phan_ca_tuan(request):

    if request.method == "POST":

        nhan_vien_ids = request.POST.getlist("nhan_vien")
        ca_ids = request.POST.getlist("ca")
        days = request.POST.getlist("days")

        trung_ca = []

        for nv in nhan_vien_ids:
            for ngay_str in days:

                ngay = date.fromisoformat(ngay_str)

                for ca in ca_ids:

                    if PhanCa.objects.filter(
                        nhan_vien_id=nv,
                        ca_id=ca,
                        ngay_truc=ngay
                    ).exists():
                        thu_map = {
                            "Monday": "Thứ 2",
                            "Tuesday": "Thứ 3",
                            "Wednesday": "Thứ 4",
                            "Thursday": "Thứ 5",
                            "Friday": "Thứ 6",
                            "Saturday": "Thứ 7",
                            "Sunday": "Chủ nhật",
                        }
                        nv_obj = NguoiDung.objects.get(id=nv)
                        ca_obj = CaTruc.objects.get(id=ca)
                        thu = thu_map[ngay.strftime('%A')]
                        trung_ca.append(
                            f"{nv_obj.ho_ten} - {thu} ({ngay.strftime('%d/%m/%Y')}) - {ca_obj.ten_ca}"
                        )

        # 🔴 nếu có trùng → KHÔNG tạo gì cả
        if trung_ca:
            return JsonResponse({
                "status": "error",
                "message": trung_ca
            })

        # ✅ nếu không trùng → mới tạo
        for nv in nhan_vien_ids:
            for ngay_str in days:

                ngay = date.fromisoformat(ngay_str)

                for ca in ca_ids:
                    PhanCa.objects.create(
                        nhan_vien_id=nv,
                        ca_id=ca,
                        ngay_truc=ngay,
                        trang_thai="DA_PHAN"
                    )

        return JsonResponse({
            "status": "success",
            "message": "<br>".join(trung_ca)
        })
def copy_tuan_truoc(request):

    week = request.GET.get("week")
    coso = request.GET.get("coso")
    mode = request.GET.get("mode", "replace")

    if not week:
        return redirect("/phan-ca/")

    if not coso:
        return redirect(f"/phan-ca/?week={week}")

    year, week_num = week.split("-W")
    year = int(year)
    week_num = int(week_num)

    start_week = datetime.fromisocalendar(year, week_num, 1).date()

    prev_week = start_week - timedelta(days=7)

    old_shifts = PhanCa.objects.filter(
        ngay_truc__range=[prev_week, prev_week + timedelta(days=6)],
        nhan_vien__co_so_id=coso
    )

    if mode == "replace":
        PhanCa.objects.filter(
            ngay_truc__range=[start_week, start_week + timedelta(days=6)],
            nhan_vien__co_so_id=coso
        ).delete()

    for shift in old_shifts:

        new_day = shift.ngay_truc + timedelta(days=7)

        if mode == "add":
            if not PhanCa.objects.filter(
                nhan_vien=shift.nhan_vien,
                ca=shift.ca,
                ngay_truc=new_day
            ).exists():

                PhanCa.objects.create(
                    nhan_vien=shift.nhan_vien,
                    ca=shift.ca,
                    ngay_truc=new_day,
                    trang_thai="DA_PHAN"
                )
        else:
            PhanCa.objects.create(
                nhan_vien=shift.nhan_vien,
                ca=shift.ca,
                ngay_truc=new_day,
                trang_thai="DA_PHAN"
            )

    return redirect(f"/phan-ca/?week={week}&coso={coso}")

def sua_ca_hang_loat(request):

    if request.method == "POST":

        nhan_vien_ids = request.POST.getlist("nhan_vien")
        days = request.POST.getlist("days")
        ca_ids = request.POST.getlist("ca")

        # 🔥 ƯU TIÊN tuần trong modal
        week_input = request.POST.get("week_input")
        week = week_input if week_input else request.POST.get("week")

        year, week_num = week.split("-W")
        year = int(year)
        week_num = int(week_num)

        start_week = datetime.fromisocalendar(year, week_num, 1).date()

        for nv in nhan_vien_ids:
            for ngay_str in days:

                # 🔥 FIX: map ngày về đúng tuần đã chọn
                # lấy thứ (0-6) từ ngày gửi lên
                old_date = date.fromisoformat(ngay_str)
                weekday = old_date.weekday()

                ngay = start_week + timedelta(days=weekday)

                # xóa
                PhanCa.objects.filter(
                    nhan_vien_id=nv,
                    ngay_truc=ngay
                ).delete()

                # tạo lại
                for ca in ca_ids:
                    PhanCa.objects.create(
                        nhan_vien_id=nv,
                        ca_id=ca,
                        ngay_truc=ngay,
                        trang_thai="DA_PHAN"
                    )

    coso = request.POST.get("coso")

    return redirect(f"/phan-ca/?week={week}&coso={coso}")

# ================= DUYỆT YÊU CẦU =================
@login_required
def duyet_yeu_cau(request):
    co_so_id = request.GET.get("co_so")

    # ADMIN → chọn cơ sở
    if request.user.vai_tro == "ADMIN":
        danh_sach_co_so = CoSo.objects.all()

        if co_so_id:
            # 🔥 CHỜ DUYỆT
            doi_ca_cho = XinDoiCa.objects.filter(
                trang_thai="CHO_ADMIN",
                nguoi_xin__co_so_id=co_so_id
            )
            nghi_ca_cho = XinNghiCa.objects.filter(
                trang_thai="CHO_DUYET",
                nhan_vien__co_so_id=co_so_id
            )

            # 🔥 ĐÃ XỬ LÝ
            doi_ca_da = XinDoiCa.objects.filter(
                nguoi_xin__co_so_id=co_so_id
            ).exclude(trang_thai="CHO_ADMIN")

            nghi_ca_da = XinNghiCa.objects.filter(
                nhan_vien__co_so_id=co_so_id
            ).exclude(trang_thai="CHO_DUYET")

        else:
            # 🔥 CHỜ DUYỆT
            doi_ca_cho = XinDoiCa.objects.filter(trang_thai="CHO_ADMIN")
            nghi_ca_cho = XinNghiCa.objects.filter(trang_thai="CHO_DUYET")

            # 🔥 ĐÃ XỬ LÝ
            doi_ca_da = XinDoiCa.objects.exclude(
                trang_thai="CHO_ADMIN"
            ).order_by("-ngay_phan_hoi")

            nghi_ca_da = XinNghiCa.objects.exclude(
                trang_thai="CHO_DUYET"
            ).order_by("-ngay_duyet")

        return render(request, "admin/duyet_yeu_cau.html", {
            "doi_ca": doi_ca_cho,
            "nghi_ca": nghi_ca_cho,
            "doi_ca_da": doi_ca_da,
            "nghi_ca_da": nghi_ca_da,
            "danh_sach_co_so": danh_sach_co_so,
            "co_so_id": co_so_id
        })
  

    # MANAGER → chỉ cơ sở mình
    else:
        # 🔥 CHỜ DUYỆT
        doi_ca = XinDoiCa.objects.filter(
            trang_thai="CHO_ADMIN",
            nguoi_xin__co_so=request.user.co_so
        ).order_by("-ngay_phan_hoi")
        nghi_ca = XinNghiCa.objects.filter(
            trang_thai="CHO_DUYET",
            nhan_vien__co_so=request.user.co_so
        ).order_by("-ngay_duyet")

        # 🔥 ĐÃ XỬ LÝ (THÊM 2 DÒNG NÀY)
        doi_ca_da = XinDoiCa.objects.filter(
            nguoi_xin__co_so=request.user.co_so
        ).exclude(trang_thai="CHO_ADMIN")

        nghi_ca_da = XinNghiCa.objects.filter(
            nhan_vien__co_so=request.user.co_so
        ).exclude(trang_thai="CHO_DUYET")

        danh_sach_co_so = None

    return render(request, "admin/duyet_yeu_cau.html", {
        "doi_ca": doi_ca,
        "nghi_ca": nghi_ca,
        "doi_ca_da": doi_ca_da,
        "nghi_ca_da": nghi_ca_da,
        "danh_sach_co_so": danh_sach_co_so,
        "co_so_id": co_so_id
    })
def chap_nhan_doi_ca(request, id):
    yc = get_object_or_404(XinDoiCa, id=id)

    if request.user.vai_tro not in ["ADMIN", "MANAGER"]:
        return HttpResponseForbidden()

    # check cơ sở
    if request.user.vai_tro == "MANAGER":
        if yc.nguoi_xin.co_so != request.user.co_so:
            return HttpResponseForbidden()

    if yc.trang_thai != "CHO_ADMIN":
        return redirect("/duyet-yeu-cau/")

    ca_a = yc.phan_ca
    ca_b = yc.ca_muon_doi

    # swap
    temp = ca_a.nhan_vien
    ca_a.nhan_vien = ca_b.nhan_vien
    ca_b.nhan_vien = temp

    ca_a.save()
    ca_b.save()

    yc.trang_thai = "DA_DUYET"
    yc.nguoi_duyet = request.user
    yc.ngay_phan_hoi = timezone.now()
    yc.save()

    return redirect("/duyet-yeu-cau/")
def tu_choi_doi_ca(request, id):
    yc = XinDoiCa.objects.get(id=id)

    yc.trang_thai = "TU_CHOI"
    yc.nguoi_duyet = request.user
    yc.ngay_phan_hoi = timezone.now()
    yc.save()

    return redirect("/duyet-yeu-cau/")
def chap_nhan_nghi_ca(request, id):

    if request.user.vai_tro not in ["ADMIN", "MANAGER"]:
        return JsonResponse({"status": "error", "message": "Không có quyền"})

    yc = get_object_or_404(XinNghiCa, id=id)

    # check cơ sở cho manager
    if request.user.vai_tro == "MANAGER":
        if yc.nhan_vien.co_so != request.user.co_so:
            return JsonResponse({"status": "error", "message": "Sai cơ sở"})

    if yc.trang_thai != "CHO_DUYET":
        return JsonResponse({"status": "error", "message": "Đã xử lý"})

    phan_ca = yc.phan_ca
    if phan_ca:
        yc.ngay_ca = phan_ca.ngay_truc
        yc.ten_ca = phan_ca.ca.ten_ca

    # ✅ cập nhật đơn TRƯỚC
    yc.trang_thai = "CHAP_NHAN"
    yc.nguoi_duyet = request.user
    yc.ngay_duyet = timezone.now()
    yc.phan_ca = None
    yc.save()

    # ✅ SAU ĐÓ mới xóa ca
    if phan_ca:
        phan_ca.delete()

    return JsonResponse({
        "status": "success",
        "new_status": "Đã duyệt"
    })
def tu_choi_nghi_ca(request, id):

    if request.user.vai_tro not in ["ADMIN", "MANAGER"]:
        return JsonResponse({"status": "error"})

    yc = get_object_or_404(XinNghiCa, id=id)

    yc.trang_thai = "TU_CHOI"
    yc.nguoi_duyet = request.user
    yc.ngay_duyet = timezone.now()
    yc.save()

    return JsonResponse({
        "status": "success",
        "new_status": "Từ chối"
    })

# ================= NGƯỜI DÙNG =================
@login_required
def nguoidung(request):

    user = request.user
    coso_id = request.GET.get("coso", "")
    role = request.GET.get("role", "")
    search = request.GET.get("search", "")

    # QUERYSET GỐC
    if user.vai_tro == "ADMIN":

        if coso_id:
            user_queryset = NguoiDung.objects.filter(co_so_id=coso_id).order_by("-id")
        else:
            user_queryset = NguoiDung.objects.all().order_by("-id")

        coso_list = CoSo.objects.all()

    elif user.vai_tro == "MANAGER":

        user_queryset = NguoiDung.objects.filter(
            co_so=user.co_so
        ).exclude(vai_tro="ADMIN").order_by("-id")   # chặn admin

        coso_list = CoSo.objects.filter(id=user.co_so.id)

    else:
        return HttpResponseForbidden()
    if role:
        if user.vai_tro == "MANAGER" and role == "ADMIN":
            user_queryset = user_queryset.none()   # không cho lọc admin
        else:
            user_queryset = user_queryset.filter(vai_tro=role)
    if search:
        user_queryset = user_queryset.filter(
            ho_ten__icontains=search
        ) | user_queryset.filter(
            email__icontains=search
        )

    # PHÂN TRANG
    paginator = Paginator(user_queryset, 10)

    page_number = request.GET.get("page")

    users = paginator.get_page(page_number)

    context = {

        "users": users,
        "coso_list": coso_list,
        "selected_coso": coso_id,
        "selected_role": role,

        # THỐNG KÊ (dùng queryset gốc)
        "total_users": user_queryset.count(),
        "total_admin": user_queryset.filter(vai_tro="ADMIN").count(),
        "total_manager": user_queryset.filter(vai_tro="MANAGER").count(),
        "total_staff": user_queryset.filter(vai_tro="STAFF").count(),
        "locked_users": user_queryset.filter(trang_thai="LOCKED").count(),
    }

    return render(request, "admin/nguoidung.html", context)

def add_user(request):

    if request.method == "POST":

        ho_ten = request.POST.get("ho_ten","").strip()
        email = request.POST.get("email","").strip()
        vai_tro = request.POST.get("vai_tro")
        co_so = request.POST.get("co_so")
        # ❌ manager không được tạo admin
        if request.user.vai_tro == "MANAGER" and vai_tro == "ADMIN":
            messages.error(request, "Bạn không có quyền tạo Admin")
            return redirect("/nguoidung/?error=1")
        if not ho_ten or not email:
            messages.error(request,"Vui lòng nhập đầy đủ thông tin")
            return redirect("/nguoidung/?error=1")

        if NguoiDung.objects.filter(email=email).exists():
            messages.error(request,"Email đã tồn tại")
            return redirect("/nguoidung/?error=1")

        NguoiDung.objects.create(
            username=email,
            email=email,
            ho_ten=ho_ten,
            vai_tro=vai_tro,
            co_so_id=co_so,
            password=make_password("123456"),
            trang_thai="ACTIVE"
        )

        messages.success(request,"Thêm người dùng thành công")
        return redirect(get_redirect_url(request))

    return redirect("nguoidung")
@login_required
def edit_user(request, user_id):

    user = get_object_or_404(NguoiDung, id=user_id)
    # ❌ manager không được sửa thành admin
    if request.user.vai_tro == "MANAGER" and request.POST.get("vai_tro") == "ADMIN":
        messages.error(request, "Không thể gán quyền Admin")
        return redirect(get_redirect_url(request))
    if request.method == "POST":

        user.ho_ten = request.POST.get("ho_ten")
        user.email = request.POST.get("email")
        user.vai_tro = request.POST.get("vai_tro")
        user.co_so_id = request.POST.get("co_so")

        user.save()

    return redirect(get_redirect_url(request))

@login_required
def lock_user(request, user_id):

    user = get_object_or_404(NguoiDung, id=user_id)

    if user.trang_thai == "ACTIVE":
        user.trang_thai = "LOCKED"
    else:
        user.trang_thai = "ACTIVE"

    user.save()

    return redirect(get_redirect_url(request))

@login_required
def reset_password(request, user_id):

    user = get_object_or_404(NguoiDung, id=user_id)

    if request.method == "POST":

        new_pass = request.POST.get("password")

        user.password = make_password(new_pass)
        user.save()

    return redirect(get_redirect_url(request))

@login_required
def delete_user(request, user_id):

    user = get_object_or_404(NguoiDung, id=user_id)

    user.delete()

    return redirect(get_redirect_url(request))
def check_email(request):

    email = request.GET.get("email")

    exists = NguoiDung.objects.filter(email=email).exists()

    return JsonResponse({"exists": exists})
def get_redirect_url(request):
    # Lấy query từ URL (kể cả khi là POST)
    query_string = request.META.get("QUERY_STRING", "")

    if query_string:
        return f"/nguoidung/?{query_string}&success=1"
    else:
        return "/nguoidung/?success=1"
# ================= CƠ SỞ =================
# DANH SÁCH CƠ SỞ
@login_required
def coso(request):

    search = request.GET.get("search","")

    coso_list = CoSo.objects.annotate(
        nhanvien_count=Count("nguoidung")
    )

    from django.db.models import Q

    if search:
        coso_list = coso_list.filter(
            Q(ten_co_so__icontains=search) |
            Q(dia_diem__icontains=search)
        )

    paginator = Paginator(coso_list, 5)
    page = request.GET.get("page")

    coso_list = paginator.get_page(page)

    total_coso = CoSo.objects.count()

    total_staff = CoSo.objects.annotate(
        nv=Count("nguoidung")
    ).aggregate(
        tong=Sum("nv")
    )["tong"] or 0

    return render(request,"admin/coso.html",{
        "coso_list":coso_list,
        "total_coso":total_coso,
        "total_staff":total_staff,
        "search":search
    })
# THÊM CƠ SỞ
@login_required
def add_coso(request):

    if request.method == "POST":

        ten = request.POST.get("ten_co_so","").strip()
        diachi = request.POST.get("dia_diem","").strip()

        # Không cho bỏ trống
        if not ten or not diachi:
            return redirect("/co-so/?error=empty")

        # Check trùng tên
        if CoSo.objects.filter(ten_co_so__iexact=ten).exists():
            return redirect("/co-so/?error=ten")

        # Check trùng địa chỉ
        if CoSo.objects.filter(dia_diem__iexact=diachi).exists():
            return redirect("/co-so/?error=diachi")

        CoSo.objects.create(
            ten_co_so=ten,
            dia_diem=diachi
        )

        search = request.GET.get("search","")
        page = request.GET.get("page","")

        return redirect(f"/co-so/?search={search}&page={page}&success=1")

    return redirect("coso")

# SỬA CƠ SỞ
@login_required
def edit_coso(request, coso_id):

    coso = get_object_or_404(CoSo, id=coso_id)

    search = request.GET.get("search","")
    page = request.GET.get("page","")

    if request.method == "POST":

        ten = request.POST.get("ten_co_so")
        diachi = request.POST.get("dia_diem")

        # check trùng tên
        if CoSo.objects.filter(ten_co_so__iexact=ten).exclude(id=coso_id).exists():

            return redirect(
                f"/co-so/?search={search}&page={page}&edit_error=ten&ten={ten}&diachi={diachi}"
            )

        # check trùng địa chỉ
        if CoSo.objects.filter(dia_diem__iexact=diachi).exclude(id=coso_id).exists():

            return redirect(
                f"/co-so/?search={search}&page={page}&edit_error=diachi&ten={ten}&diachi={diachi}"
            )

        coso.ten_co_so = ten
        coso.dia_diem = diachi
        coso.save()

        return redirect(f"/co-so/?search={search}&page={page}&success=1")

    return redirect(f"/co-so/?search={search}&page={page}")

# XOÁ CƠ SỞ
@login_required
def delete_coso(request, coso_id):

    coso = get_object_or_404(CoSo, id=coso_id)
    
    page = request.GET.get("page","")
    search = request.GET.get("search","")

    coso.delete()

    return redirect(f"/co-so/?page={page}&search={search}&success=1")

# SEARCH REALTIME
def search_coso(request):

    search = request.GET.get("q","")

    coso = CoSo.objects.annotate(
        nhanvien_count=Count("nguoidung")
    )

    if search:
        coso = coso.filter(
            ten_co_so__icontains=search
        )

    data = []

    for i,c in enumerate(coso,1):
        data.append({
            "stt":i,
            "id":c.id,
            "ten":c.ten_co_so,
            "diachi":c.dia_diem,
            "nhanvien":c.nhanvien_count
        })

    return JsonResponse(data,safe=False)

# CHECK TRÙNG
def check_coso(request):

    ten = request.GET.get("ten","").strip()
    diachi = request.GET.get("diachi","").strip()

    ten_exists = False
    diachi_exists = False

    if ten:
        id = request.GET.get("id")

        query = CoSo.objects.all()

        if id:
            query = query.exclude(id=id)

        ten_exists = query.filter(
            ten_co_so__iexact=ten
        ).exists()

        diachi_exists = query.filter(
            dia_diem__iexact=diachi
        ).exists()

    if diachi:

        id = request.GET.get("id")

        query = CoSo.objects.all()

        if id:
            query = query.exclude(id=id)

        diachi_exists = query.filter(
            dia_diem__iexact=diachi
        ).exists()

    return JsonResponse({
        "ten_exists":ten_exists,
        "diachi_exists":diachi_exists
    })

# ================= HỒ SƠ =================
@login_required
def hoso(request):

    return render(
        request,
        "admin/hoso.html",
        {"user": request.user}
    )
@login_required
def update_profile(request):

    if request.method == "POST":

        user = request.user

        username = request.POST.get("username").strip()
        ho_ten = request.POST.get("ho_ten").strip()
        email = request.POST.get("email").strip()

        # check username trùng
        if NguoiDung.objects.filter(username=username).exclude(id=user.id).exists():
            return redirect("/ho-so/?error=username")

        # check email trùng
        if NguoiDung.objects.filter(email=email).exclude(id=user.id).exists():
            return redirect("/ho-so/?error=email")

        user.username = username
        user.ho_ten = ho_ten
        user.email = email

        user.save()

        return redirect("/ho-so/?success=1")

    return redirect("/ho-so/")
@login_required
def change_password(request):

    if request.method == "POST":

        user = request.user

        old_password = request.POST.get("old_password")
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")

        # check mật khẩu cũ
        if not user.check_password(old_password):
            return redirect("/ho-so/?error=old")

        # mật khẩu mới không được giống cũ
        if user.check_password(new_password):
            return redirect("/ho-so/?error=same")

        # check confirm
        if new_password != confirm_password:
            return redirect("/ho-so/?error=confirm")

        user.set_password(new_password)
        user.save()

        # giữ đăng nhập sau khi đổi mật khẩu
        update_session_auth_hash(request, user)

        return redirect("/ho-so/?success=1")

    return redirect("/ho-so/")

# ================= LỊCH CỦA TÔI =================
@login_required
def lich_cua_toi(request):

    if request.user.vai_tro != "STAFF":
        return HttpResponseForbidden("Bạn không có quyền")

    week = request.GET.get("week")

    if week:
        year, week_num = week.split("-W")
        year = int(year)
        week_num = int(week_num)
    else:
        today = datetime.today()
        year, week_num, _ = today.isocalendar()

    start_date = datetime.fromisocalendar(year, week_num, 1).date()
    end_date = start_date + timedelta(days=6)

    # format lại cho input week
    week = f"{year}-W{week_num:02d}"

    # prev / next tuần
    prev_year, prev_week, _ = (start_date - timedelta(days=7)).isocalendar()
    next_year, next_week, _ = (start_date + timedelta(days=7)).isocalendar()

    prev_week = f"{prev_year}-W{prev_week:02d}"
    next_week = f"{next_year}-W{next_week:02d}"

    # lấy dữ liệu
    lich = PhanCa.objects.filter(
        nhan_vien=request.user,
        ngay_truc__range=[start_date, end_date]
    ).select_related("ca")

    # map tuần (tránh lỗi KeyError)
    lich_map = {}
    for i in range(7):
        day = start_date + timedelta(days=i)
        lich_map[day] = []

    for pc in lich:
        if pc.ngay_truc in lich_map:
            lich_map[pc.ngay_truc].append(pc)

    # thống kê
    total_shift = lich.count()
    total_hours = sum([
        (pc.ca.gio_ket_thuc.hour - pc.ca.gio_bat_dau.hour)
        for pc in lich
    ])
    off_days = sum([1 for d in lich_map if not lich_map[d]])

    return render(request, "staff/lich_cua_toi.html", {
        "week": week,
        "start_date": start_date,
        "end_date": end_date,
        "lich_map": lich_map,
        "today": datetime.today().date(),
        "prev_week": prev_week,
        "next_week": next_week,
        "total_shift": total_shift,
        "total_hours": total_hours,
        "off_days": off_days,
    })

# ================= YÊU CẦU CỦA TÔI =================
def yeu_cau_cua_toi(request):
    user = request.user

    doi_ca_gui = XinDoiCa.objects.filter(nguoi_xin=user).order_by("-ngay_gui")
    doi_ca_nhan = XinDoiCa.objects.filter(nguoi_doi=user).order_by("-ngay_gui")
    nghi_ca_list = XinNghiCa.objects.filter(nhan_vien=user).order_by("-ngay_gui")

    # 🔥 LẤY CA CỦA USER
    danh_sach_ca = PhanCa.objects.filter(
        nhan_vien__co_so=user.co_so
    ).select_related("ca", "nhan_vien")

    # 🔥 LẤY NHÂN VIÊN CÙNG CƠ SỞ
    danh_sach_nhan_vien = NguoiDung.objects.filter(
        co_so=user.co_so,
        vai_tro="STAFF"
    ).exclude(id=user.id)

    context = {
        "doi_ca_gui": doi_ca_gui,
        "doi_ca_nhan": doi_ca_nhan,
        "nghi_ca_list": nghi_ca_list,
        "danh_sach_ca": danh_sach_ca,
        "danh_sach_nhan_vien": danh_sach_nhan_vien,

        "count_doi_ca": doi_ca_gui.count(),
        "count_nghi_ca": nghi_ca_list.count(),
        "count_cho": doi_ca_gui.filter(trang_thai="CHO_DUYET").count()
                    + nghi_ca_list.filter(trang_thai="CHO_DUYET").count(),
        "today": date.today(),
        "min_date": date.today() + timedelta(days=2)
    }

    return render(request, "staff/yeu_cau_cua_toi.html", context)

def chap_nhan_tu_nguoi_nhan(request, id):
    yc = XinDoiCa.objects.get(id=id)

    # chỉ người được đổi mới được bấm
    if request.user != yc.nguoi_doi:
        return HttpResponseForbidden()

    yc.trang_thai = "CHO_ADMIN"
    yc.ngay_phan_hoi = timezone.now()
    yc.save()

    return redirect("yeu_cau_cua_toi")
def tu_choi_tu_nguoi_nhan(request, id):
    yc = XinDoiCa.objects.get(id=id)

    if request.user != yc.nguoi_doi:
        return HttpResponseForbidden()

    yc.trang_thai = "TU_CHOI"
    yc.ngay_phan_hoi = timezone.now()
    yc.save()

    return redirect("yeu_cau_cua_toi")
def gui_doi_ca(request):
    if request.method == "POST":

        phan_ca = PhanCa.objects.get(id=request.POST.get("phan_ca"))
        ca_muon_doi = PhanCa.objects.get(id=request.POST.get("ca_muon_doi"))
        nguoi_doi = NguoiDung.objects.get(id=request.POST.get("nguoi_doi"))

        # ================= VALIDATE =================

        # 🔥 1. Không được tự đổi với mình
        if nguoi_doi == request.user:
            return HttpResponse("Không thể đổi với chính mình")

        # 🔥 2. Phải cùng cơ sở
        if phan_ca.nhan_vien.co_so != nguoi_doi.co_so:
            return HttpResponseForbidden("Khác cơ sở")

        # 🔥 3. Phải cùng ngày
        if phan_ca.ngay_truc != ca_muon_doi.ngay_truc:
            return HttpResponse("Phải cùng ngày")

        # 🔥 4. Không được đổi cùng ca
        if phan_ca.ca_id == ca_muon_doi.ca_id:
            return HttpResponse("Không thể đổi cùng ca")

        # 🔥 5. Ca muốn đổi phải thuộc người được chọn
        if ca_muon_doi.nhan_vien != nguoi_doi:
            return HttpResponse("Người này không có ca bạn chọn")

        # 🔥 6. Không cho duplicate request
        if XinDoiCa.objects.filter(
            nguoi_xin=request.user,
            phan_ca=phan_ca,
            ca_muon_doi=ca_muon_doi,
            trang_thai__in=["CHO_NGUOI_NHAN", "CHO_ADMIN"]
        ).exists():
            return HttpResponse("Bạn đã gửi yêu cầu rồi")

        # ================= CREATE =================

        XinDoiCa.objects.create(
            nguoi_xin=request.user,
            phan_ca=phan_ca,
            ca_muon_doi=ca_muon_doi,
            nguoi_doi=nguoi_doi,
            ly_do=request.POST.get("ly_do"),
            trang_thai="CHO_NGUOI_NHAN"
        )

    return redirect("yeu_cau_cua_toi")

def gui_nghi_ca(request):
    if request.method == "POST":
        loai = request.POST.get("type")
        ly_do = request.POST.get("ly_do")

        # ================= NGHỈ THEO CA =================
        if loai == "ca":
            phan_ca_id = request.POST.get("phan_ca")

            if not phan_ca_id:
                messages.error(request, "Vui lòng chọn ca!")
                return redirect("yeu_cau_cua_toi")
            phan_ca = PhanCa.objects.get(id=phan_ca_id) 
            XinNghiCa.objects.create(
                nhan_vien=request.user,
                phan_ca=phan_ca,
                ngay_ca=phan_ca.ngay_truc,          # ✅ FIX
                ten_ca=phan_ca.ca.ten_ca,
                ly_do=ly_do,
                trang_thai="CHO_DUYET"
            )

        # ================= NGHỈ THEO NGÀY =================
        elif loai == "ngay":
            tu_ngay = request.POST.get("tu_ngay")
            den_ngay = request.POST.get("den_ngay")

            if not tu_ngay or not den_ngay:
                messages.error(request, "Vui lòng chọn đầy đủ ngày!")
                return redirect("yeu_cau_cua_toi")

            tu = datetime.strptime(tu_ngay, "%Y-%m-%d")
            den = datetime.strptime(den_ngay, "%Y-%m-%d")

            # 🔥 validate số ngày (tối đa 3 ngày)
            if (den - tu).days + 1 > 3:
                messages.error(request, "Chỉ được nghỉ tối đa 3 ngày!")
                return redirect("yeu_cau_cua_toi")

            if tu > den:
                messages.error(request, "Ngày không hợp lệ!")
                return redirect("yeu_cau_cua_toi")

            # 🔥 LẤY TẤT CẢ CA TRONG KHOẢNG NGÀY
            ca_list = PhanCa.objects.filter(
                nhan_vien=request.user,
                ngay_truc__range=[tu.date(), den.date()]
            )

            if not ca_list.exists():
                messages.error(request, "Bạn không có ca trong khoảng ngày này!")
                return redirect("yeu_cau_cua_toi")

            # 🔥 tạo đơn cho từng ca (đúng logic thực tế)
            for ca in ca_list:
                XinNghiCa.objects.create(
                    nhan_vien=request.user,
                    phan_ca=ca,
                    ly_do=ly_do,
                    trang_thai="CHO_DUYET"
                )

        return redirect("yeu_cau_cua_toi")
@login_required
def huy_nghi_ca(request, id):
    yc = get_object_or_404(XinNghiCa, id=id, nhan_vien=request.user)

    if yc.trang_thai == "CHO_DUYET":
        yc.trang_thai = "DA_HUY"
        yc.save()

    return redirect("yeu_cau_cua_toi")

def huy_doi_ca(request, id):
    yc = get_object_or_404(XinDoiCa, id=id)

    if yc.nguoi_xin != request.user:
        return HttpResponseForbidden("Không có quyền")

    if yc.trang_thai == "DA_DUYET":
        return HttpResponseForbidden("Đã duyệt, không thể hủy")

    yc.trang_thai = "DA_HUY"
    yc.save()

    return redirect("yeu_cau_cua_toi")

# ================= QUÊN MẬT KHẨU =================

def forgot_password(request):

    if request.method == "POST":
        email = request.POST.get("email")

        try:
            user = NguoiDung.objects.get(email=email)

            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)

            reset_link = request.build_absolute_uri(
                reverse('self_reset_password', kwargs={
                    'uidb64': uid,
                    'token': token
                })
            )

            send_mail(
                "Đặt lại mật khẩu",
                f"Click link để reset mật khẩu:\n{reset_link}",
                None,
                [email],
                fail_silently=False,
            )

        except NguoiDung.DoesNotExist:
            pass  # không báo lỗi để tránh lộ email

        return redirect("forgot_password_done")

    return render(request, "forgot_password.html")

def forgot_password_done(request):

    return render(request, "forgot_password_done.html")

@csrf_exempt
def self_reset_password(request, uidb64, token):
    print(">>> ĐANG VÀO RESET PASSWORD")  # debug

    try:
        uid = urlsafe_base64_decode(uidb64).decode()
        user = NguoiDung.objects.get(pk=uid)
    except:
        user = None

    if user is None:
        print("❌ user None")
        return render(request, "reset_invalid.html")

    if not default_token_generator.check_token(user, token):
        print("❌ token sai")
        return render(request, "reset_invalid.html")

    if request.method == "POST":
        password = request.POST.get("password")
        confirm = request.POST.get("confirm")

        if password != confirm:
            return render(request, "reset_password.html", {
                "error": "Mật khẩu không khớp"
            })

        user.set_password(password)
        user.save()

        return render(request, "reset_success.html")

    return render(request, "reset_password.html")
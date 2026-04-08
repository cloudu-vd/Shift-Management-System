from django.contrib import admin
from django.urls import path
from core.views import *
from core.api import *

urlpatterns = [
    path("nguoidung/",nguoidung, name="nguoidung"),
    path("nguoidung/add/",add_user, name="add_user"),
    path("nguoidung/edit/<int:user_id>/",edit_user, name="edit_user"),
    path("nguoidung/delete/<int:user_id>/",delete_user, name="delete_user"),
    path("nguoidung/lock/<int:user_id>/",lock_user, name="lock_user"),
    path("nguoidung/reset/<int:user_id>/",reset_password, name="reset_password"),
    path("check-email/", check_email, name="check_email"),

    path('co-so/', coso, name='coso'),
    path("co-so/add/", add_coso, name="add_coso"),
    path("co-so/edit/<int:coso_id>/", edit_coso, name="edit_coso"),
    path("co-so/delete/<int:coso_id>/", delete_coso, name="delete_coso"),
    path("check-coso/", check_coso, name="check_coso"),
    path("search-coso/", search_coso,name="search_coso"),

    path('ho-so/', hoso, name='hoso'),
    path("ho-so/update/", update_profile,name="update_profile"),
    path("ho-so/password/",change_password,name="change_password"),
    
    path("thongbao/", thongbao, name="thongbao"),
    path("thongbao/add/", add_thongbao, name="add_thongbao"),
    path("thongbao/edit/", edit_thongbao, name="edit_thongbao"),
    path("thongbao/delete/<int:id>/", delete_thongbao, name="delete_thongbao"),
    
    path('quan-ly-ca/', quanlyca, name='quanlyca'),
    path("ca/add/", add_ca, name="add_ca"),
    path("ca/edit/<int:ca_id>/", edit_ca, name="edit_ca"),
    path("ca/delete/<int:ca_id>/", delete_ca, name="delete_ca"),

    path('phan-ca/', phanca, name='phanca'),
    path('phan-ca-tuan/', phan_ca_tuan, name='phan_ca_tuan'),
    path('copy-tuan-truoc/', copy_tuan_truoc, name='copy_tuan_truoc'),
    path('sua-ca/', sua_ca, name='sua_ca'),
    path('sua-ca-hang-loat/', sua_ca_hang_loat, name='sua_ca_hang_loat'),

    path('admin/', admin.site.urls),
    path('login/', login_view, name='login'),
    path('', login_view), 

    path('logout/', logout_view, name='logout'),
    path('forgot-password/', forgot_password, name='forgot_password'),
    path('forgot-password/done/', forgot_password_done, name='forgot_password_done'),
    path(
    'reset/<uidb64>/<token>/',
        self_reset_password,
        name='self_reset_password'
    ),

    path("yeu-cau-cua-toi/", yeu_cau_cua_toi, name="yeu_cau_cua_toi"),
    path("gui-doi-ca/", gui_doi_ca, name="gui_doi_ca"),
    path("gui-nghi-ca/", gui_nghi_ca, name="gui_nghi_ca"),

    path("chap-nhan-doi-ca/<int:id>/", chap_nhan_doi_ca, name="chap_nhan_doi_ca"),
    path("tu-choi-doi-ca/<int:id>/", tu_choi_doi_ca, name="tu_choi_doi_ca"),
    path("chap-nhan-nghi-ca/<int:id>/", chap_nhan_nghi_ca, name="chap_nhan_nghi_ca"),
    path("huy-doi-ca/<int:id>/", huy_doi_ca),
    path("huy-nghi-ca/<int:id>/", huy_nghi_ca, name="huy_nghi_ca"),

    path("duyet-yeu-cau/", duyet_yeu_cau, name="duyet_yeu_cau"),
    
    path("chap-nhan-tu-nguoi-nhan/<int:id>/", chap_nhan_tu_nguoi_nhan),
    path("tu-choi-tu-nguoi-nhan/<int:id>/", tu_choi_tu_nguoi_nhan),

    path('lich-cua-toi/', lich_cua_toi, name='lich_cua_toi'),
    path('yeu_cau_cua_toi/', yeu_cau_cua_toi, name='yeu_cau_cua_toi'),

]
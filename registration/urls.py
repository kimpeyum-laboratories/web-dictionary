from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import SignInView

urlpatterns = [
    path("sign_in/", SignInView.as_view(), name="sign_in"),
    path("sign_out/", LogoutView.as_view(), name="sign_out"),
]

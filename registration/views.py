from django.contrib.auth.views import LoginView
from django.shortcuts import render

from .forms import SignInForm

# Create your views here.


class SignInView(LoginView):
    template_name = "registration/sign_in.html"
    authentication_form = SignInForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        response = super().form_valid(form)
        remember_me = form.cleaned_data.get("remember_me", False)

        if remember_me:
            self.request.session.set_expiry(31536000)
        else:
            self.request.session.set_expiry(0)

        return response

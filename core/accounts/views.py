from django.shortcuts import render, redirect
from django.contrib.auth import login
from django.contrib import messages
from django.views.generic import CreateView, TemplateView
from django.contrib.auth.views import LoginView, LogoutView
from django.views import View
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail
from django.contrib.auth.mixins import LoginRequiredMixin
from django.template.loader import render_to_string
from django.urls import reverse
from django.conf import settings

from .models import User
from .forms import (
    UserRegistrationForm,
    UserLoginForm,
    PasswordResetRequestForm,
    PasswordResetConfirmForm,
    ProfileUpdateForm
)


class RegisterView(CreateView):
    form_class = UserRegistrationForm
    template_name = 'accounts/register.html'

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('poll_list')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "registration was successful. please login")
        return redirect('accounts:login')


class CustomLoginView(LoginView):
    form_class = UserLoginForm
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True


class CustomLogoutView(LogoutView):
    next_page = 'accounts:login'


class PasswordResetRequestView(View):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('poll_list')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        form = PasswordResetRequestForm()
        return render(request, 'accounts/password_reset_request.html', {'form': form})

    def post(self, request):
        form = PasswordResetRequestForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.get(email=email)

            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = PasswordResetTokenGenerator().make_token(user)

            reset_url = request.build_absolute_uri(
                reverse('accounts:password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
            )

            email_body = render_to_string('accounts/password_reset_email.html', {
                'user': user,
                'reset_url': reset_url,
            })

            send_mail(
                subject='password recovery - Rayger',
                message=f'click on the link below to recover your password:\n{reset_url}',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                html_message=email_body,
                fail_silently=False,
            )

            messages.success(request, "a password recovery link has been sent to your email")
            return redirect('accounts:login')

        return render(request, 'accounts/password_reset_request.html', {'form': form})


class PasswordResetConfirmView(View):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('poll_list')

        uidb64 = kwargs.get('uidb64')
        token = kwargs.get('token')

        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            self.reset_user = User.objects.get(pk=uid)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            self.reset_user = None

        if self.reset_user is None or not PasswordResetTokenGenerator().check_token(self.reset_user, token):
            messages.error(request, "the recovery link is invalid or expired")
            return redirect('accounts:password_reset_request')

        return super().dispatch(request, *args, **kwargs)

    def get(self, request, uidb64, token):
        form = PasswordResetConfirmForm()
        return render(request, 'accounts/password_reset_confirm.html', {'form': form})

    def post(self, request, uidb64, token):
        form = PasswordResetConfirmForm(request.POST)
        if form.is_valid():
            self.reset_user.set_password(form.cleaned_data['new_password'])
            self.reset_user.save()
            messages.success(request, "your password has been successfully changed")
            return redirect('accounts:login')

        return render(request, 'accounts/password_reset_confirm.html', {'form': form})


class ProfileView(LoginRequiredMixin, View):
    template_name = 'accounts/profile.html'
    login_url = 'accounts:login'

    def get(self, request):
        form = ProfileUpdateForm(instance=request.user)
        return render(request, self.template_name, {
            'form': form,
            'user': request.user
        })

    def post(self, request):
        form = ProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect('accounts:profile')
        return render(request, self.template_name, {
            'form': form,
            'user': request.user
        })

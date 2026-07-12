from django.urls import path
from .views import (
    RegisterAPIView, LoginAPIView, LogoutAPIView,
    PasswordResetRequestAPIView, PasswordResetConfirmAPIView,
    UserProfileAPIView
)

urlpatterns = [
    path('register/', RegisterAPIView.as_view(), name='api-register'),
    path('login/', LoginAPIView.as_view(), name='api-login'),
    path('logout/', LogoutAPIView.as_view(), name='api-logout'),
    path('password-reset/request/', PasswordResetRequestAPIView.as_view(), name='api-password-reset-request'),
    path('password-reset/confirm/', PasswordResetConfirmAPIView.as_view(), name='api-password-reset-confirm'),
    path('profile/', UserProfileAPIView.as_view(), name='api-profile'),
]

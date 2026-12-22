"""URL routes for accounts and profiles."""

from django.urls import path

from accounts.views import (
    AccountDeleteView,
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
    SignUpView,
    UserDetailView,
    UserUpdateView,
)

urlpatterns = [
    path("signup/", SignUpView.as_view(), name="signup"),
    path("login/", LoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password_change/", PasswordChangeView.as_view(), name="password_change"),
    path("password_reset/", PasswordResetView.as_view(), name="password_reset"),
    path(
        "password_reset/done/",
        PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    # The log filter that hides reset tokens looks for /reset/<user>/<token>/.
    path(
        "reset/<uidb64>/<token>/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path("profile/edit/", UserUpdateView.as_view(), name="profile_edit"),
    path("profile/delete/", AccountDeleteView.as_view(), name="account_delete"),
    path("<str:username>/", UserDetailView.as_view(), name="user_detail"),
]

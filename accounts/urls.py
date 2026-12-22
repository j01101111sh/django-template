"""URL routes for accounts and profiles."""

from django.urls import path

from accounts.views import (
    AccountDeleteView,
    InviteView,
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
    SetupView,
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
    # The log filter that hides tokens looks for /invite/<token>/, /setup/<token>/ and
    # /reset/<user>/<token>/.
    path("invite/<str:token>/", InviteView.as_view(), name="invite"),
    path("setup/<str:token>/", SetupView.as_view(), name="setup"),
    path(
        "reset/<uidb64>/<token>/",
        PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path("profile/edit/", UserUpdateView.as_view(), name="profile_edit"),
    path("profile/delete/", AccountDeleteView.as_view(), name="account_delete"),
    path("<str:username>/", UserDetailView.as_view(), name="user_detail"),
]

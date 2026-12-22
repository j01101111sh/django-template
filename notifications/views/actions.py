"""What the buttons in the inbox do. Each takes only a POST."""

from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse
from django.views import View

from notifications.services.inbox import (
    delete_notification,
    mark_all_read,
    mark_read,
)


class InboxActionView(LoginRequiredMixin, View):
    """Base for the actions, which go back to the page of the inbox they came from."""

    def back_to_inbox(self) -> HttpResponse:
        """Redirect to the inbox."""
        url = reverse("notifications:list")
        page = self.request.POST.get("page", "")
        return HttpResponseRedirect(
            f"{url}?{urlencode({'page': page})}" if page else url,
        )


class NotificationOpenView(InboxActionView):
    """Mark a notification as read and go to the page it is about."""

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        """Follow its link, or go back to the inbox if it has none."""
        notification = mark_read(request.user, pk)
        if notification is None:
            raise Http404
        if notification.link:
            return HttpResponseRedirect(notification.link)
        return self.back_to_inbox()


class NotificationReadView(InboxActionView):
    """Mark a notification as read and stay in the inbox."""

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        """Mark it, or answer 404 if it is not theirs."""
        if mark_read(request.user, pk) is None:
            raise Http404
        return self.back_to_inbox()


class NotificationReadAllView(InboxActionView):
    """Mark every notification as read."""

    def post(self, request: HttpRequest) -> HttpResponse:
        """Mark them and say so."""
        mark_all_read(request.user)
        messages.success(request, "All notifications are marked as read.")
        return self.back_to_inbox()


class NotificationDeleteView(InboxActionView):
    """Delete a notification."""

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        """Delete it, or answer 404 if it is not theirs."""
        if not delete_notification(request.user, pk):
            raise Http404
        messages.success(request, "The notification is deleted.")
        return self.back_to_inbox()

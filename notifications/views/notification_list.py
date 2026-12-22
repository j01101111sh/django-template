"""The inbox."""

from typing import Any, override

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.views.generic import TemplateView

from notifications.services.inbox import inbox

PAGE_SIZE = 20


class NotificationListView(LoginRequiredMixin, TemplateView):
    """List the signed-in person's notifications, newest first."""

    template_name = "notifications/notification_list.html"

    @override
    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Add one page. A page that is gone, after a deletion, shows the last one."""
        paginator = Paginator(inbox(self.request.user), PAGE_SIZE)
        page = paginator.get_page(self.request.GET.get("page"))
        return super().get_context_data(page_obj=page, **kwargs)

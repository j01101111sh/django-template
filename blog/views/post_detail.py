import logging
from typing import Any

from django.db.models import QuerySet
from django.views.generic import DetailView

from blog.models import Post
from blog.services.post_access import can_edit_posts, visible_posts

logger = logging.getLogger(__name__)


class PostDetailView(DetailView):
    """
    View to display a single announcement.
    """

    model = Post
    template_name = "blog/post_detail.html"
    context_object_name = "post"

    def get_queryset(self) -> QuerySet[Post]:
        """
        Ensure only published posts can be viewed via detail URL,
        unless the user is staff.
        """
        return visible_posts(self.request.user)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """
        Tell the template whether to offer editing, and log the retrieval.
        """
        context = super().get_context_data(**kwargs)
        context["can_edit_post"] = can_edit_posts(self.request.user)
        if self.object:
            logger.debug(
                "Announcement viewed: %s (ID: %s)",
                self.object.title,
                self.object.pk,
            )
        return context

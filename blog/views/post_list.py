"""The announcement list page."""

from typing import override

from django.db.models import QuerySet
from django.views.generic import ListView

from blog.models import Post
from blog.services.post_access import visible_posts
from core.views.htmx_partial import HtmxPartialMixin


class PostListView(HtmxPartialMixin, ListView):
    """View to list all published site announcements.

    Ordered by creation date (descending).
    """

    model = Post
    template_name = "blog/post_list.html"
    partial_name = "post_results"
    context_object_name = "posts"
    paginate_by = 5

    @override
    def get_queryset(self) -> QuerySet[Post]:
        """Return only published posts, unless the user is staff."""
        return visible_posts(self.request.user)

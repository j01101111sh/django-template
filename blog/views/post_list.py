"""The announcement list page."""

import logging
from typing import override

from django.contrib.auth.models import AbstractUser
from django.db.models import QuerySet
from django.views.generic import ListView

from blog.models import Post

logger = logging.getLogger(__name__)


class PostListView(ListView):
    """View to list all published site announcements.

    Ordered by creation date (descending).
    """

    model = Post
    template_name = "blog/post_list.html"
    context_object_name = "posts"
    paginate_by = 5

    @override
    def get_queryset(self) -> QuerySet[Post]:
        """Return only published posts, unless the user is staff."""
        user = self.request.user
        if isinstance(user, AbstractUser) and user.is_staff:
            return Post.objects.all()
        return Post.objects.filter(is_published=True)

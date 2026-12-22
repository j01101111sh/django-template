import logging
from typing import Any, override

from django.contrib.auth.models import AbstractUser
from django.db.models import QuerySet
from django.views.generic import DetailView

from blog.models import Post

logger = logging.getLogger(__name__)


class PostDetailView(DetailView):
    """
    View to display a single announcement.
    """

    # Set by BaseDetailView.get(); django-types does not declare it.
    object: Post

    model = Post
    template_name = "blog/post_detail.html"
    context_object_name = "post"

    @override
    def get_queryset(self) -> QuerySet[Post]:
        """
        Ensure only published posts can be viewed via detail URL,
        unless the user is staff.
        """
        user = self.request.user
        if isinstance(user, AbstractUser) and user.is_staff:
            return Post.objects.all()
        return Post.objects.filter(is_published=True)

    @override
    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """
        Add logging for post retrieval.
        """
        context = super().get_context_data(**kwargs)
        if self.object:
            logger.debug(
                "Announcement viewed: %s (ID: %s)",
                self.object.title,
                self.object.pk,
            )
        return context

"""Values of runtime settings saved in the database."""

from typing import override

from django.db import models


class SiteSetting(models.Model):
    """The saved value of one runtime setting.

    Read and write these through ``core.services.runtime_settings``, which checks
    values and encrypts secret ones.
    """

    # No ``choices``, so that adding a runtime setting needs no migration.
    key = models.CharField(max_length=64, unique=True)
    value = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        """Listed by key."""

        ordering = ("key",)
        verbose_name = "runtime setting"

    @override
    def __str__(self) -> str:
        """Return the key."""
        return self.key

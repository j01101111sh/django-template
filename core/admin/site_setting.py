"""Admin for runtime settings."""

from typing import Any, override

from django.contrib import admin
from django.contrib.admin.utils import unquote
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.http import urlencode

from config.runtime_settings import RUNTIME_SETTINGS
from core.forms.site_setting import SiteSettingForm
from core.models import SiteSetting
from core.services.runtime_settings import (
    ResolvedSetting,
    Source,
    is_locked,
    resolve_many,
)

LIST_URL = "admin:core_sitesetting_changelist"


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """List every runtime setting, saved or not, and edit those not locked."""

    form = SiteSettingForm
    fields = ("key", "value")
    readonly_fields = ("key",)

    @override
    def has_change_permission(
        self,
        request: HttpRequest,
        obj: SiteSetting | None = None,
    ) -> bool:
        """Refuse settings that the environment sets or that no longer exist."""
        if obj is not None and (obj.key not in RUNTIME_SETTINGS or is_locked(obj.key)):
            return False
        return super().has_change_permission(request, obj)

    @override
    def has_delete_permission(
        self,
        request: HttpRequest,
        obj: SiteSetting | None = None,
    ) -> bool:
        """Refuse to reset settings that the environment sets."""
        if obj is not None and is_locked(obj.key):
            return False
        return super().has_delete_permission(request, obj)

    @override
    def get_form(
        self,
        request: HttpRequest,
        obj: SiteSetting | None = None,
        change: bool = False,
        **kwargs: Any,
    ) -> Any:
        """Return the form for the setting being edited."""
        form = super().get_form(request, obj, change=change, **kwargs)
        key = str(request.GET["key"]) if obj is None else obj.key
        return type(form)(form.__name__, (form,), {"setting": RUNTIME_SETTINGS[key]})

    @override
    def changeform_view(
        self,
        request: HttpRequest,
        object_id: str | None = None,
        form_url: str = "",
        extra_context: dict[str, Any] | None = None,
    ) -> HttpResponse:
        """Open the form for the saved row, or for the ``key`` in the address."""
        if object_id is None:
            key = request.GET.get("key", "")
            if key not in RUNTIME_SETTINGS or is_locked(key):
                return redirect(LIST_URL)
            saved = SiteSetting.objects.filter(key=key).first()
            if saved is not None:
                return redirect("admin:core_sitesetting_change", saved.pk)
        else:
            row = self.get_object(request, unquote(object_id))
            # Django would show a read-only page here, with the raw stored value.
            if row is not None and not self.has_change_permission(request, row):
                raise PermissionDenied
        context = {"show_save_and_add_another": False, **(extra_context or {})}
        return super().changeform_view(request, object_id, form_url, context)

    @override
    def changelist_view(
        self,
        request: HttpRequest,
        extra_context: dict[str, Any] | None = None,
    ) -> HttpResponse:
        """Show every setting with its value and where that comes from."""
        if not self.has_view_or_change_permission(request):
            raise PermissionDenied
        saved = dict(SiteSetting.objects.values_list("key", "pk"))
        rows = [
            self._row(request, item, saved.get(key))
            for key, item in resolve_many(RUNTIME_SETTINGS).items()
        ]
        context = {
            **self.admin_site.each_context(request),
            "title": "Runtime settings",
            "opts": self.opts,
            "rows": rows,
            **(extra_context or {}),
        }
        return TemplateResponse(
            request,
            "admin/core/sitesetting/change_list.html",
            context,
        )

    def _row(
        self,
        request: HttpRequest,
        item: ResolvedSetting,
        pk: int | None,
    ) -> dict[str, object]:
        """Return what the list shows for one setting. ``pk`` is its saved row."""
        key = item.setting.key
        locked = item.source is Source.ENVIRONMENT
        value = item.setting.serialize(item.value)
        if item.setting.secret:
            value = "(set)" if value else "(not set)"
        edit_url = reset_url = None
        if not locked and pk is None and self.has_add_permission(request):
            add_url = reverse("admin:core_sitesetting_add")
            edit_url = f"{add_url}?{urlencode({'key': key})}"
        if not locked and pk is not None:
            if self.has_change_permission(request):
                edit_url = reverse("admin:core_sitesetting_change", args=[pk])
            if self.has_delete_permission(request):
                reset_url = reverse("admin:core_sitesetting_delete", args=[pk])
        return {
            "key": key,
            "value": value,
            "source": item.source.value,
            "description": item.setting.description,
            "locked": locked,
            "edit_url": edit_url,
            "reset_url": reset_url,
        }

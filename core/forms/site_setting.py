"""The admin form for one runtime setting."""

from typing import Any, ClassVar, override

from django import forms
from django.core.exceptions import ValidationError

from config.runtime_settings import RuntimeSetting
from core.models import SiteSetting
from core.services.runtime_settings import resolve, to_stored
from core.services.secret_values import SecretValueError


class SiteSettingForm(forms.ModelForm):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Edit the value of ``setting``, which the admin sets on a subclass."""

    setting: ClassVar[RuntimeSetting]

    class Meta:
        """The key comes from the page's address, so only the value is editable."""

        model = SiteSetting
        fields = ("value",)

    @override
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Offer a field that suits the setting, filled with its current value."""
        super().__init__(*args, **kwargs)
        self.instance.key = self.setting.key
        self.fields["value"] = self._value_field()
        if self.setting.secret:
            self.initial["value"] = ""
        else:
            current = resolve(self.setting.key).value
            self.initial["value"] = self.setting.serialize(current)

    def _value_field(self) -> forms.Field:
        """Return the form field for the setting's type."""
        text = self.setting.description
        if self.setting.secret:
            return forms.CharField(
                widget=forms.PasswordInput(attrs={"autocomplete": "off"}),
                help_text=f"{text} The saved value is never shown.",
            )
        if self.setting.kind == "bool":
            choices = [("true", "On"), ("false", "Off")]
            return forms.ChoiceField(choices=choices, help_text=text)
        if self.setting.choices:
            choices = [(choice, choice) for choice in self.setting.choices]
            return forms.ChoiceField(choices=choices, help_text=text)
        if self.setting.kind == "int":
            return forms.IntegerField(help_text=text)
        return forms.CharField(help_text=text)

    def clean_value(self) -> str:
        """Return the value as it is stored."""
        try:
            return to_stored(self.setting, str(self.cleaned_data["value"]))
        except (ValueError, SecretValueError) as error:
            raise ValidationError(str(error)) from None

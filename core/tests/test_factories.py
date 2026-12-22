"""Tests that every model has a factory that builds valid rows."""

import importlib
from pathlib import Path
from typing import Any

import pytest
from django.apps import apps
from django.conf import settings
from django.db.models import Model
from factory.django import DjangoModelFactory


def project_models() -> list[type[Model]]:
    """Return the models of the apps in this repository."""
    return [
        model
        for config in apps.get_app_configs()
        if Path(config.path).parent == Path(settings.BASE_DIR)
        for model in config.get_models()
    ]


def factory_for(model: type[Model]) -> type[DjangoModelFactory[Any]] | None:
    """Return ``ModelFactory`` from the app's ``tests.factories``, if it is there."""
    package = f"{model._meta.app_config.name}.tests.factories"
    try:
        module = importlib.import_module(package)
    except ModuleNotFoundError:
        return None
    found: object = getattr(module, f"{model.__name__}Factory", None)
    if isinstance(found, type) and issubclass(found, DjangoModelFactory):
        return found
    return None


@pytest.mark.django_db
@pytest.mark.parametrize("model", project_models(), ids=lambda m: m._meta.label)
def test_every_model_has_a_factory_for_valid_rows(model: type[Model]) -> None:
    """A new model needs a factory, and two rows from it do not collide."""
    factory_class = factory_for(model)
    assert factory_class is not None, f"Add {model.__name__}Factory"
    rows = [factory_class.create(), factory_class.create()]
    assert [type(row) for row in rows] == [model, model]
    assert rows[0].pk != rows[1].pk
    for row in rows:
        # The audit log leaves some columns empty, which forms never fill in.
        row.full_clean(exclude=["actor"])


def test_the_project_has_models() -> None:
    """The test above does not pass by finding nothing."""
    assert {"User", "Post", "SiteSetting"} <= {m.__name__ for m in project_models()}

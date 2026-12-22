"""Access rule and sample data for the UI kit page."""

from dataclasses import dataclass

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import AbstractUser, AnonymousUser
from django.contrib.messages import constants
from django.contrib.messages.storage.base import Message
from django.core.paginator import Page, Paginator
from django.http import QueryDict

from core.services.tables import Column, Table, build_table, sortable_column

PAGE_SIZE = 5

# Name, team, open tasks and share done, all invented.
_PROJECTS: tuple[tuple[str, str, int, int], ...] = (
    ("Apricot", "Design", 12, 40),
    ("Basil", "Platform", 3, 85),
    ("Clover", "Research", 27, 10),
    ("Dahlia", "Design", 8, 62),
    ("Elder", "Platform", 0, 100),
    ("Fennel", "Support", 15, 33),
    ("Ginger", "Research", 6, 71),
    ("Hazel", "Support", 21, 25),
    ("Iris", "Platform", 9, 58),
    ("Juniper", "Design", 4, 90),
    ("Kale", "Research", 18, 47),
    ("Lavender", "Support", 1, 97),
)

# The position in _PROJECTS that each allowed sort key orders by.
_SORT_KEYS = {"name": 0, "tasks": 2, "done": 3}


@dataclass(frozen=True, slots=True, kw_only=True)
class UiKitSamples:
    """The sample objects the UI kit template renders."""

    table: Table
    page: Page
    empty_table: Table
    toasts: tuple[Message, ...]


def can_view_ui_kit(user: AbstractBaseUser | AnonymousUser) -> bool:
    """Return whether ``user`` may open the UI kit: active staff only."""
    return isinstance(user, AbstractUser) and user.is_active and user.is_staff


def build_samples(query: QueryDict) -> UiKitSamples:
    """Build the samples, sorting and paging the table by the query string."""
    projects = list(_PROJECTS)
    sort = query.get("sort", "")
    position = _SORT_KEYS.get(sort.removeprefix("-"))
    if position is not None:
        projects.sort(key=lambda row: row[position], reverse=sort.startswith("-"))
    page = Paginator(projects, PAGE_SIZE).get_page(query.get("page"))
    columns = (
        sortable_column(label="Project", key="name", query=query),
        Column(label="Team"),
        sortable_column(label="Open tasks", key="tasks", query=query, numeric=True),
        sortable_column(label="Done", key="done", query=query, numeric=True),
    )
    return UiKitSamples(
        table=build_table(
            caption="Sample projects",
            columns=columns,
            rows=[
                (name, team, tasks, f"{done}%")
                for name, team, tasks, done in page.object_list
            ],
        ),
        page=page,
        empty_table=build_table(
            caption="Sample table with no rows",
            columns=columns,
            rows=[],
            empty_title="No projects yet",
            empty_message="A table with no rows shows this instead.",
        ),
        toasts=(
            Message(constants.SUCCESS, "Your changes were saved."),
            Message(constants.INFO, "A new version is available."),
            Message(constants.WARNING, "Your trial ends tomorrow."),
            Message(constants.ERROR, "The file could not be uploaded."),
        ),
    )

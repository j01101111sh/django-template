"""Data structures behind the ``ui/data_table.html`` partial.

Templates cannot look values up by a variable key, so a view describes a table
as columns plus rows of values, and ``build_table`` pairs each value with its
column.
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Literal

from django.http import QueryDict

SortDirection = Literal["ascending", "descending"]


@dataclass(frozen=True, slots=True, kw_only=True)
class Column:
    """A table column.

    Attributes:
        label: The heading.
        numeric: Align right, with digits of equal width.
        sort_href: Makes the heading a link to the sorted view.
        sort_direction: Marks the column the table is sorted by now.
    """

    label: str
    numeric: bool = False
    sort_href: str = ""
    sort_direction: SortDirection | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Cell:
    """One value in a row, with the alignment of its column."""

    value: object
    numeric: bool


@dataclass(frozen=True, slots=True, kw_only=True)
class Table:
    """Everything the ``data_table`` partial renders.

    Attributes:
        caption: Names the table for screen readers.
        columns: The columns, in display order.
        rows: The cells of each row.
        empty_title: Heading shown instead of the table when it has no rows.
        empty_message: A sentence below that heading.
    """

    caption: str
    columns: tuple[Column, ...]
    rows: tuple[tuple[Cell, ...], ...]
    empty_title: str
    empty_message: str


def build_table(
    *,
    caption: str,
    columns: Sequence[Column],
    rows: Iterable[Sequence[object]],
    empty_title: str = "Nothing to show",
    empty_message: str = "",
) -> Table:
    """Pair each row value with its column and return a ``Table``.

    Raises:
        ValueError: If a row does not have exactly one value per column.
    """
    return Table(
        caption=caption,
        columns=tuple(columns),
        rows=tuple(
            tuple(
                Cell(value=value, numeric=column.numeric)
                for column, value in zip(columns, row, strict=True)
            )
            for row in rows
        ),
        empty_title=empty_title,
        empty_message=empty_message,
    )


def sortable_column(
    *,
    label: str,
    key: str,
    query: QueryDict,
    numeric: bool = False,
) -> Column:
    """Return a column whose heading sorts by ``key`` through ``?sort=``.

    ``?sort=key`` is ascending and ``?sort=-key`` descending. The link keeps the
    other query parameters but goes back to the first page. The view must check
    ``sort`` against its own list of keys before ordering by it.
    """
    current = query.get("sort", "")
    direction: SortDirection | None = None
    if current == key:
        direction = "ascending"
    elif current == f"-{key}":
        direction = "descending"
    params = query.copy()
    params.pop("page", None)
    params["sort"] = f"-{key}" if direction == "ascending" else key
    return Column(
        label=label,
        numeric=numeric,
        sort_href=f"?{params.urlencode()}",
        sort_direction=direction,
    )

"""Tests for the data behind the table component."""

import pytest
from django.http import QueryDict

from core.services.tables import Cell, Column, build_table, sortable_column


def test_build_table_pairs_values_with_columns() -> None:
    """Each value takes the alignment of its column."""
    table = build_table(
        caption="Teams",
        columns=(Column(label="Name"), Column(label="Wins", numeric=True)),
        rows=[("Ash", 9)],
    )
    assert table.rows == (
        (Cell(value="Ash", numeric=False), Cell(value=9, numeric=True)),
    )


def test_build_table_rejects_a_row_of_the_wrong_length() -> None:
    """A row that does not match the columns fails instead of shifting values."""
    with pytest.raises(ValueError, match="zip"):
        build_table(caption="Teams", columns=(Column(label="Name"),), rows=[("A", 1)])


@pytest.mark.parametrize(
    ("query", "direction", "href"),
    [
        ("", None, "?sort=wins"),
        ("sort=name", None, "?sort=wins"),
        ("sort=wins", "ascending", "?sort=-wins"),
        ("sort=-wins", "descending", "?sort=wins"),
        ("q=a%26b&page=3", None, "?q=a%26b&sort=wins"),
    ],
)
def test_sortable_column(query: str, direction: str | None, href: str) -> None:
    """The heading toggles the direction, keeps filters and drops the page."""
    column = sortable_column(label="Wins", key="wins", query=QueryDict(query))
    assert column.sort_direction == direction
    assert column.sort_href == href

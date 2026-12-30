from pathlib import Path

import pytest

from django.db import connection
from django.urls import reverse

from .views import check_db_table_is_public, fetch_data


@pytest.fixture
def data_views(db):
    """Create the database views in the test database."""
    sql = Path(__file__).with_name("views-data.sql").read_text()
    with connection.cursor() as cursor:
        for statement in filter(str.strip, sql.split(";")):
            cursor.execute(statement)


@pytest.mark.parametrize(
    "page",
    (
        ("data_party", True),
        ("data_other", False),
        ("view_election", True),
        ("table", False),
    ),
)
def test_public_table(page):
    assert check_db_table_is_public(page[0]) is page[1]


@pytest.mark.django_db
def test_fetch_data():
    assert fetch_data("data_party") is not None
    with pytest.raises(Exception):
        fetch_data("table")


@pytest.mark.parametrize(
    "view, columns",
    (
        ("view_party", {"country", "party_family", "name_short"}),
        ("view_election", {"country", "party", "seats", "seats_total"}),
        ("view_cabinet", {"country", "party", "cabinet", "caretaker", "election_id"}),
    ),
)
def test_view_columns(data_views, view, columns):
    _, column_names = fetch_data(view)

    assert columns <= set(column_names)


@pytest.mark.django_db
def test_csv_view(client):
    response = client.get(reverse("data_csv", kwargs={"db_table": "data_party"}))

    assert response.status_code == 200
    assert response.headers["Content-Type"] == "text/csv"


@pytest.mark.django_db
def test_csv_view_table_not_public(client):
    response = client.get(reverse("data_csv", kwargs={"db_table": "django_migrations"}))

    assert response.status_code == 404

from datetime import datetime, timezone

import pytest

from app import create_app
from app.database import db
from app.models import Category, Event, User, VLOGA_ADMIN
from app.services import event_list


@pytest.fixture(autouse=True)
def app():
    app = create_app("sqlite://")
    with app.app_context():
        db.create_all()
        db.session.add(Category(id=1, name="Vreme"))
        db.session.add(Category(id=2, name="Šport"))
        db.session.add(User(
            id=1,
            email="admin@unipredict.local",
            username="admin",
            password_hash="x",
            role=VLOGA_ADMIN
        ))
        db.session.commit()
        yield app


def dodaj_dogodek(event_id, category_id=1, status="open"):
    dogodek = Event(
        id=event_id,
        question="Ali bo snežilo?",
        criterion="ARSO",
        category_id=category_id,
        deadline=datetime(2099, 1, 1, 12, tzinfo=timezone.utc),
        starts_at=datetime(2099, 1, 1, 13, tzinfo=timezone.utc),
        created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        created_by=1,
        status=status
    )
    db.session.add(dogodek)
    db.session.commit()


def test_empty():
    assert event_list.list_events() == []


def test_all_states_and_order():
    dodaj_dogodek(1, status="open")
    dodaj_dogodek(3, status="closed")
    dodaj_dogodek(2, status="cancelled")

    events = event_list.list_events()

    assert [event.id for event in events] == [3, 2, 1]
    assert [event.status for event in events] == [
        "closed", "cancelled", "open"
    ]


def test_category_filter():
    dodaj_dogodek(1, category_id=1)
    dodaj_dogodek(2, category_id=2)

    events = event_list.list_events(category_id=1)

    assert len(events) == 1
    assert events[0].id == 1
    assert events[0].category_id == 1


def test_detail():
    dodaj_dogodek(4)
    event = event_list.get_event(4)

    assert event.id == 4
    assert event.question == "Ali bo snežilo?"


def test_missing():
    with pytest.raises(event_list.EventListError) as err:
        event_list.get_event(99)

    assert err.value.status_code == 404


@pytest.mark.parametrize("event_id", [
    None, True, 0, -1, "1", 1.5, 2_147_483_648
])
def test_bad_id(event_id):
    with pytest.raises(event_list.EventListError) as err:
        event_list.get_event(event_id)

    assert err.value.status_code == 400

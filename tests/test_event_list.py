"""Preizkusi branja dogodkov v ločeni pomnilniški bazi SQLite."""
from types import SimpleNamespace

import pytest
from sqlalchemy import Column, Integer, String, create_engine, select
from sqlalchemy.orm import Session, declarative_base

from app.services import event_list


Base = declarative_base()


class SampleEvent(Base):
    __tablename__ = "sample_events"
    id = Column(Integer, primary_key=True)
    title = Column(String)
    status = Column(String)


@pytest.fixture
def database(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            monkeypatch.setattr(event_list, "Event", SampleEvent)
            monkeypatch.setattr(event_list, "db", SimpleNamespace(
                session=session, select=select
            ))
            yield session
    finally:
        engine.dispose()


def test_empty(database):
    assert event_list.list_events() == []


def test_all_states_and_order(database):
    database.add_all([
        SampleEvent(id=1, status="open"),
        SampleEvent(id=3, status="closed"),
        SampleEvent(id=2, status="cancelled"),
    ])
    database.commit()
    events = event_list.list_events()
    assert [event.id for event in events] == [3, 2, 1]
    assert [event.status for event in events] == ["closed", "cancelled", "open"]


def test_detail(database):
    database.add(SampleEvent(id=4, title="Študentski turnir", status="open"))
    database.commit()
    event = event_list.get_event(4)
    assert event.id == 4
    assert event.title == "Študentski turnir"


def test_missing(database):
    with pytest.raises(event_list.EventListError) as err:
        event_list.get_event(99)
    assert err.value.status_code == 404


@pytest.mark.parametrize("event_id", [None, True, 0, -1, "1", 1.5, 2_147_483_648])
def test_bad_id(database, event_id):
    with pytest.raises(event_list.EventListError) as err:
        event_list.get_event(event_id)
    assert err.value.status_code == 400

"""Constraints the database must enforce (the PaperPulse lesson: no SQLite)."""
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from andsoforth.models import Channel, Episode, Job, Source


def _channel(session, slug="ml") -> Channel:
    ch = Channel(slug=slug, name="Machine Learning", color="#3355aa", default_profile="standard",
                 feed_title="and so on and so forth: ML")
    session.add(ch)
    session.flush()
    return ch


def _episode(session, channel, eid="20261213-chinchilla-3f2a", **kw) -> Episode:
    ep = Episode(id=eid, channel_id=channel.id, profile="standard", banter="playful", **kw)
    session.add(ep)
    session.flush()
    return ep


def test_defaults(db_session):
    ep = _episode(db_session, _channel(db_session))
    db_session.refresh(ep)
    assert ep.status == "new"
    assert ep.cast == "duo"
    assert ep.cold_open is True
    assert ep.cost_chars == 0
    assert ep.created_at is not None


def test_foreign_key_is_enforced(db_session):
    db_session.add(Episode(id="x", channel_id=999_999, profile="standard", banter="off"))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_channel_with_episodes_cannot_be_deleted(db_session):
    ch = _channel(db_session)
    _episode(db_session, ch)
    db_session.delete(ch)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_deleting_episode_cascades_to_sources_and_jobs(db_session):
    ep = _episode(db_session, _channel(db_session))
    ep.sources.append(Source(kind="pdf", authors=["J. Hoffmann"], title="Chinchilla"))
    db_session.add(Job(episode_id=ep.id))
    db_session.flush()

    db_session.delete(ep)
    db_session.flush()
    assert db_session.scalars(select(Source)).all() == []
    assert db_session.scalars(select(Job)).all() == []


@pytest.mark.parametrize(
    "field,value",
    [("signoff_by", "iris"), ("status", "done"), ("current_step", 9)],
)
def test_check_constraints(db_session, field, value):
    ch = _channel(db_session)
    with pytest.raises(IntegrityError):
        _episode(db_session, ch, **{field: value})
    db_session.rollback()


def test_episode_number_unique_per_channel(db_session):
    ml = _channel(db_session, "ml")
    bio = _channel(db_session, "bio")
    _episode(db_session, ml, "a", number=1)
    _episode(db_session, bio, "b", number=1)  # other channel: fine
    with pytest.raises(IntegrityError):
        _episode(db_session, ml, "c", number=1)
    db_session.rollback()


def test_authors_roundtrip_as_list(db_session):
    ep = _episode(db_session, _channel(db_session))
    ep.sources.append(Source(kind="arxiv", arxiv_id="2203.15556", authors=["A", "B"]))
    db_session.flush()
    db_session.expire_all()
    src = db_session.scalars(select(Source)).one()
    assert src.authors == ["A", "B"]
    assert src.position == 1

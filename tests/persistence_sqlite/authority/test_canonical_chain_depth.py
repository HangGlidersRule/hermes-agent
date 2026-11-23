"""Regression: discarding a lost turn must follow compression lineages deeper than 100 sessions.

``_canonical_chain`` walked a fixed 100 steps while the store's own chain walk goes up to ``_CHAIN_CAP``.
A long-lived chat whose compression lineage is deeper than 100 (one real Discord channel reached 393)
had every ``/discard`` and lost-turn recovery refused as ``admission_conflict``, so the chat stayed
paused for good.
"""
import pytest

from persistence.core.errors import AuthorityRefusal
from persistence.sqlite.authority import _admission_store
from persistence.sqlite.conversation._store import compression
from persistence.sqlite.conversation._store.compression import get_compression_chain
from persistence.sqlite.conversation._store.sessions import create_session, end_session


def _lineage(holder, depth):
    ids = [f's{i:04d}' for i in range(depth)]
    for i, sid in enumerate(ids):
        create_session(holder, sid, 'test', parent_session_id=ids[i - 1] if i else None)
        if i < depth - 1:
            end_session(holder, sid, end_reason='compression')
    return ids


@pytest.mark.parametrize('depth', [2, 101, 393])
def test_canonical_chain_reaches_the_tip_of_a_deep_lineage(store, depth):
    holder = store.holder()
    ids = _lineage(holder, depth)
    with holder._read_ctx() as conn:
        assert _admission_store._canonical_chain(conn, ids[0]) == ids
    assert get_compression_chain(holder, ids[0]) == ids  # the two walkers agree


def test_canonical_chain_still_refuses_beyond_the_shared_cap(store, monkeypatch):
    holder = store.holder()
    ids = _lineage(holder, 8)
    monkeypatch.setattr(compression, '_CHAIN_CAP', 5)
    with holder._read_ctx() as conn, pytest.raises(AuthorityRefusal, match='admission_conflict'):
        _admission_store._canonical_chain(conn, ids[0])

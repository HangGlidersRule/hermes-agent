"""Regression: ``/discard`` says so when the store refuses a lost turn.

``discard_lost_turns`` logged a refused ``resolve_unknown`` and then answered "Nothing to discard", the same
reply as a chat with no lost turn, while the lost turn stayed and the chat stayed paused.
"""
from types import SimpleNamespace

import pytest

from gateway import slash_commands_session as session_commands
from persistence.core.errors import AuthorityRefusal


class _Admissions:
    def __init__(self, rows):
        self.rows = rows

    def list(self, *, session_id):
        return self.rows


class _Authority:
    profile_id = 'p'

    def __init__(self, refuse):
        self.refuse = refuse

    async def resolve_unknown_as_owner(self, ref, admission_id, generation):
        if self.refuse:
            raise AuthorityRefusal('admission_conflict')


def _lost(admission_id):
    return SimpleNamespace(status='unknown', admission_id=admission_id, generation=1)


@pytest.mark.asyncio
async def test_a_refused_discard_names_the_refusal_and_the_pause(monkeypatch):
    rows = [_lost('a1'), _lost('a2')]
    monkeypatch.setattr(session_commands, '_authority_store', lambda authority: SimpleNamespace(admissions=_Admissions(rows)))
    reply = await session_commands.discard_lost_turns(_Authority(refuse=True), 's')
    assert 'admission_conflict' in reply and '2' in reply and 'paused' in reply, reply
    assert 'nothing' not in reply.lower(), reply


@pytest.mark.asyncio
async def test_a_discard_that_goes_through_still_reports_the_count(monkeypatch):
    rows = [_lost('a1')]
    monkeypatch.setattr(session_commands, '_authority_store', lambda authority: SimpleNamespace(admissions=_Admissions(rows)))
    reply = await session_commands.discard_lost_turns(_Authority(refuse=False), 's')
    assert '1' in reply and 'discard' in reply.lower() and 'paused' not in reply, reply

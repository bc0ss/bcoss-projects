"""Tests for arena_overlay.logrecords Player.log record framing."""
from arena_overlay import logrecords


def test_form1_inline_payload():
    lines = ['[UnityCrossThreadLogger]==> BotDraft_DraftPick {"a": 1}']
    recs = list(logrecords.iter_records(lines))
    assert recs == [{'dir': '==>', 'name': 'BotDraft_DraftPick', 'payload': {'a': 1}}]


def test_form1_next_line_payload():
    lines = ['<== BotDraft_DraftStatus(abc-1)', '{"b": 2}']
    recs = list(logrecords.iter_records(lines))
    assert recs == [{'dir': '<==', 'name': 'BotDraft_DraftStatus', 'payload': {'b': 2}}]


def test_form1_multiline_payload():
    lines = ['==> BotDraft_DraftPick', '{', '  "c": 3', '}']
    recs = list(logrecords.iter_records(lines))
    assert recs == [{'dir': '==>', 'name': 'BotDraft_DraftPick', 'payload': {'c': 3}}]


def test_form2_event_line():
    lines = [
        '[UnityCrossThreadLogger]12/3/2026 2:35:00 PM: Match to X: GreToClientEvent',
        '{"d": 4}',
    ]
    recs = list(logrecords.iter_records(lines))
    assert recs == [{'dir': '<==', 'name': 'GreToClientEvent', 'payload': {'d': 4}}]


def test_unfinished_record_dropped_by_new_header():
    lines = ['==> BotDraft_DraftPick {"e": ', '<== Foo {"f": 5}']
    recs = list(logrecords.iter_records(lines))
    assert recs == [{'dir': '<==', 'name': 'Foo', 'payload': {'f': 5}}]


def test_garbage_and_non_dict_yield_nothing():
    lines = [
        'random garbage',
        '==> BotDraft_DraftPick [1, 2]',
        '<== Foo {"bad": json',
    ]
    assert list(logrecords.iter_records(lines)) == []

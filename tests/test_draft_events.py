"""Tests for draft event extraction from MTG Arena Player.log records."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arena_overlay import draft_events


def test_a_botdraft_status():
    record = {
        "dir": "<==",
        "name": "BotDraft_DraftStatus",
        "payload": {
            "PackNumber": 1,
            "PickNumber": 2,
            "DraftPack": ["111", "222", "333"],
        },
    }
    assert draft_events.extract(record) == [
        {"type": "draft_pack", "pack_number": 1, "pick_number": 2,
         "card_ids": [111, 222, 333]}
    ]


def test_a_draft_status_name_variant():
    record = {
        "dir": "<==",
        "name": "Draft.DraftStatus",
        "payload": {
            "PackNumber": 0,
            "PickNumber": 1,
            "DraftPack": ["42"],
        },
    }
    assert draft_events.extract(record) == [
        {"type": "draft_pack", "pack_number": 0, "pick_number": 1,
         "card_ids": [42]}
    ]


def test_a_with_picked_cards_adds_pool_event():
    record = {
        "dir": "<==",
        "name": "BotDraft_DraftStatus",
        "payload": {
            "PackNumber": 2,
            "PickNumber": 3,
            "DraftPack": ["1", "2"],
            "PickedCards": ["7", "8", "9"],
        },
    }
    assert draft_events.extract(record) == [
        {"type": "draft_pack", "pack_number": 2, "pick_number": 3,
         "card_ids": [1, 2]},
        {"type": "draft_pool", "card_ids": [7, 8, 9]},
    ]


def test_a_empty_picked_cards_no_pool_event():
    record = {
        "dir": "<==",
        "name": "Draft.DraftStatus",
        "payload": {
            "PackNumber": 1,
            "PickNumber": 1,
            "DraftPack": ["5"],
            "PickedCards": [],
        },
    }
    assert draft_events.extract(record) == [
        {"type": "draft_pack", "pack_number": 1, "pick_number": 1,
         "card_ids": [5]}
    ]


def test_a_missing_keys_returns_empty():
    record = {
        "dir": "<==",
        "name": "BotDraft_DraftStatus",
        "payload": {"PackNumber": 1},
    }
    assert draft_events.extract(record) == []


def test_a_non_digit_ids_returns_empty():
    record = {
        "dir": "<==",
        "name": "BotDraft_DraftStatus",
        "payload": {
            "PackNumber": 1,
            "PickNumber": 1,
            "DraftPack": ["12", "abc"],
        },
    }
    assert draft_events.extract(record) == []


def test_b_botdraft_pick():
    request = '{"PickInfo": {"CardId": "87654", "PackNumber": 0, "PickNumber": 1}}'
    record = {
        "dir": "==>",
        "name": "BotDraft_DraftPick",
        "payload": {"id": "abc", "request": request},
    }
    assert draft_events.extract(record) == [
        {"type": "draft_pick", "pack_number": 0, "pick_number": 1,
         "card_id": 87654}
    ]


def test_b_makepick_name_variant():
    request = '{"PickInfo": {"CardId": "123", "PackNumber": 2, "PickNumber": 5}}'
    record = {
        "dir": "==>",
        "name": "Draft.MakePick",
        "payload": {"id": "x", "request": request},
    }
    assert draft_events.extract(record) == [
        {"type": "draft_pick", "pack_number": 2, "pick_number": 5,
         "card_id": 123}
    ]


def test_b_malformed_request_returns_empty():
    record = {
        "dir": "==>",
        "name": "BotDraft_DraftPick",
        "payload": {"id": "x", "request": "not json"},
    }
    assert draft_events.extract(record) == []


def test_b_missing_pickinfo_returns_empty():
    record = {
        "dir": "==>",
        "name": "Draft.MakePick",
        "payload": {"id": "x", "request": "{}"},
    }
    assert draft_events.extract(record) == []


def test_c_setdeck():
    request = ('{"Deck": {"MainDeck": [{"cardId": 87654, "quantity": 2}], '
               '"Sideboard": [{"cardId": 1, "quantity": 1}]}}')
    record = {
        "dir": "==>",
        "name": "Event_SetDeck",
        "payload": {"id": "y", "request": request},
    }
    assert draft_events.extract(record) == [
        {"type": "deck_submitted", "source": "draft",
         "main": [[87654, 2]], "sideboard": [[1, 1]]}
    ]


def test_c_setdeck_name_variant():
    request = ('{"Deck": {"MainDeck": [{"cardId": 10, "quantity": 1}, '
               '{"cardId": 20, "quantity": 1}], "Sideboard": []}}')
    record = {
        "dir": "==>",
        "name": "Deck.SetDeck",
        "payload": {"id": "z", "request": request},
    }
    assert draft_events.extract(record) == [
        {"type": "deck_submitted", "source": "draft",
         "main": [[10, 1], [20, 1]], "sideboard": []}
    ]


def test_c_malformed_returns_empty():
    record = {
        "dir": "==>",
        "name": "Event_SetDeck",
        "payload": {"id": "z", "request": "oops"},
    }
    assert draft_events.extract(record) == []


def test_unknown_record_returns_empty():
    assert draft_events.extract({"dir": "<==", "name": "Other", "payload": {}}) == []
    assert draft_events.extract({"dir": "==>", "name": "Other", "payload": {}}) == []

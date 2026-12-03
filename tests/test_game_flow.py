"""Tests for game flow extraction from MTG Arena Player.log records."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from arena_overlay.game_flow import extract


def _record(dir_, name, payload):
    return {"dir": dir_, "name": name, "payload": payload}


def test_connect_resp_deck():
    payload = {
        "greToClientEvent": {
            "greToClientMessages": [
                {
                    "type": "GREMessageType_ConnectResp",
                    "connectResp": {
                        "deckMessage": {
                            "deckCards": [1, 2, 3, 4],
                            "sideboardCards": [5, 6],
                        }
                    },
                }
            ]
        }
    }
    events = extract(_record("<==", "GreToClientEvent", payload))
    assert events == [
        {
            "type": "deck_submitted",
            "source": "match",
            "main": [1, 2, 3, 4],
            "sideboard": [5, 6],
        }
    ]


def test_mulligan_req_with_count():
    payload = {
        "greToClientEvent": {
            "greToClientMessages": [
                {
                    "type": "GREMessageType_MulliganReq",
                    "systemSeatIds": [1],
                    "mulliganReq": {"mulliganCount": 2},
                }
            ]
        }
    }
    events = extract(_record("<==", "GreToClientEvent", payload))
    assert events == [{"type": "mulligan_offer", "seat_id": 1, "mulligan_count": 2}]


def test_mulligan_req_without_count_defaults_zero():
    payload = {
        "greToClientEvent": {
            "greToClientMessages": [
                {
                    "type": "GREMessageType_MulliganReq",
                    "systemSeatIds": [2],
                    "mulliganReq": {},
                }
            ]
        }
    }
    events = extract(_record("<==", "GreToClientEvent", payload))
    assert events == [{"type": "mulligan_offer", "seat_id": 2, "mulligan_count": 0}]


def test_match_start_never_contains_player_name():
    payload = {
        "matchGameRoomStateChangedEvent": {
            "gameRoomInfo": {
                "stateType": "MatchGameRoomStateType_Playing",
                "gameRoomConfig": {
                    "matchId": "abc123",
                    "reservedPlayers": [
                        {"systemSeatId": 0, "playerName": "Alice", "teamId": 0},
                        {"systemSeatId": 1, "playerName": "Bob", "teamId": 1},
                    ],
                },
            }
        }
    }
    events = extract(_record("<==", "MatchGameRoomStateChangedEvent", payload))
    assert events == [
        {
            "type": "match_start",
            "match_id": "abc123",
            "seats": [
                {"seat_id": 0, "team_id": 0},
                {"seat_id": 1, "team_id": 1},
            ],
        }
    ]
    assert "Alice" not in str(events)
    assert "Bob" not in str(events)
    assert "playerName" not in str(events)


def test_game_result_entries_in_order():
    payload = {
        "matchGameRoomStateChangedEvent": {
            "gameRoomInfo": {
                "stateType": "MatchGameRoomStateType_Finished",
                "gameRoomConfig": {"matchId": "m42"},
                "finalMatchResult": {
                    "matchId": "m42",
                    "resultList": [
                        {"scope": "game", "result": "win", "winningTeamId": 0},
                        {"scope": "match", "result": "win", "winningTeamId": 0},
                    ],
                },
            }
        }
    }
    events = extract(_record("<==", "MatchGameRoomStateChangedEvent", payload))
    assert events == [
        {
            "type": "game_result",
            "match_id": "m42",
            "scope": "game",
            "result": "win",
            "winning_team_id": 0,
        },
        {
            "type": "game_result",
            "match_id": "m42",
            "scope": "match",
            "result": "win",
            "winning_team_id": 0,
        },
    ]


def test_malformed_records_return_empty_list():
    assert extract(_record("<==", "GreToClientEvent", {})) == []
    assert extract(_record("<==", "GreToClientEvent", {"greToClientEvent": {}})) == []
    assert extract(_record("<==", "GreToClientEvent", {"greToClientEvent": {"greToClientMessages": "nope"}})) == []
    assert extract(_record("<==", "MatchGameRoomStateChangedEvent", {})) == []
    assert extract(_record("<==", "MatchGameRoomStateChangedEvent", {"matchGameRoomStateChangedEvent": {}})) == []
    assert extract(_record("==>", "GreToClientEvent", {"greToClientEvent": {"greToClientMessages": []}})) == []
    assert extract(_record("<==", "SomeOtherEvent", {"foo": 1})) == []
    assert extract({}) == []
    assert extract({"dir": "<==", "name": "GreToClientEvent"}) == []


def test_mixed_messages_preserve_order():
    payload = {
        "greToClientEvent": {
            "greToClientMessages": [
                {
                    "type": "GREMessageType_ConnectResp",
                    "connectResp": {
                        "deckMessage": {"deckCards": [10], "sideboardCards": []}
                    },
                },
                {
                    "type": "GREMessageType_MulliganReq",
                    "systemSeatIds": [3],
                    "mulliganReq": {"mulliganCount": 1},
                },
                {"type": "GREMessageType_Unknown"},
            ]
        }
    }
    events = extract(_record("<==", "GreToClientEvent", payload))
    assert events == [
        {"type": "deck_submitted", "source": "match", "main": [10], "sideboard": []},
        {"type": "mulligan_offer", "seat_id": 3, "mulligan_count": 1},
    ]

"""Tests for arena_overlay.game_state.extract (slice 2d-r2)."""
from arena_overlay.game_state import extract


def _record():
    return {
        'dir': '<==',
        'name': 'GreToClientEvent',
        'payload': {
            'greToClientEvent': {
                'greToClientMessages': [
                    {
                        'type': 'GREMessageType_GameStateMessage',
                        'gameStateMessage': {
                            'turnInfo': {
                                'turnNumber': 1,
                                'activePlayer': 1,
                                'phase': 'Phase_Main1',
                                'step': 'Step_Upkeep',
                            },
                            'gameObjects': [
                                {'instanceId': 100, 'grpId': 87654},
                                {'instanceId': 101, 'grpId': 11111},
                            ],
                            'zones': [
                                {'zoneId': 31, 'type': 'ZoneType_Hand',
                                 'ownerSeatId': 1, 'objectInstanceIds': [100, 101, 999]},
                                {'zoneId': 28, 'type': 'ZoneType_Battlefield',
                                 'objectInstanceIds': [100]},
                                {'zoneId': 5, 'type': 'ZoneType_Library',
                                 'ownerSeatId': 1, 'objectInstanceIds': [7]},
                            ],
                        },
                    }
                ]
            }
        },
    }


def test_full_fixture():
    result = extract(_record())
    assert result == [
        {'type': 'turn', 'turn_number': 1, 'active_player': 1,
         'phase': 'Phase_Main1', 'step': 'Step_Upkeep'},
        {'type': 'zone_snapshot', 'zone': 'hand', 'seat_id': 1,
         'instance_ids': [100, 101, 999], 'card_ids': [87654, 11111, None],
         'turn_number': 1},
        {'type': 'zone_snapshot', 'zone': 'battlefield', 'seat_id': None,
         'instance_ids': [100], 'card_ids': [87654], 'turn_number': 1},
    ]


def test_wrong_name_returns_empty():
    rec = _record()
    rec['name'] = 'SomeOtherEvent'
    assert extract(rec) == []


def test_wrong_dir_returns_empty():
    rec = _record()
    rec['dir'] = '==>'
    assert extract(rec) == []


def test_no_payload_returns_empty():
    assert extract({'dir': '<==', 'name': 'GreToClientEvent'}) == []


def test_other_message_type_returns_empty():
    rec = _record()
    rec['payload']['greToClientEvent']['greToClientMessages'][0]['type'] = 'GREMessageType_Other'
    assert extract(rec) == []


def test_no_turn_info_turn_is_none():
    rec = _record()
    del rec['payload']['greToClientEvent']['greToClientMessages'][0]['gameStateMessage']['turnInfo']
    result = extract(rec)
    assert all(e['type'] == 'zone_snapshot' for e in result)
    assert all(e['turn_number'] is None for e in result)


def test_non_int_turn_number_no_turn_event():
    rec = _record()
    rec['payload']['greToClientEvent']['greToClientMessages'][0]['gameStateMessage']['turnInfo']['turnNumber'] = '1'
    result = extract(rec)
    assert all(e['type'] != 'turn' for e in result)
    assert result[0]['turn_number'] is None


def test_malformed_record_returns_empty():
    assert extract({'dir': '<==', 'name': 'GreToClientEvent', 'payload': 'not-a-dict'}) == []
    assert extract({'dir': '<==', 'name': 'GreToClientEvent',
                    'payload': {'greToClientEvent': 'bad'}}) == []
    assert extract({'dir': '<==', 'name': 'GreToClientEvent',
                    'payload': {'greToClientEvent': {'greToClientMessages': 'bad'}}}) == []

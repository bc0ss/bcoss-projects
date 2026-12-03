"""Tests for game zone-transfer extraction (draws, plays, casts)."""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from arena_overlay.game_transfers import extract


def _record(messages):
    return {
        'dir': '<==',
        'name': 'GreToClientEvent',
        'payload': {'greToClientEvent': {'greToClientMessages': messages}},
    }


def _gsm(turn_number=None, game_objects=None, annotations=None):
    gsm = {}
    if turn_number is not None:
        gsm['turnInfo'] = {'turnNumber': turn_number}
    if game_objects is not None:
        gsm['gameObjects'] = game_objects
    if annotations is not None:
        gsm['annotations'] = annotations
    return {'type': 'GREMessageType_GameStateMessage', 'gameStateMessage': gsm}


def test_literal_fixture():
    record = {'dir': '<==', 'name': 'GreToClientEvent', 'payload': {'greToClientEvent': {'greToClientMessages': [{'type': 'GREMessageType_GameStateMessage', 'gameStateMessage': {'turnInfo': {'turnNumber': 3}, 'gameObjects': [{'instanceId': 100, 'grpId': 87654}], 'annotations': [{'type': ['AnnotationType_ZoneTransfer'], 'affectedIds': [100], 'details': [{'key': 'zone_src', 'type': 'KeyValuePairValueType_int32', 'valueInt32': [31]}, {'key': 'category', 'type': 'KeyValuePairValueType_string', 'valueString': ['Draw']}]}, {'type': ['AnnotationType_ZoneTransfer'], 'affectedIds': [200], 'details': [{'key': 'category', 'type': 'KeyValuePairValueType_string', 'valueString': ['PlayLand']}]}, {'type': ['AnnotationType_ObjectIdChanged'], 'affectedIds': [100]}]}}]}}}
    expected = [
        {'type': 'zone_transfer', 'category': 'Draw', 'instance_id': 100, 'card_id': 87654, 'turn_number': 3},
        {'type': 'zone_transfer', 'category': 'PlayLand', 'instance_id': 200, 'card_id': None, 'turn_number': 3},
    ]
    assert extract(record) == expected


def test_no_turn_info_gives_none_turn():
    record = _record([_gsm(game_objects=[{'instanceId': 1, 'grpId': 2}],
                           annotations=[{'type': ['AnnotationType_ZoneTransfer'],
                                        'affectedIds': [1],
                                        'details': [{'key': 'category', 'valueString': ['CastSpell']}]}])])
    assert extract(record) == [{'type': 'zone_transfer', 'category': 'CastSpell',
                               'instance_id': 1, 'card_id': 2, 'turn_number': None}]


def test_non_int_turn_number_gives_none():
    record = _record([_gsm(turn_number='3',
                           annotations=[{'type': ['AnnotationType_ZoneTransfer'],
                                        'affectedIds': [1],
                                        'details': [{'key': 'category', 'valueString': ['Resolve']}]}])])
    assert extract(record) == [{'type': 'zone_transfer', 'category': 'Resolve',
                               'instance_id': 1, 'card_id': None, 'turn_number': None}]


def test_annotation_without_category_is_skipped():
    record = _record([_gsm(turn_number=1,
                           annotations=[{'type': ['AnnotationType_ZoneTransfer'],
                                        'affectedIds': [1],
                                        'details': [{'key': 'zone_src', 'valueInt32': [31]}]}])])
    assert extract(record) == []


def test_empty_category_string_is_skipped():
    record = _record([_gsm(turn_number=1,
                           annotations=[{'type': ['AnnotationType_ZoneTransfer'],
                                        'affectedIds': [1],
                                        'details': [{'key': 'category', 'valueString': []}]}])])
    assert extract(record) == []


def test_wrong_record_name_returns_empty():
    record = {'dir': '<==', 'name': 'OtherEvent', 'payload': {'greToClientEvent': {'greToClientMessages': []}}}
    assert extract(record) == []


def test_wrong_dir_returns_empty():
    record = {'dir': '==>', 'name': 'GreToClientEvent', 'payload': {'greToClientEvent': {'greToClientMessages': []}}}
    assert extract(record) == []


def test_no_payload_returns_empty():
    record = {'dir': '<==', 'name': 'GreToClientEvent'}
    assert extract(record) == []


def test_missing_keys_return_empty():
    record = {'dir': '<==', 'name': 'GreToClientEvent', 'payload': {}}
    assert extract(record) == []


def test_non_dict_record_returns_empty():
    assert extract(None) == []
    assert extract('not a dict') == []


def test_non_state_messages_ignored():
    record = _record([{'type': 'GREMessageType_Other', 'gameStateMessage': {}}])
    assert extract(record) == []


def test_category_passes_through_unchanged():
    record = _record([_gsm(turn_number=5,
                           game_objects=[{'instanceId': 7, 'grpId': 42}],
                           annotations=[{'type': ['AnnotationType_ZoneTransfer'],
                                        'affectedIds': [7],
                                        'details': [{'key': 'category', 'valueString': ['Discard']}]}])])
    assert extract(record) == [{'type': 'zone_transfer', 'category': 'Discard',
                               'instance_id': 7, 'card_id': 42, 'turn_number': 5}]

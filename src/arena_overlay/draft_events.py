"""Extract draft events from MTG Arena Player.log records.

The record shapes handled here are what this code assumes about MTG
Arena's Player.log and must be checked against a real log.
"""

import json


_STATUS_NAMES = ("BotDraft_DraftStatus", "Draft.DraftStatus")
_PICK_NAMES = ("BotDraft_DraftPick", "Draft.MakePick")
_DECK_NAMES = ("Event_SetDeck", "Deck.SetDeck")


def _digit_ids(value):
    """Return a list of ints if value is a list of digit strings, else None."""
    if not isinstance(value, list):
        return None
    result = []
    for item in value:
        if not isinstance(item, str) or not item.isdigit():
            return None
        result.append(int(item))
    return result


def _parse_request(payload):
    """Parse the request string of a payload into a dict, or None."""
    if not isinstance(payload, dict):
        return None
    request = payload.get("request")
    if not isinstance(request, str):
        return None
    try:
        parsed = json.loads(request)
    except (ValueError, TypeError):
        return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def _extract_status(record):
    payload = record.get("payload")
    if not isinstance(payload, dict):
        return []
    pack_number = payload.get("PackNumber")
    pick_number = payload.get("PickNumber")
    if not isinstance(pack_number, int) or isinstance(pack_number, bool):
        return []
    if not isinstance(pick_number, int) or isinstance(pick_number, bool):
        return []
    card_ids = _digit_ids(payload.get("DraftPack"))
    if card_ids is None:
        return []
    events = [
        {
            "type": "draft_pack",
            "pack_number": pack_number,
            "pick_number": pick_number,
            "card_ids": card_ids,
        }
    ]
    picked = payload.get("PickedCards")
    if isinstance(picked, list) and picked:
        picked_ids = _digit_ids(picked)
        if picked_ids is not None:
            events.append({"type": "draft_pool", "card_ids": picked_ids})
    return events


def _extract_pick(record):
    parsed = _parse_request(record.get("payload"))
    if parsed is None:
        return []
    pick_info = parsed.get("PickInfo")
    if not isinstance(pick_info, dict):
        return []
    card_id = pick_info.get("CardId")
    pack_number = pick_info.get("PackNumber")
    pick_number = pick_info.get("PickNumber")
    if not isinstance(card_id, str) or not card_id.isdigit():
        return []
    if not isinstance(pack_number, int) or isinstance(pack_number, bool):
        return []
    if not isinstance(pick_number, int) or isinstance(pick_number, bool):
        return []
    return [
        {
            "type": "draft_pick",
            "pack_number": pack_number,
            "pick_number": pick_number,
            "card_id": int(card_id),
        }
    ]


def _extract_deck(record):
    parsed = _parse_request(record.get("payload"))
    if parsed is None:
        return []
    deck = parsed.get("Deck")
    if not isinstance(deck, dict):
        return []
    main = deck.get("MainDeck")
    sideboard = deck.get("Sideboard")
    if not isinstance(main, list) or not isinstance(sideboard, list):
        return []
    main_list = []
    for entry in main:
        if not isinstance(entry, dict):
            return []
        card_id = entry.get("cardId")
        quantity = entry.get("quantity")
        if not isinstance(card_id, int) or isinstance(card_id, bool):
            return []
        if not isinstance(quantity, int) or isinstance(quantity, bool):
            return []
        main_list.append([card_id, quantity])
    sideboard_list = []
    for entry in sideboard:
        if not isinstance(entry, dict):
            return []
        card_id = entry.get("cardId")
        quantity = entry.get("quantity")
        if not isinstance(card_id, int) or isinstance(card_id, bool):
            return []
        if not isinstance(quantity, int) or isinstance(quantity, bool):
            return []
        sideboard_list.append([card_id, quantity])
    return [
        {
            "type": "deck_submitted",
            "source": "draft",
            "main": main_list,
            "sideboard": sideboard_list,
        }
    ]


def extract(record):
    """Extract draft events from a single Player.log record.

    Never raises; unknown or malformed records return [].
    """
    if not isinstance(record, dict):
        return []
    direction = record.get("dir")
    name = record.get("name")
    if direction == "<==" and name in _STATUS_NAMES:
        return _extract_status(record)
    if direction == "==>" and name in _PICK_NAMES:
        return _extract_pick(record)
    if direction == "==>" and name in _DECK_NAMES:
        return _extract_deck(record)
    return []

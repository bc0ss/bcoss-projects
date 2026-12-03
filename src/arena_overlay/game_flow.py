"""Game flow extraction from MTG Arena Player.log records.

The shapes handled here (GreToClientEvent messages, MatchGameRoomStateChangedEvent
payloads) are what this code assumes about MTG Arena's Player.log and must be
checked against a real log.
"""


def _as_dict(value):
    return value if isinstance(value, dict) else {}


def _gre_to_client_events(record):
    payload = _as_dict(record.get("payload"))
    event = _as_dict(payload.get("greToClientEvent"))
    messages = event.get("greToClientMessages")
    if not isinstance(messages, list):
        return []
    events = []
    for msg in messages:
        msg = _as_dict(msg)
        msg_type = msg.get("type")
        if msg_type == "GREMessageType_ConnectResp":
            connect_resp = _as_dict(msg.get("connectResp"))
            deck_message = _as_dict(connect_resp.get("deckMessage"))
            deck_cards = deck_message.get("deckCards")
            sideboard_cards = deck_message.get("sideboardCards")
            if not isinstance(deck_cards, list) or not isinstance(sideboard_cards, list):
                continue
            events.append(
                {
                    "type": "deck_submitted",
                    "source": "match",
                    "main": list(deck_cards),
                    "sideboard": list(sideboard_cards),
                }
            )
        elif msg_type == "GREMessageType_MulliganReq":
            seat_ids = msg.get("systemSeatIds")
            if not isinstance(seat_ids, list) or not seat_ids:
                continue
            mulligan_req = _as_dict(msg.get("mulliganReq"))
            count = mulligan_req.get("mulliganCount", 0)
            if not isinstance(count, int):
                count = 0
            events.append(
                {
                    "type": "mulligan_offer",
                    "seat_id": seat_ids[0],
                    "mulligan_count": count,
                }
            )
    return events


def _match_room_state_events(record):
    payload = _as_dict(record.get("payload"))
    event = _as_dict(payload.get("matchGameRoomStateChangedEvent"))
    room_info = _as_dict(event.get("gameRoomInfo"))
    if not room_info:
        return []
    config = _as_dict(room_info.get("gameRoomConfig"))
    match_id = config.get("matchId")
    events = []
    if room_info.get("stateType") == "MatchGameRoomStateType_Playing":
        seats = []
        for player in config.get("reservedPlayers") or []:
            player = _as_dict(player)
            if "systemSeatId" not in player:
                continue
            seats.append(
                {"seat_id": player["systemSeatId"], "team_id": player.get("teamId")}
            )
        events.append(
            {"type": "match_start", "match_id": match_id, "seats": seats}
        )
    final_result = _as_dict(room_info.get("finalMatchResult"))
    result_list = final_result.get("resultList")
    if isinstance(result_list, list):
        for entry in result_list:
            entry = _as_dict(entry)
            events.append(
                {
                    "type": "game_result",
                    "match_id": final_result.get("matchId", match_id),
                    "scope": entry.get("scope"),
                    "result": entry.get("result"),
                    "winning_team_id": entry.get("winningTeamId"),
                }
            )
    return events


def extract(record: dict) -> list:
    """Extract game flow events from a single Player.log record.

    Never raises; unknown or malformed records return [].
    """
    try:
        if not isinstance(record, dict):
            return []
        if record.get("dir") != "<==":
            return []
        name = record.get("name")
        if name == "GreToClientEvent":
            return _gre_to_client_events(record)
        if name == "MatchGameRoomStateChangedEvent":
            return _match_room_state_events(record)
        return []
    except Exception:
        return []

"""Game state extraction for MTG Arena Player.log records (slice 2d-r2).

The shapes handled here are what this code assumes about MTG Arena's
Player.log and must be checked against a real log.
"""

ZONES = {
    'ZoneType_Hand': 'hand',
    'ZoneType_Battlefield': 'battlefield',
    'ZoneType_Graveyard': 'graveyard',
    'ZoneType_Exile': 'exile',
    'ZoneType_Stack': 'stack',
}


def extract(record: dict) -> list:
    """Extract turn and zone snapshot events from a Player.log record.

    Returns [] unless the record is a '<==' 'GreToClientEvent'. Never raises.
    """
    if record.get('dir') != '<==' or record.get('name') != 'GreToClientEvent':
        return []
    try:
        messages = record['payload']['greToClientEvent']['greToClientMessages']
        events = []
        for msg in messages:
            if not isinstance(msg, dict) or msg.get('type') != 'GREMessageType_GameStateMessage':
                continue
            gsm = msg['gameStateMessage']
            turn = None
            turn_info = gsm.get('turnInfo')
            if isinstance(turn_info, dict) and isinstance(turn_info.get('turnNumber'), int):
                turn = turn_info['turnNumber']
                events.append({
                    'type': 'turn',
                    'turn_number': turn,
                    'active_player': turn_info.get('activePlayer'),
                    'phase': turn_info.get('phase'),
                    'step': turn_info.get('step'),
                })
            objects = {
                o['instanceId']: o['grpId']
                for o in gsm.get('gameObjects', [])
                if 'instanceId' in o and 'grpId' in o
            }
            for zone in gsm.get('zones', []):
                if zone.get('type') not in ZONES:
                    continue
                ids = zone.get('objectInstanceIds')
                if not isinstance(ids, list):
                    continue
                events.append({
                    'type': 'zone_snapshot',
                    'zone': ZONES[zone['type']],
                    'seat_id': zone.get('ownerSeatId'),
                    'instance_ids': list(ids),
                    'card_ids': [objects.get(i) for i in ids],
                    'turn_number': turn,
                })
        return events
    except (KeyError, TypeError, AttributeError):
        return []

"""Extract zone-transfer events (draws, plays, casts) from MTG Arena log records.

The shapes handled here are what this code assumes about MTG Arena's
Player.log and must be checked against a real log.
"""


def extract(record: dict) -> list:
    """Return zone-transfer dicts for a GreToClientEvent record, else []."""
    try:
        if record.get('dir') != '<==' or record.get('name') != 'GreToClientEvent':
            return []
        messages = record['payload']['greToClientEvent']['greToClientMessages']
        results = []
        for msg in messages:
            if msg.get('type') != 'GREMessageType_GameStateMessage':
                continue
            gsm = msg['gameStateMessage']
            turn = None
            turn_info = gsm.get('turnInfo')
            if isinstance(turn_info, dict):
                candidate = turn_info.get('turnNumber')
                if isinstance(candidate, int):
                    turn = candidate
            objects = {o['instanceId']: o['grpId']
                       for o in gsm.get('gameObjects', [])
                       if 'instanceId' in o and 'grpId' in o}
            for annotation in gsm.get('annotations', []):
                if 'AnnotationType_ZoneTransfer' not in annotation.get('type', []):
                    continue
                if not annotation.get('affectedIds'):
                    continue
                category = None
                for d in annotation.get('details', []):
                    if d.get('key') == 'category' and d.get('valueString'):
                        category = d['valueString'][0]
                if category is None:
                    continue
                instance_id = annotation['affectedIds'][0]
                results.append({
                    'type': 'zone_transfer',
                    'category': category,
                    'instance_id': instance_id,
                    'card_id': objects.get(instance_id),
                    'turn_number': turn,
                })
        return results
    except (KeyError, TypeError, AttributeError):
        return []

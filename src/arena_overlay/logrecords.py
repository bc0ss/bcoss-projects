"""Player.log record framing for MTG Arena logs.

The shapes handled here are what this code assumes about MTG Arena's
Player.log and must be checked against a real log.
"""
import json
import re

ARROW = re.compile(r'(==>|<==)\s*([A-Za-z0-9_.]+)')
FORM2 = re.compile(r':\s*(GreToClientEvent|MatchGameRoomStateChangedEvent)\s*$')
MAX_LINES = 400


def _header(line):
    m = ARROW.search(line)
    if m:
        return (m.group(1), m.group(2), line[m.end():])
    m = FORM2.search(line)
    if m:
        return ('<==', m.group(1), '')
    return None


def _load(parts):
    text = '\n'.join(parts).strip()
    try:
        value = json.loads(text)
    except ValueError:
        return None
    if isinstance(value, dict):
        return value
    return None


def iter_records(lines):
    pending = None
    for raw in lines:
        line = raw.rstrip('\r\n')
        head = _header(line)
        if head is not None:
            pending = None
            direction, name, rest = head
            i = rest.find('{')
            parts = [rest[i:]] if i >= 0 else []
            pending = [direction, name, parts]
        elif pending is None:
            continue
        elif line.lstrip().startswith('[') or line.lstrip().startswith('<==') or line.lstrip().startswith('==>'):
            pending = None
            continue
        else:
            if line.strip() == '':
                continue
            if pending[2] == [] and not line.lstrip().startswith('{'):
                pending = None
                continue
            pending[2].append(line)
        if pending is not None and pending[2]:
            payload = _load(pending[2])
            if payload is not None:
                yield {'dir': pending[0], 'name': pending[1], 'payload': payload}
                pending = None
            elif len(pending[2]) > MAX_LINES:
                pending = None

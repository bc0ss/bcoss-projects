"""Append-only local event store for MTG Arena overlay logging.

The shapes handled here are what this code assumes about MTG Arena's
Player.log and must be checked against a real log.
"""

import json
import os
import time
from pathlib import Path

SCHEMA = 1
RESERVED_KEYS = ("seq", "schema", "ts")


class EventStore:
    """Append-only JSONL event store.

    Never truncates or rewrites an existing file; each append writes
    exactly one line and fsyncs it.
    """

    def __init__(self, path):
        self.path = Path(path)
        if self.path.is_dir():
            raise ValueError(f"path is a directory: {self.path}")
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _last_seq(self):
        if not self.path.exists():
            return 0
        last = 0
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(record, dict) and isinstance(record.get("seq"), int):
                    last = max(last, record["seq"])
        return last


    def _trailing_partial(self):
        """Return the trailing partial line (no terminating newline), if any."""
        if not self.path.exists():
            return b""
        with open(self.path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            if size == 0:
                return b""
            f.seek(-1, os.SEEK_END)
            if f.read(1) == b"\n":
                return b""
            start = 0
            f.seek(0)
            data = f.read()
            idx = data.rfind(b"\n")
            if idx != -1:
                start = idx + 1
            return data[start:]

    def append(self, event):
        if not isinstance(event, dict):
            raise TypeError("event must be a dict")
        for key in RESERVED_KEYS:
            if key in event:
                raise ValueError(f"reserved key: {key}")
        record = dict(event)
        record["schema"] = SCHEMA
        record["seq"] = self._last_seq() + 1
        record["ts"] = time.time()
        line = json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
        partial = self._trailing_partial()
        with open(self.path, "a+b") as f:
            f.seek(0, os.SEEK_END)
            if partial:
                f.seek(-len(partial), os.SEEK_END)
                f.truncate()
            f.write(line.encode("utf-8"))
            f.flush()
            os.fsync(f.fileno())
        return record

    def read_all(self):
        records = []
        if not self.path.exists():
            return records
        with open(self.path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(record, dict):
                    records.append(record)
        return records

    def last_seq(self):
        return self._last_seq()

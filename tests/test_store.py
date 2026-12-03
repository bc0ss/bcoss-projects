"""Tests for the append-only local event store (slice 2a)."""

import json

from arena_overlay.store import EventStore


def test_seq_continues_across_instances(tmp_path):
    p = tmp_path / "events.jsonl"
    s1 = EventStore(p)
    r1 = s1.append({"kind": "a"})
    r2 = s1.append({"kind": "b"})
    assert r1["seq"] == 1
    assert r2["seq"] == 2
    s2 = EventStore(p)
    r3 = s2.append({"kind": "c"})
    assert r3["seq"] == 3
    assert [r["seq"] for r in s2.read_all()] == [1, 2, 3]


def test_existing_bytes_never_changed(tmp_path):
    p = tmp_path / "events.jsonl"
    s = EventStore(p)
    s.append({"kind": "a"})
    before = p.read_bytes()
    s.append({"kind": "b"})
    after = p.read_bytes()
    assert after.startswith(before)
    assert after[len(before):].count(b"\n") == 1


def test_one_line_per_event(tmp_path):
    p = tmp_path / "events.jsonl"
    s = EventStore(p)
    for i in range(3):
        s.append({"kind": "k", "i": i})
    text = p.read_text()
    assert text.endswith("\n")
    lines = text.splitlines()
    assert len(lines) == 3
    for line, i in zip(lines, range(3)):
        rec = json.loads(line)
        assert rec == json.loads(json.dumps(rec, sort_keys=True, separators=(",", ":")))
        assert rec["i"] == i
        assert rec["schema"] == 1
        assert isinstance(rec["ts"], float)


def test_partial_last_line_skipped_and_next_append_fresh_line(tmp_path):
    p = tmp_path / "events.jsonl"
    s = EventStore(p)
    s.append({"kind": "a"})
    good = p.read_text()
    with open(p, "a") as f:
        f.write('{"kind": "trunc')  # partial line, no newline
    assert s.read_all() == [json.loads(good)]
    assert s.last_seq() == 1
    rec = s.append({"kind": "b"})
    assert rec["seq"] == 2
    text = p.read_text()
    assert text.startswith(good)
    assert text.endswith("\n")
    lines = text.splitlines()
    assert len(lines) == 2
    assert json.loads(lines[1])["kind"] == "b"


def test_reserved_key_raises_value_error(tmp_path):
    p = tmp_path / "events.jsonl"
    s = EventStore(p)
    for key in ("seq", "schema", "ts"):
        try:
            s.append({"kind": "a", key: 1})
        except ValueError:
            pass
        else:
            raise AssertionError(f"no ValueError for reserved key {key}")
    assert s.read_all() == []


def test_directory_path_raises_value_error(tmp_path):
    d = tmp_path / "adir"
    d.mkdir()
    try:
        EventStore(d)
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError for directory path")

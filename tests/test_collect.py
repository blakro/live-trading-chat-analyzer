import csv
import json

from ltca.collect import from_chat_downloader, load_messages, normalize_role, save_jsonl


def test_chat_downloader_format_and_badges():
    item = {"message": "salut", "time_in_seconds": 12.5,
            "author": {"name": "Awa", "id": "UC123", "badges": [{"title": "Moderator"}]}}
    m = from_chat_downloader(item)
    assert m == {"time": 12.5, "author_key": "UC123", "role": "moderateur", "text": "salut"}
    assert from_chat_downloader({"message": "", "author": {}}) is None
    owner = from_chat_downloader({"message": "x", "author": {"name": "H", "badges": [{"title": "Owner"}]}})
    assert owner["role"] == "hote"


def test_load_jsonl_csv_json(tmp_path):
    rows = [{"time": 5, "author": "b", "role": "viewer", "text": "deux"}, {"time": 1, "author": "a", "role": "owner", "text": "un"}]
    j = tmp_path / "c.jsonl"
    j.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    msgs = load_messages(j)
    assert [m["text"] for m in msgs] == ["un", "deux"]  # trié par temps
    assert msgs[0]["role"] == "hote"

    c = tmp_path / "c.csv"
    with c.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["time", "author", "role", "text"])
        w.writeheader()
        w.writerows(rows)
    assert len(load_messages(c)) == 2

    js = tmp_path / "c.json"
    js.write_text(json.dumps({"messages": rows}), encoding="utf-8")
    assert len(load_messages(js)) == 2


def test_roundtrip_internal_format(tmp_path):
    msgs = [{"time": 1.0, "author_key": "k1", "role": "spectateur", "text": "a"}]
    p = tmp_path / "x.jsonl"
    save_jsonl(msgs, p)
    assert load_messages(p) == msgs


def test_normalize_role():
    assert normalize_role("Streamer") == "hote"
    assert normalize_role(None) == "spectateur"

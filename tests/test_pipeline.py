import json

from ltca.analyze import Settings, analyze, write_outputs
from ltca.cli import main
from ltca.privacy import Pseudonymizer
from ltca.report import render_html
from ltca.synthetic import generate


def _result():
    return analyze(generate(), pseudonymizer=Pseudonymizer("test"))


def test_synthetic_is_reproducible():
    assert generate() == generate()


def test_haters_and_critics_are_found_and_hosts_excluded():
    res = _result()
    s = res["summary"]
    assert s["n_haters"] == 3
    assert s["n_critics"] >= 3
    flagged = [a for a in res["authors"] if a["flag"]]
    assert all(a["role"] == "spectateur" for a in flagged)


def test_indices_are_in_range():
    s = _result()["summary"]
    assert 0 <= s["commercial_index"] <= 100
    assert 0 <= s["audience_alert_index"] <= 100
    assert s["link_requests"] > 0


def test_no_raw_pseudo_in_any_output(tmp_path):
    res = _result()
    paths = write_outputs(res, tmp_path)
    html = render_html(res["summary"])
    blob = html + "".join(p.read_text(encoding="utf-8") for p in paths.values())
    assert "spectateur_fictif" not in blob
    assert "hote_fictif" not in blob


def test_timeline_adds_up():
    s = _result()["summary"]
    total = sum(sum(v) for v in s["timeline"]["series"].values())
    assert total == s["n_messages"]


def test_hater_threshold_setting():
    strict = analyze(generate(), pseudonymizer=Pseudonymizer("t"), settings=Settings(hater_min_hostile=50))
    assert strict["summary"]["n_haters"] == 0


def test_html_escapes_text():
    msgs = [{"time": 1, "author_key": "a", "role": "spectateur", "text": "<script>alert(1)</script> arnaque"}]
    html = render_html(analyze(msgs, pseudonymizer=Pseudonymizer("t"))["summary"])
    assert "<script>alert" not in html


def test_cli_analyze(tmp_path, capsys):
    chat = tmp_path / "chat.jsonl"
    chat.write_text("\n".join(json.dumps(m) for m in generate()[:80]), encoding="utf-8")
    assert main(["analyze", str(chat), "-o", str(tmp_path / "out"), "--salt", "x"]) == 0
    assert (tmp_path / "out" / "dashboard.html").exists()
    assert "messages" in capsys.readouterr().out

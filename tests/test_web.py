"""La page web refait l'analyse en JavaScript : on vérifie qu'elle donne le
même score que Python (test sauté si Node.js n'est pas installé)."""

import json
import re
import shutil
import subprocess

import pytest

from ltca.analyze import analyze
from ltca.collect import parse_pasted
from ltca.privacy import Pseudonymizer
from ltca.web import _example_text, render_web

HARNESS = """
const el = () => ({value: "", innerHTML: "", textContent: "", style: {}, classList: {toggle() {}}, firstElementChild: {style: {}}, setAttribute() {}, focus() {}, addEventListener() {}});
globalThis.document = {getElementById: el};
globalThis.window = globalThis;
%s
const msgs = window.ltca.parse(%s, "");
const r = window.ltca.analyze(msgs);
const L = ["https://www.tiktok.com/@compte_fictif/live?is_from_webapp=1", "@compte_fictif", "https://youtu.be/abc?si=zz", "https://vm.tiktok.com/ZM123/", "bonjour"].map(window.ltca.parseLink);
console.log(JSON.stringify({n: msgs.length, score: r.score, flags: r.flags.map(f => f.key), emit: r.emitCount, aud: r.audCount, rel: r.reliability.key, verdict: window.ltca.verdictOf(r).key, links: L, rel20: window.ltca.reliability(20).key}));
"""


def test_page_is_self_contained():
    html = render_web()
    assert html.startswith("<!DOCTYPE html>")
    assert "<title>Vérifier un live trading</title>" in html
    assert 'id="go">Vérifier</button>' in html  # le gros bouton
    assert "fetch(" not in html  # rien n'est envoyé


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js absent")
def test_javascript_matches_python(tmp_path):
    html = render_web()
    script = re.search(r"<script>\n(\{.*?\n\})\n</script>", html, re.S).group(1)
    text = _example_text()
    js = tmp_path / "t.js"
    js.write_text(HARNESS % (script, json.dumps(text)), encoding="utf-8")
    out = json.loads(subprocess.run(["node", str(js)], capture_output=True, text=True, check=True).stdout)

    py = analyze(parse_pasted(text), pseudonymizer=Pseudonymizer("t"))["summary"]
    assert out["n"] == py["n_messages"]
    assert out["score"] == py["risk"]["score"]
    assert out["flags"] == [f["key"] for f in py["risk"]["flags"]]
    assert {k: v for k, v in py["labels_emitter"].items() if v} == out["emit"]
    assert {k: v for k, v in py["labels_audience"].items() if v} == out["aud"]
    assert out["rel"] == py["risk"]["reliability"]["key"]
    assert out["verdict"] == py["risk"]["verdict"]["key"]


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js absent")
def test_link_parsing_and_reliability_in_page(tmp_path):
    html = render_web()
    script = re.search(r"<script>\n(\{.*?\n\})\n</script>", html, re.S).group(1)
    js = tmp_path / "t.js"
    js.write_text(HARNESS % (script, json.dumps("HOTE: salut")), encoding="utf-8")
    out = json.loads(subprocess.run(["node", str(js)], capture_output=True, text=True, check=True).stdout)
    tk, at, yt, short, bad = out["links"]
    assert tk["platform"] == "tiktok" and tk["host"] == "compte_fictif" and "ltca collect @compte_fictif" in tk["cmd"]
    assert at["host"] == "compte_fictif"
    assert yt["platform"] == "youtube" and "si=" not in yt["cmd"]
    assert short["platform"] == "tiktok" and short["host"] == ""
    assert bad is None
    assert out["rel20"] == "faible"


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js absent")
def test_page_buttons_work(tmp_path):
    """Simule les boutons : exemples, compteur, vérification, recommencer."""
    html = render_web()
    script = re.search(r"<script>\n(\{.*?\n\})\n</script>", html, re.S).group(1)
    harness = """
const E = {};
const el = id => E[id] = E[id] || {id, value: "", innerHTML: "", textContent: "", hidden: true, style: {}, h: {},
  classList: {toggle() {}}, firstElementChild: {style: {}}, setAttribute() {}, focus() {}, scrollIntoView() {},
  addEventListener(t, f) { this.h[t] = f; }};
globalThis.document = {getElementById: el, documentElement: {classList: {toggle: () => true}}};
globalThis.window = globalThis; globalThis.matchMedia = () => ({matches: false}); globalThis.scrollTo = () => {};
%s
E.ex.h.click(); const trap = {count: E.count.textContent, red: E.out.innerHTML.includes("v-rouge"), after: E.after.hidden};
E.ex2.h.click(); const ok = {green: E.out.innerHTML.includes("v-vert")};
E.again.h.click(); const reset = {empty: E.out.innerHTML === "" && E.chat.value === "", after: E.after.hidden};
E.bigger.h.click();
console.log(JSON.stringify({trap, ok, reset, bigger: E.bigger.textContent}));
""" % script
    js = tmp_path / "b.js"
    js.write_text(harness, encoding="utf-8")
    out = json.loads(subprocess.run(["node", str(js)], capture_output=True, text=True, check=True).stdout)
    assert out["trap"] == {"count": "160 messages", "red": True, "after": False}
    assert out["ok"]["green"] is True
    assert out["reset"] == {"empty": True, "after": True}
    assert out["bigger"] == "Texte normal"

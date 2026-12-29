from types import SimpleNamespace

from ltca.analyze import analyze
from ltca.cli import main
from ltca.collect import detect_platform, from_tiktok_comment, parse_pasted
from ltca.privacy import Pseudonymizer
from ltca.risk import FLAGS, compute_risk
from ltca.synthetic import generate, generate_healthy


def _summary(msgs):
    return analyze(msgs, pseudonymizer=Pseudonymizer("t"))["summary"]


def test_trap_live_scores_high_and_healthy_live_scores_low():
    trap, healthy = _summary(generate())["risk"], _summary(generate_healthy())["risk"]
    assert trap["level"] == "eleve" and trap["score"] >= 55
    assert healthy["level"] == "faible" and healthy["score"] < 25
    assert healthy["flags"] == []


def test_every_flag_has_an_explanation():
    assert all(f["title"] and len(f["why"]) > 40 and 0 < f["weight"] <= 25 for f in FLAGS)


def test_score_is_capped_and_flags_explained():
    s = {"labels_emitter": {f["label"]: 99 for f in FLAGS if "label" in f}, "n_emitter_messages": 10,
         "commercial_index": 100, "audience_alert_index": 50}
    r = compute_risk(s)
    assert r["score"] == 100 and len(r["flags"]) == len(FLAGS)


def test_unknown_roles_count_all_messages():
    # Un spectateur (ou un bot) qui spamme un lien Telegram compte aussi.
    msgs = parse_pasted("rejoignez le groupe Telegram\nlien en bio, groupe VIP Telegram\nbonus de dépôt 100% avec mon lien")
    r = _summary(msgs)["risk"]
    assert not r["roles_known"]
    assert {"groupe_prive", "affiliation"} <= {f["key"] for f in r["flags"]}


def test_paste_formats_roles_and_hosts():
    msgs = parse_pasted("00:05 HOTE: rejoignez le Telegram\n00:10 awa: c'est quoi le lien ?\n"
                        "00:20 @compte_fictif: dernières places\nMODO: lien en bio\nTP1: 2934\nsalut", hosts=["compte_fictif"])
    roles = {m["text"]: m["role"] for m in msgs}
    assert roles["rejoignez le Telegram"] == "hote"
    assert roles["dernières places"] == "hote"
    assert roles["lien en bio"] == "moderateur"
    assert roles["TP1: 2934"] == "spectateur"  # « TP1 » n'est pas un pseudo
    assert [m["time"] for m in msgs][:3] == [0.0, 5.0, 15.0]


def test_paste_without_times_uses_line_order():
    msgs = parse_pasted("un\ndeux\n\ntrois")
    assert [m["time"] for m in msgs] == [0.0, 10.0, 20.0]
    assert len({m["author_key"] for m in msgs}) == 3


def test_tiktok_comment_conversion():
    host = SimpleNamespace(comment="rejoignez le Telegram", user=SimpleNamespace(unique_id="compte_fictif"))
    mod = SimpleNamespace(comment="lien en bio", user=SimpleNamespace(unique_id="m1", is_moderator=True))
    viewer = SimpleNamespace(comment="arnaque", user=SimpleNamespace(unique_id="v1"))
    assert from_tiktok_comment(host, "@compte_fictif")["role"] == "hote"
    assert from_tiktok_comment(mod, "compte_fictif")["role"] == "moderateur"
    assert from_tiktok_comment(viewer, "compte_fictif") == {"time": 0.0, "author_key": "v1", "role": "spectateur", "text": "arnaque"}
    assert from_tiktok_comment(SimpleNamespace(comment="", user=None)) is None


def test_detect_platform():
    assert detect_platform("https://www.tiktok.com/@compte_fictif/live") == "tiktok"
    assert detect_platform("@compte_fictif") == "tiktok"
    assert detect_platform("https://youtu.be/abc") == "youtube"


def test_cli_paste_and_web(tmp_path, capsys):
    chat = tmp_path / "chat.txt"
    chat.write_text("compte_fictif: +300% ce mois, rejoignez le Telegram\nawa: arnaque\n", encoding="utf-8")
    assert main(["paste", str(chat), "--host", "compte_fictif", "-o", str(tmp_path / "o"), "--salt", "s"]) == 0
    assert "Score de risque" in capsys.readouterr().out
    assert main(["web", "-o", str(tmp_path / "w" / "index.html")]) == 0
    assert (tmp_path / "w" / "index.html").stat().st_size > 5000


def test_reliability_thresholds():
    from ltca.risk import reliability
    assert reliability(20)["key"] == "faible"
    assert reliability(80)["key"] == "moyenne"
    assert reliability(150)["key"] == "bonne"


def test_short_extract_of_trap_live_is_flagged_unreliable():
    # Les 20 premières minutes du live piège n'ont pas encore de promotion :
    # le score est bas, mais l'outil prévient que l'extrait est trop court.
    early = [m for m in generate() if m["time"] < 5 * 60]
    r = _summary(early)["risk"]
    assert r["reliability"]["key"] in ("faible", "moyenne")


def test_score_is_stable_from_150_messages():
    # Fenêtre glissante sur le live piège : à 150 messages, presque toutes les
    # fenêtres voient au moins « Prudence » ; à 200, toutes voient « Risque élevé ».
    msgs = generate()
    s150 = [_summary(msgs[i:i + 150])["risk"]["score"] for i in range(0, len(msgs) - 150, 10)]
    s200 = [_summary(msgs[i:i + 200])["risk"]["score"] for i in range(0, len(msgs) - 200, 10)]
    assert sum(x >= 25 for x in s150) / len(s150) >= 0.95
    assert min(s200) >= 55


def test_verdict_never_reassures_on_a_tiny_extract():
    r = _summary(parse_pasted("salut\nbonne analyse"))["risk"]
    assert r["verdict"]["key"] == "incertain"
    assert _summary(generate())["risk"]["verdict"]["color"] == "rouge"
    assert _summary(generate_healthy())["risk"]["verdict"]["color"] == "vert"

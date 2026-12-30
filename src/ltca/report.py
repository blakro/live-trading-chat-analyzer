"""Tableau de bord HTML autonome (un seul fichier, sans serveur).

Le rapport est construit à partir de `summary.json` uniquement : il ne contient
que des identifiants hachés et des textes expurgés. Les graphiques sont en
HTML/CSS pur (barres en %, colonnes empilées) : ils s'affichent hors ligne,
sur téléphone, et survoler une barre affiche sa valeur.
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

GROUP_COLORS = {  # palette catégorielle validée (daltonisme) sur le fond #1a0f1f
    "trading": "#338ced",
    "commercial": "#e76624",
    "positif": "#00a888",
    "critique": "#d28e05",
    "autre": "#5c4d63",
}
GROUP_ORDER = ["trading", "commercial", "positif", "critique", "autre"]

CSS = """
:root{color-scheme:dark;--bg:#1a0f1f;--panel:#241829;--line:#3a2b40;--ink:#f6f1f7;--soft:#b9aabf;--rose:#ff8fa3;--dusk:#8f7aa8}
*{box-sizing:border-box;min-width:0}
html{scroll-padding-top:24px}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-x:clip}
.band{padding-block:clamp(28px,4vw,56px);padding-inline:max(5vw,16px)}
.wrap{max-width:1240px;margin:0 auto}
h1,h2,h3{font-family:"Inter Tight",Inter,system-ui,sans-serif;line-height:1.05;margin:0}
h1{font-weight:300;font-size:clamp(32px,5vw,52px);max-width:22ch}
h2{font-weight:400;font-size:clamp(24px,3vw,34px);margin-bottom:6px}
h3{font-weight:600;font-size:17px;margin-bottom:8px}
p{margin:.4em 0;max-width:70ch}.soft{color:var(--soft)}.note{font-size:13px;color:var(--soft)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:18px 28px;margin:28px 0 8px}
.kpi b{display:block;font-family:"Inter Tight",Inter,sans-serif;font-weight:300;font-size:clamp(34px,4.4vw,48px);line-height:1}
.kpi.hot b{color:var(--rose)}.kpi span{font-size:14px;color:var(--soft)}
.legend{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:14px;color:var(--soft);margin:14px 0}
.legend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.tl{display:flex;align-items:flex-end;gap:2px;height:clamp(220px,38vh,380px);border-bottom:1px solid var(--line);padding-top:8px}
.col{flex:1;display:flex;flex-direction:column-reverse;height:100%;gap:2px}
.col div{border-radius:0}.col div:last-child{border-radius:4px 4px 0 0}
.axis{display:flex;gap:2px;font-size:13px;color:var(--soft);margin-top:6px}.axis span{flex:1;text-align:center;white-space:nowrap;overflow:hidden}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,420px),1fr));gap:32px}
.bars{display:grid;gap:8px}
.bar{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr) 3em;gap:10px;align-items:center;font-size:14px}
.bar .t{height:14px;background:var(--line);border-radius:0 4px 4px 0;overflow:hidden}
.bar .t div{height:100%;border-radius:0 4px 4px 0}
.bar .n{text-align:right;font-variant-numeric:tabular-nums}
.clouds{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:18px}
.cloud{background:var(--panel);border-radius:10px;padding:16px 18px}
.cloud p{line-height:1.9;margin:0}.cloud span{margin-right:10px;white-space:nowrap}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{font-weight:500;color:var(--soft)}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.meter{height:10px;background:var(--line);border-radius:0 4px 4px 0;min-width:80px}.meter div{height:100%;background:var(--rose);border-radius:0 4px 4px 0}
.flag{font-size:13px;padding:2px 8px;border-radius:99px;border:1px solid var(--rose);color:var(--rose);white-space:nowrap}
.flag.c{border-color:var(--dusk);color:#cbbbe0}
.ex{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:18px}
.ex ul{margin:0;padding-left:18px;font-size:14px}.ex li{margin:4px 0}.ex em{color:var(--soft);font-style:normal}
details{margin-top:18px}summary{cursor:pointer;color:var(--soft);min-height:44px;display:flex;align-items:center}
.warn{border-left:3px solid var(--rose);padding:10px 16px;background:var(--panel);border-radius:0 8px 8px 0;margin-top:18px}
footer{font-size:13px;color:var(--soft)}
.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:clamp(24px,4vw,56px);align-items:start}
@media(max-width:820px){.hero{grid-template-columns:minmax(0,1fr)}}
.score{font-family:"Inter Tight",Inter,sans-serif;font-weight:300;font-size:clamp(84px,14vw,168px);line-height:.9;color:var(--rose)}
.score small{font-size:.28em;color:var(--soft)}
.gauge{position:relative;height:14px;border-radius:7px;background:linear-gradient(90deg,#0aac23 0 25%,#fbb315 25% 55%,#dc3c3d 55% 100%);margin:18px 0 6px}
.gauge i{position:absolute;top:-6px;width:4px;height:26px;background:var(--ink);border-radius:2px;transform:translateX(-2px)}
.gl{display:flex;justify-content:space-between;font-size:13px;color:var(--soft)}
.level{display:inline-block;margin-top:14px;font-weight:600;font-size:18px}
.flags{display:grid;gap:12px}
.fl{background:var(--panel);border-radius:10px;padding:14px 16px}
.fl h3{display:flex;justify-content:space-between;gap:12px;color:var(--ink)}.fl h3 span{color:var(--rose);font-weight:400;white-space:nowrap}
.fl p{font-size:15px;color:var(--soft);margin:0}.fl q{display:block;margin-top:8px;font-size:14px;color:var(--ink)}
.advice{columns:2 300px;column-gap:32px;padding-left:18px}.advice li{margin:0 0 8px;break-inside:avoid}
a{color:var(--rose)}
@media(max-width:600px){.bar{grid-template-columns:minmax(0,9em) minmax(0,1fr) 2.6em}}
"""


def _pct(n: float, d: float) -> float:
    return 0.0 if not d else 100.0 * n / d


def _finding(s: dict) -> str:
    ci, ai = s.get("commercial_index"), s.get("audience_alert_index")
    if ci is None:
        return "Analyse du chat du live"
    if ci >= 50:
        return f"Ici, {ci:.0f} % des messages de l'hôte poussent une offre plutôt qu'une analyse"
    return f"Ici, l'hôte parle surtout de trading : {ci:.0f} % seulement de ses messages poussent une offre"


def _timeline(s: dict) -> str:
    tl = s["timeline"]
    series, starts, b = tl["series"], tl["starts"], tl["bucket_minutes"]
    totals = [sum(series[g][i] for g in GROUP_ORDER) for i in range(len(starts))]
    peak = max(totals or [1]) or 1
    cols = []
    for i, start in enumerate(starts):
        segs = []
        for g in GROUP_ORDER:
            v = series[g][i]
            if v:
                tip = f"{start}-{start + b} min · {s['group_names'][g]} : {v} messages"
                segs.append(f'<div style="height:{_pct(v, peak):.2f}%;background:{GROUP_COLORS[g]}" title="{escape(tip)}"></div>')
        cols.append(f'<div class="col">{"".join(segs)}</div>')
    step = max(1, len(starts) // 9)
    axis = "".join(f"<span>{st if i % step == 0 else ''}</span>" for i, st in enumerate(starts))
    legend = "".join(f'<span><i style="background:{GROUP_COLORS[g]}"></i>{escape(s["group_names"][g])}</span>'
                     for g in GROUP_ORDER)
    rows = "".join(f"<tr><td>{st}-{st + b} min</td>" + "".join(f'<td class="num">{series[g][i]}</td>' for g in GROUP_ORDER)
                   + "</tr>" for i, st in enumerate(starts))
    head = "".join(f'<th class="num">{escape(s["group_names"][g])}</th>' for g in GROUP_ORDER)
    return (f'<div class="legend">{legend}</div><div class="tl" role="img" aria-label="Messages par tranche de {b} minutes, par famille">'
            f'{"".join(cols)}</div><div class="axis">{axis}</div><p class="note">Minutes depuis le début du live, tranches de {b} min. Survolez une barre pour sa valeur.</p>'
            f'<details><summary>Voir les chiffres de la chronologie</summary><div class="scroll"><table><tr><th>Tranche</th>{head}</tr>{rows}</table></div></details>')


def _bars(counts: dict, s: dict) -> str:
    items = [(k, v) for k, v in counts.items() if v]
    items.sort(key=lambda kv: -kv[1])
    top = max([v for _, v in items] or [1])
    out = []
    for k, v in items:
        g = s["label_groups"][k]
        name = s["label_names"][k]
        out.append(f'<div class="bar" title="{escape(name)} : {v}"><span>{escape(name)}</span>'
                   f'<div class="t"><div style="width:{_pct(v, top):.1f}%;background:{GROUP_COLORS[g]}"></div></div>'
                   f'<span class="n">{v}</span></div>')
    return f'<div class="bars">{"".join(out) or "<p class=soft>Aucun message étiqueté.</p>"}</div>'


def _clouds(s: dict) -> str:
    blocks = []
    order = sorted(s["words_by_label"], key=lambda k: GROUP_ORDER.index(s["label_groups"][k]))
    for k in order:
        words = s["words_by_label"][k][:18]
        if not words:
            continue
        top = words[0][1]
        color = GROUP_COLORS[s["label_groups"][k]]
        spans = "".join(
            f'<span style="font-size:{13 + 15 * (c / top) ** .7:.0f}px;color:{color if c == top else "var(--ink)"}" '
            f'title="{escape(w)} : {c} messages">{escape(w)}</span>' for w, c in words)
        blocks.append(f'<div class="cloud"><h3>{escape(s["label_names"][k])}</h3><p>{spans}</p></div>')
    return f'<div class="clouds">{"".join(blocks)}</div>'


def _authors(s: dict) -> str:
    rows = s["top_authors"][:12]
    if not rows:
        return "<p class=soft>Aucun auteur.</p>"
    top = max(a["hostility_score"] for a in rows) or 1
    body = []
    for a in rows:
        flag = ""
        if a["flag"] == "hater_potentiel":
            flag = '<span class="flag">hater potentiel</span>'
        elif a["flag"] == "critique_recurrent":
            flag = '<span class="flag c">critique récurrent</span>'
        body.append(
            f'<tr><td><code>{escape(a["author"])}</code></td><td class="num">{a["messages"]}</td>'
            f'<td class="num">{a["hostile"]}</td><td class="num">{a["scam_accusations"]}</td>'
            f'<td><div class="meter" title="score {a["hostility_score"]}"><div style="width:{_pct(a["hostility_score"], top):.0f}%"></div></div></td>'
            f'<td>{flag}</td></tr>')
    return ('<div class="scroll"><table><tr><th>Auteur (haché)</th><th class="num">Messages</th><th class="num">Hostiles</th>'
            '<th class="num">Accusations</th><th>Score d\'hostilité</th><th>Signal</th></tr>' + "".join(body) + "</table></div>")


def _examples(s: dict) -> str:
    blocks = []
    for k, ex in s["examples"].items():
        items = "".join(f'<li><em>{int(e["time"] // 60)} min · {escape(e["role"])}</em> {escape(e["text"])}</li>' for e in ex[:3])
        blocks.append(f'<div><h3 style="color:{GROUP_COLORS[s["label_groups"][k]]}">{escape(s["label_names"][k])}</h3><ul>{items}</ul></div>')
    return f'<div class="ex">{"".join(blocks)}</div>'


def _md_bold(text: str) -> str:
    parts = escape(text).split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))


def _reliability(risk: dict) -> str:
    rel = risk.get("reliability")
    if not rel:
        return ""
    cls = "note" if rel["key"] == "bonne" else "warn"
    return f'<p class="{cls}"><b>{escape(rel["name"])}</b> ({rel["n_messages"]} messages). {escape(rel["text"])}</p>'


def _risk_block(risk: dict, s: dict) -> str:
    if not risk:
        return f"<h1>{escape(_finding(s))}</h1>"
    score = risk["score"]
    flags = risk["flags"]
    n = len(flags)
    title = (f"{risk['level_name']} : {n} drapeau{'x' if n > 1 else ''} rouge{'s' if n > 1 else ''} sur ce live"
             if n else "Aucun drapeau rouge dans ce chat")
    cards = []
    for f in flags:
        ex = (s.get("examples", {}).get(f["label"]) or [None])[0] if f.get("label") else None
        quote = f'<q>{escape(ex["text"])}</q>' if ex else ""
        val = f'{f["value"]:.0f} %' if f.get("label") is None and f["key"] == "alerte_audience" else (
            f'{f["value"]:.0f}/100' if f.get("label") is None else f'{f["value"]} fois')
        cards.append(f'<div class="fl"><h3>{escape(f["title"])}<span>{val}</span></h3><p>{escape(f["why"])}</p>{quote}</div>')
    roles = "" if risk.get("roles_known") else '<p class="note">Rôles inconnus : les signaux de tous les messages sont comptés.</p>'
    advice = "".join(f"<li>{_md_bold(a)}</li>" for a in risk.get("advice", []))
    # Python 3.11 refuse les barres obliques inverses dans une f-string : on prépare le texte avant.
    cards_html = "".join(cards) or "<p class=\"soft\">Rien de ce que la grille cherche n'a été trouvé.</p>"
    return f"""<div class="hero"><div>
<h1>{escape(title)}</h1>
<div class="score" aria-label="Score de risque {score} sur 100">{score}<small> / 100</small></div>
<div class="gauge"><i style="left:{score}%"></i></div><div class="gl"><span>Peu de signaux</span><span>Prudence</span><span>Risque élevé</span></div>
<p class="level">{escape(risk["level_name"])}</p><p class="soft">{escape(risk["level_text"])}</p>{roles}{_reliability(risk)}
</div><div class="flags">{cards_html}</div></div>
<h2 style="margin-top:36px">Avant de suivre un live de trading</h2><ul class="advice">{advice}</ul>"""


def render_html(s: dict, demo: bool = False) -> str:
    n = s["n_messages"]
    sent = s["sentiment_audience"]
    neg = _pct(sent["negatif"], sum(sent.values()))
    kpis = [
        (n, "messages analysés", False),
        (s["n_authors"], "auteurs, tous hachés", False),
        (f'{s["commercial_index"]:.0f}' if s["commercial_index"] is not None else "–", "indice de signaux commerciaux, sur 100", True),
        (f'{s["audience_alert_index"]:.0f} %' if s["audience_alert_index"] is not None else "–", "des spectateurs accusent ou disent avoir perdu", False),
        (s["link_requests"], "demandes du lien ou du groupe", False),
        (s["n_haters"], "haters potentiels", True),
    ]
    kpi_html = "".join(f'<div class="kpi{" hot" if hot else ""}"><b>{escape(str(v))}</b><span>{escape(t)}</span></div>' for v, t, hot in kpis)
    demo_line = ('<p class="note">Données fictives générées par <code>ltca demo</code> : aucun live, aucune chaîne et aucun pseudo réels.</p>'
                 if demo else "")
    langs = ", ".join(f"{escape(k)} {v}" for k, v in s["languages"].items())
    st = s["settings"]
    risk = s.get("risk") or {}
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Rapport de live trading</title>
<meta name="claude:search" content="Rapport de protection du spectateur pour le chat d'un live de trading fictif. Il donne un score de risque sur 100, les drapeaux rouges trouvés avec leur explication, des conseils, puis la chronologie des messages, les catégories, les mots fréquents et les auteurs les plus hostiles sous forme d'identifiants hachés. Fond prune sombre, grand chiffre rose, jauge verte, jaune et rouge.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;400;600&family=Inter:wght@400;500&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<section class="band"><div class="wrap">
<p class="soft">{escape(s.get("title", "Live analysé"))} · {s["duration_minutes"]} min · {n} messages · langues : {langs}</p>
{_risk_block(risk, s)}
{demo_line}
</div></section>
<section class="band"><div class="wrap">
<h2>Comment le chat a évolué</h2>
<div class="kpis">{kpi_html}</div>
{_timeline(s)}
<p class="warn">Ces chiffres sont des <b>signaux à vérifier</b>, pas des verdicts. Un message commercial n'est pas une arnaque, et une critique n'est pas de la haine.</p>
</div></section>
<section class="band"><div class="wrap grid2">
<div><h2>Ce que dit l'hôte</h2><p class="soft">{s["n_emitter_messages"]} messages de l'hôte et des modérateurs.</p>{_bars(s["labels_emitter"], s)}</div>
<div><h2>Ce que répond l'audience</h2><p class="soft">{s["n_audience_messages"]} messages de spectateurs. {neg:.0f} % sont négatifs.</p>{_bars(s["labels_audience"], s)}</div>
</div></section>
<section class="band"><div class="wrap"><h2>Les mots qui reviennent</h2><p class="soft">Par catégorie, sans mots vides. Un mot compte une fois par message.</p>{_clouds(s)}</div></section>
<section class="band"><div class="wrap"><h2>Les comptes les plus hostiles</h2>
<p class="soft"><b>Hater potentiel</b> : au moins {st["hater_min_hostile"]} messages hostiles, soit {st["hater_min_ratio"]:.0%} de ses messages ou plus. <b>Critique récurrent</b> : au moins {st["critic_min_accusations"]} accusations d'arnaque, sans insultes. Une critique peut être une alerte légitime.</p>
{_authors(s)}</div></section>
<section class="band"><div class="wrap"><h2>Exemples par catégorie</h2><p class="soft">Textes expurgés : mentions, liens, e-mails et numéros masqués.</p>{_examples(s)}</div></section>
<section class="band"><div class="wrap"><footer>
<p>Généré par <b>ltca</b> (Live Trading Chat Analyzer), licence MIT. Classification : {escape(s.get("engines", {}).get("classifier", "?"))}, toxicité : {escape(s.get("engines", {}).get("toxicity", "?"))}.</p>
<p>Grille de lecture inspirée de l'enquête vidéo de Benjamin Deleuze sur les lives de trading (décembre 2026) : promesses d'argent facile, groupes privés, affiliation et bonus, copie de positions, pression.</p>
</footer></div></section>
</body></html>"""


def write_report(summary: dict | str | Path, out_path: str | Path, demo: bool = False) -> Path:
    if not isinstance(summary, dict):
        summary = json.loads(Path(summary).read_text(encoding="utf-8"))
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_html(summary, demo=demo), encoding="utf-8")
    return out

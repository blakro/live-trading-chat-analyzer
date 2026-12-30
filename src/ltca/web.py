"""Page web de vérification, pour tout public : collez un chat, voyez un feu
vert, orange ou rouge.

Pensée pour un téléphone et pour quelqu'un qui n'est pas technicien : trois
étapes, gros boutons, mots simples. Les détails techniques sont repliés.

`ltca web` écrit UN fichier HTML autonome. Le moteur de règles y est traduit
en JavaScript et les motifs viennent du même `labels.toml` que la version
Python. Tout se passe dans le navigateur : aucun message n'est envoyé.
Le fichier peut être servi par GitHub Pages (dossier `docs/`).
"""

from __future__ import annotations

import json
from pathlib import Path

from .config import load_taxonomy
from .report import GROUP_COLORS
from .risk import ADVICE, FLAGS, LEVELS, MIN_MESSAGES_PARTIAL, MIN_MESSAGES_RELIABLE, RELIABILITY, VERDICTS
from .synthetic import generate, generate_healthy


def _example_text(n: int = 160, healthy: bool = False) -> str:
    """Extrait d'un live fictif, au format copier-coller « pseudo: message »."""
    msgs = generate_healthy() if healthy else generate()
    # On garde un échantillon régulier pour couvrir toutes les phases du live.
    step = max(1, len(msgs) // n)
    lines = []
    for m in msgs[::step][:n]:
        mm, ss = divmod(int(m["time"]), 60)
        who = "HOTE" if m["role"] == "hote" else "MODO" if m["role"] == "moderateur" else m["author_key"].replace("spectateur_fictif_", "fictif")
        lines.append(f"{mm:02d}:{ss:02d} {who}: {m['text']}")
    return "\n".join(lines)


def build_data(labels_path: str | None = None) -> dict:
    tax = load_taxonomy(labels_path)
    return {
        "labels": {k: {"name": l.name_fr, "group": l.group, "side": l.side, "patterns": l.patterns}
                   for k, l in tax.labels.items()},
        "groups": {g: tax.group_name(g) for g in GROUP_COLORS},
        "colors": GROUP_COLORS,
        "flags": FLAGS,
        "levels": [{"min": t, "key": k, "name": n, "text": x} for t, k, n, x in LEVELS],
        "advice": ADVICE,
        "verdicts": {k: {"color": c, "title": t, "text": x} for k, (c, t, x) in VERDICTS.items()},
        "reliability": {"partial": MIN_MESSAGES_PARTIAL, "reliable": MIN_MESSAGES_RELIABLE,
                        "levels": {k: {"name": n, "text": t} for k, (n, t) in RELIABILITY.items()}},
        "example": _example_text(),
        "example_ok": _example_text(healthy=True),
    }


PAGE = r"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Vérifier un live trading</title>
<meta name="claude:search" content="Outil gratuit et très simple pour savoir si un live de trading sur TikTok, YouTube ou ailleurs ressemble à un piège. On colle les messages du live, on appuie sur Vérifier, et un feu vert, orange ou rouge s'affiche avec ce qui a été vu et des conseils en mots simples. Gros boutons, grands caractères, pensé pour le téléphone. Rien n'est envoyé.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:wght@400;700&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#131313);--ink:light-dark(#151515,#f3f3f3);--soft:light-dark(#4b4b4b,#c6c6c6);--line:light-dark(#c9c9c9,#444);--panel:light-dark(#f3f3f0,#1f1f1f);--btn:light-dark(#0b4fd1,#7aa7ff);--btnink:light-dark(#ffffff,#0c0c0c);
--vert:light-dark(#dff3e3,#12321a);--vertink:light-dark(#0a5a1c,#93e3a6);--vertlamp:#16a34a;
--orange:light-dark(#fff0d9,#3a2706);--orangeink:light-dark(#8a4300,#ffc36b);--orangelamp:#f59e0b;
--rouge:light-dark(#fde4e2,#3d1210);--rougeink:light-dark(#a1170f,#ff9a92);--rougelamp:#dc2626;
--gris:light-dark(#ececec,#262626);--grisink:light-dark(#333,#ddd);--off:light-dark(#d6d6d6,#3a3a3a)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:19px/1.55 "Atkinson Hyperlegible",Verdana,system-ui,sans-serif;overflow-x:clip}
main{max-width:640px;margin:0 auto;padding:20px max(16px,4vw) 48px}
h1{font-size:clamp(32px,8vw,44px);line-height:1.08;margin:8px 0 10px}
h2{font-size:24px;margin:0 0 6px}
p{margin:.4em 0}.soft{color:var(--soft)}
.step{display:grid;grid-template-columns:52px minmax(0,1fr);gap:14px;margin-top:26px}
.num{width:52px;height:52px;border-radius:50%;background:var(--btn);color:var(--btnink);display:grid;place-items:center;font-size:26px;font-weight:700}
textarea,input[type=text]{width:100%;font:inherit;color:var(--ink);background:var(--bg);border:2px solid var(--line);border-radius:14px;padding:14px 16px}
textarea{min-height:190px;resize:vertical}
:focus-visible{outline:3px solid var(--btn);outline-offset:3px}
button{font:inherit;font-weight:700;border-radius:16px;cursor:pointer;min-height:52px;padding:0 20px}
#go{width:100%;min-height:68px;font-size:24px;background:var(--btn);color:var(--btnink);border:0}
.small{display:flex;flex-wrap:wrap;gap:12px;margin-top:14px}
.small button{flex:1 1 140px;background:transparent;color:var(--btn);border:2px solid var(--btn)}
details{margin-top:12px;border-radius:14px;background:var(--panel);padding:2px 16px}
summary{cursor:pointer;min-height:52px;display:flex;align-items:center;font-weight:700;color:var(--btn)}
details[open]{padding-bottom:14px}
details ul,details ol{padding-left:22px;margin:6px 0}details li{margin:6px 0}
#out{margin-top:30px}
.verdict{border-radius:22px;padding:22px 20px;display:grid;grid-template-columns:auto minmax(0,1fr);gap:18px;align-items:center}
.lights{display:grid;gap:8px;background:#222;padding:10px;border-radius:30px}
.lights i{width:30px;height:30px;border-radius:50%;background:#444;display:block}
.v-rouge{background:var(--rouge);color:var(--rougeink)}.v-rouge .l-rouge{background:var(--rougelamp);box-shadow:0 0 14px var(--rougelamp)}
.v-orange{background:var(--orange);color:var(--orangeink)}.v-orange .l-orange{background:var(--orangelamp);box-shadow:0 0 14px var(--orangelamp)}
.v-vert{background:var(--vert);color:var(--vertink)}.v-vert .l-vert{background:var(--vertlamp);box-shadow:0 0 14px var(--vertlamp)}
.v-gris{background:var(--gris);color:var(--grisink)}
.verdict b{display:block;font-size:clamp(34px,9vw,46px);line-height:1}
.verdict p{color:var(--ink);font-size:20px;margin-top:8px}
.box{margin-top:20px}.box h2{font-size:22px}
.box ul{padding-left:24px;margin:8px 0}.box li{margin:8px 0}
.note{background:var(--panel);border-radius:14px;padding:12px 16px;margin-top:16px}
.bar{display:grid;grid-template-columns:minmax(0,11em) minmax(0,1fr) 2.5em;gap:8px;align-items:center;font-size:16px;margin:6px 0}
.bar .t{height:12px;background:var(--off);border-radius:0 4px 4px 0;overflow:hidden}.bar .t div{height:100%}
.bar .n{text-align:right}
code{font-size:16px;overflow-wrap:anywhere;background:var(--bg);padding:1px 4px;border-radius:4px}
label{display:block;font-weight:700;margin:12px 0 6px}
footer{margin-top:36px;font-size:16px;color:var(--soft)}
.top{display:flex;justify-content:flex-end;gap:8px}
.top button{min-height:48px;background:transparent;color:var(--btn);border:2px solid var(--btn);font-size:17px}
html.big body{font-size:23px}html.big h1{font-size:clamp(38px,9vw,52px)}html.big #go{font-size:28px}
.paste{width:100%;margin-top:10px;background:var(--panel);color:var(--btn);border:2px dashed var(--btn)}
.count{display:flex;justify-content:space-between;gap:12px;font-size:17px;margin-top:10px}
.meter{height:12px;border-radius:6px;background:var(--off);overflow:hidden;margin-top:6px}
.meter div{height:100%;width:0;background:var(--btn);transition:width .3s}
.meter.ok div{background:var(--vertlamp)}
.after{display:flex;flex-wrap:wrap;gap:12px;margin-top:20px}
.after button{flex:1 1 160px;background:transparent;color:var(--btn);border:2px solid var(--btn)}
#toast{min-height:1.5em;color:var(--vertink);font-weight:700}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
</style></head><body><main>
<div class="top"><button id="bigger" aria-pressed="false">Texte plus grand</button></div>
<h1>Ce live de trading est-il un piège&nbsp;?</h1>
<p class="soft">Vérifiez en 3 étapes. C'est gratuit, et rien n'est envoyé : tout reste sur votre téléphone.</p>

<div class="step"><div class="num">1</div><div>
<h2>Copiez les messages du live</h2>
<p>Ce sont les commentaires qui défilent pendant le live.</p>
<details><summary>Comment faire ?</summary>
<ol>
<li><b>Sur ordinateur</b> : ouvrez le live, sélectionnez les commentaires avec la souris, puis copiez.</li>
<li><b>Sur téléphone</b> : recopiez les phrases du vendeur qui vous font douter, une par ligne. Écrivez <b>HOTE:</b> devant chacune.</li>
<li><b>Regardez assez longtemps</b> : au moins <b>20 à 30 minutes</b>. Les promesses arrivent souvent à la fin.</li>
</ol>
</details>
</div></div>

<div class="step"><div class="num">2</div><div>
<h2><label for="chat" style="margin:0">Collez-les ici</label></h2>
<p class="soft">Appuyez longuement dans la case, puis sur « Coller ».</p>
<textarea id="chat" placeholder="Exemple :&#10;HOTE: rejoignez mon groupe Telegram&#10;Awa: c'est quoi le lien ?"></textarea>
<button class="paste" id="paste">Coller ce que j'ai copié</button>
<div class="count"><span id="count">0 message</span><span id="need" class="soft">Il en faut au moins 150</span></div>
<div class="meter" id="meter" aria-hidden="true"><div></div></div>
</div></div>

<div class="step"><div class="num">3</div><div>
<h2>Appuyez sur Vérifier</h2>
<button id="go">Vérifier</button>
<div class="small"><button id="ex">Exemple de piège</button><button id="ex2">Exemple de live honnête</button><button id="clear">Effacer</button></div>
</div></div>

<div id="out" aria-live="polite"></div>
<div class="after" id="after" hidden><button id="share">Prévenir un proche</button><button id="again">Vérifier un autre live</button></div>
<p id="toast" aria-live="polite"></p>

<details><summary>Les règles d'or avant de mettre de l'argent</summary><ul id="advice"></ul></details>

<details><summary>Détails pour les curieux</summary>
<label for="link">Lien du live (facultatif)</label>
<input type="text" id="link" placeholder="https://www.tiktok.com/@compte/live" autocomplete="off" inputmode="url">
<p class="soft" id="linkinfo">Pour copier le lien : dans le live, touchez Partager, puis Copier le lien.</p>
<label for="host">Nom du compte qui fait le live (facultatif)</label>
<input type="text" id="host" placeholder="@compte_du_live" autocomplete="off">
<div id="tech"></div>
<p class="soft">Le score est calculé avec les règles de l'outil libre <b>ltca</b>. Sans nom de compte, tous les messages comptent. Pour un résultat solide, collez au moins 150 messages couvrant 20 à 30 minutes de live.</p>
</details>

<footer>
<p><b>Ce résultat est un signal, pas une preuve.</b> En cas de doute, parlez-en à un proche ou à votre banque avant de payer.</p>
<p>Outil libre ltca, licence MIT. Grille inspirée de l'enquête vidéo de Benjamin Deleuze sur les lives de trading (décembre 2026).</p>
</footer>
</main>
<script>
{
const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = t => String(t).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const bold = t => esc(t).split("**").map((p, i) => i % 2 ? "<b>" + p + "</b>" : p).join("");
__ENGINE__
function bars(counts) {
  const items = Object.entries(counts).filter(([, v]) => v).sort((a, b) => b[1] - a[1]);
  const top = Math.max(1, ...items.map(([, v]) => v));
  return items.map(([k, v]) => `<div class="bar"><span>${esc(D.labels[k].name)}</span><div class="t"><div style="width:${100 * v / top}%;background:${D.colors[D.labels[k].group]}"></div></div><span class="n">${v}</span></div>`).join("") || "<p>Rien trouvé.</p>";
}

function verdictOf(r) {
  const key = r.reliability.key === "faible" && r.score < 25 ? "incertain" : r.level.key;
  return { key, ...D.verdicts[key] };
}

function render(r, n) {
  const v = verdictOf(r);
  const seen = r.flags.slice(0, 4).map(f => `<li>${esc(f.plain)}</li>`).join("");
  const more = r.flags.length > 4 ? `<li>Et ${r.flags.length - 4} autre${r.flags.length - 4 > 1 ? "s" : ""} signe${r.flags.length - 4 > 1 ? "s" : ""}.</li>` : "";
  const tips = (r.flags.length ? r.flags.slice(0, 3).map(f => f.tip) : ["Ne donnez jamais vos codes ou mots de passe.", "Ne payez rien sous la pression."]).map(t => `<li>${esc(t)}</li>`).join("");
  const few = r.reliability.key !== "bonne" && v.key !== "incertain"
    ? `<p class="note">Seulement <b>${n} message${n > 1 ? "s" : ""}</b>. Pour être plus sûr, regardez encore un peu et recollez au moins 150 messages.</p>` : "";
  $("out").innerHTML = `<div class="verdict v-${v.color}" role="status">
<div class="lights" aria-hidden="true"><i class="l-rouge"></i><i class="l-orange"></i><i class="l-vert"></i></div>
<div><b>${esc(v.title)}</b><p>${esc(v.text)}</p></div></div>
${few}
${seen ? `<div class="box"><h2>Ce que nous avons vu</h2><ul>${seen}${more}</ul></div>` : ""}
<div class="box"><h2>Nos conseils</h2><ul>${tips}</ul></div>`;
  $("tech").innerHTML = `<p><b>Score : ${r.score} sur 100</b> (${n} messages${r.rolesKnown ? `, dont ${r.nEmit} du vendeur` : ""}).</p>
${r.flags.map(f => `<p><b>${esc(f.title)}</b> : ${esc(f.why)}</p>`).join("")}
<p><b>Messages du vendeur</b></p>${bars(r.emitCount)}<p><b>Messages du public</b></p>${bars(r.audCount)}`;
  $("out").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
}

function run() {
  const msgs = parse($("chat").value, $("host").value);
  if (!msgs.length) { $("out").innerHTML = '<p class="note">La case est vide. Collez d\'abord les messages du live.</p>'; return; }
  const r = analyze(msgs);
  render(r, msgs.length);
  last = { v: verdictOf(r), flags: r.flags, n: msgs.length };
  $("after").hidden = false;
}

let last = null;
function count() {
  const n = $("chat").value.split(/\r?\n/).filter(l => l.trim()).length;
  $("count").textContent = n + (n > 1 ? " messages" : " message");
  $("need").textContent = n >= D.reliability.reliable ? "C'est assez pour un bon résultat" : "Il en faut au moins " + D.reliability.reliable;
  const m = $("meter");
  m.firstElementChild.style.width = Math.min(100, 100 * n / D.reliability.reliable) + "%";
  m.classList.toggle("ok", n >= D.reliability.reliable);
}
function toast(t) { $("toast").textContent = t; setTimeout(() => { if ($("toast").textContent === t) $("toast").textContent = ""; }, 5000); }
async function pasteClip() {
  try {
    const t = await navigator.clipboard.readText();
    if (!t.trim()) { toast("Rien à coller. Copiez d'abord les messages du live."); return; }
    $("chat").value = ($("chat").value.trim() ? $("chat").value.trim() + "\n" : "") + t;
    count();
  } catch (e) {
    toast("Le téléphone n'autorise pas ce bouton. Appuyez longuement dans la case, puis sur Coller.");
    $("chat").focus();
  }
}
async function share() {
  if (!last) return;
  const why = last.flags.slice(0, 3).map(f => "- " + f.plain).join("\n");
  const text = `Résultat de la vérification d'un live de trading : ${last.v.title}.\n${last.v.text}${why ? "\n\nCe qui a été vu :\n" + why : ""}\n\nVérifiez vous aussi : ${location.href.split("#")[0]}`;
  try {
    if (navigator.share) { await navigator.share({ title: "Live de trading", text }); return; }
    await navigator.clipboard.writeText(text);
    toast("Texte copié. Collez-le dans WhatsApp ou un SMS.");
  } catch (e) {
    if (e && e.name === "AbortError") return;
    toast("Impossible de partager d'ici. Faites une capture d'écran du résultat.");
  }
}
$("advice").innerHTML = D.advice.map(a => `<li>${bold(a)}</li>`).join("");
$("go").addEventListener("click", run);
$("link").addEventListener("input", linkInfo);
$("ex").addEventListener("click", () => { $("chat").value = D.example; $("host").value = ""; count(); run(); });
$("ex2").addEventListener("click", () => { $("chat").value = D.example_ok; $("host").value = ""; count(); run(); });
$("chat").addEventListener("input", count);
$("paste").addEventListener("click", pasteClip);
$("share").addEventListener("click", share);
$("again").addEventListener("click", () => { $("chat").value = ""; count(); $("out").innerHTML = ""; $("tech").innerHTML = ""; $("after").hidden = true; last = null; scrollTo({ top: 0 }); $("chat").focus(); });
$("bigger").addEventListener("click", () => {
  const on = document.documentElement.classList.toggle("big");
  $("bigger").setAttribute("aria-pressed", String(on));
  $("bigger").textContent = on ? "Texte normal" : "Texte plus grand";
  try { localStorage.setItem("ltca-big", on ? "1" : ""); } catch (e) {}
});
try { if (localStorage.getItem("ltca-big")) $("bigger").click(); } catch (e) {}
$("clear").addEventListener("click", () => { $("chat").value = ""; $("host").value = ""; $("link").value = ""; linkInfo(); count(); $("out").innerHTML = ""; $("tech").innerHTML = ""; $("after").hidden = true; last = null; });
count();
if ($("link").value.trim()) linkInfo();
window.ltca = { parse, classify, analyze, parseLink, reliability, verdictOf };
}
</script>
__HOT__
</body></html>
"""

ENGINE = r"""const fold = t => t.toLowerCase().normalize("NFKD").replace(/\p{M}/gu, "").replace(/\u2019/g, "'");
const RX = {};
for (const [k, l] of Object.entries(D.labels)) RX[k] = l.patterns.map(p => new RegExp(fold(p), "u"));

function classify(text, role) {
  const f = fold(text);
  let labels = Object.keys(RX).filter(k => RX[k].some(r => r.test(f)));
  const emitter = role === "hote" || role === "moderateur";
  if (emitter && labels.includes("question_lien_groupe")) {
    labels = labels.filter(k => k !== "question_lien_groupe");
    if (!labels.includes("redirection_groupe_prive")) labels.push("redirection_groupe_prive");
  } else if (!emitter && labels.some(k => ["question_lien_groupe", "accusation_arnaque", "hostilite_createur"].includes(k))) {
    labels = labels.filter(k => D.labels[k].side !== "hote");
  }
  return labels;
}

function parse(text, hosts) {
  const H = new Set(hosts.split(",").map(h => h.trim().replace(/^@/, "").toLowerCase()).filter(Boolean));
  const out = [];
  text.split(/\r?\n/).forEach((line, i) => {
    if (!line.trim()) return;
    let role = "spectateur";
    line = line.replace(/^\s*\[?\d{1,2}:\d{2}(?::\d{2})?\]?\s*[-–]?\s*/, "");
    const h = line.match(/^\s*\[?(hote|hôte|host|streamer|live)\]?\s*[-:]\s*/i);
    const m = line.match(/^\s*\[?(modo|mod|moderateur|modérateur|moderator)\]?\s*[-:]\s*/i);
    if (h) { role = "hote"; line = line.slice(h[0].length); }
    else if (m) { role = "moderateur"; line = line.slice(m[0].length); }
    let author = "", body = line.trim();
    const a = line.match(/^([^:\n]{1,40}?)\s*:\s+(.+)$/);
    if (a && !/^(tp ?\d|sl|tp|entree|entrée|entry)$/i.test(a[1].trim())) { author = a[1].trim().replace(/^@/, ""); body = a[2].trim(); }
    if (H.has(author.toLowerCase())) role = "hote";
    out.push({ author: author || (role === "hote" ? "hote" : "ligne_" + (i + 1)), role, text: body });
  });
  return out;
}

function parseLink(url) {
  const u = String(url || "").trim();
  const tk = u.match(/tiktok\.com\/@([\w.]+)/i);
  if (tk) return { platform: "tiktok", host: tk[1], cmd: `ltca collect @${tk[1]} -o chat.jsonl --minutes 30` };
  if (/^@[\w.]+$/.test(u)) return { platform: "tiktok", host: u.slice(1), cmd: `ltca collect ${u} -o chat.jsonl --minutes 30` };
  if (/(youtube\.com|youtu\.be)\//i.test(u)) return { platform: "youtube", host: "", cmd: `ltca collect "${u.split(/[?&]si=/)[0]}" -o chat.jsonl` };
  if (/tiktok\.com|vm\.tiktok/i.test(u)) return { platform: "tiktok", host: "", cmd: "" };
  return null;
}

function linkInfo() {
  const r = parseLink($("link").value);
  const box = $("linkinfo");
  if (!$("link").value.trim()) { box.textContent = "La page ne peut pas lire un live toute seule. Le lien sert à reconnaître l'hôte et à préparer la commande de l'outil Python."; return; }
  if (!r) { box.textContent = "Lien non reconnu. Collez un lien TikTok ou YouTube."; return; }
  if (r.host && !$("host").value.trim()) $("host").value = r.host;
  const who = r.host ? ` Hôte reconnu : @${r.host}.` : r.platform === "tiktok" ? " Lien court : le compte de l'hôte n'est pas visible, tapez-le ci-dessous." : "";
  box.innerHTML = esc(`Live ${r.platform === "tiktok" ? "TikTok" : "YouTube"}.${who}`) + (r.cmd ? `<br>Avec l'outil Python : <code>${esc(r.cmd)}</code> puis <code>ltca analyze chat.jsonl</code>` : "");
}

function reliability(n) {
  const R = D.reliability, key = n >= R.reliable ? "bonne" : n >= R.partial ? "moyenne" : "faible";
  return { key, n, ...R.levels[key] };
}

function analyze(msgs) {
  const emitCount = {}, audCount = {}, examples = {};
  let nEmit = 0, nAud = 0, comm = 0, trade = 0, alert = 0;
  const core = ["promesse_gain_facile", "redirection_groupe_prive", "affiliation_broker_bonus", "vente_signaux_formation", "urgence_pression", "demande_argent_direct"];
  const byAuthor = {};
  for (const m of msgs) {
    const labels = classify(m.text, m.role);
    const emitter = m.role === "hote" || m.role === "moderateur";
    const bag = emitter ? emitCount : audCount;
    emitter ? nEmit++ : nAud++;
    for (const k of labels) { bag[k] = (bag[k] || 0) + 1; (examples[k] = examples[k] || []).push(m.text); }
    if (emitter) {
      if (labels.some(k => core.includes(k) || k === "incitation_copie")) comm++;
      else if (labels.includes("discussion_trading")) trade++;
    } else {
      if (labels.some(k => k === "accusation_arnaque" || k === "temoignage_perte")) alert++;
      const a = byAuthor[m.author] = byAuthor[m.author] || { n: 0, hostile: 0 };
      a.n++; if (labels.includes("hostilite_createur")) a.hostile++;
    }
  }
  const rolesKnown = nEmit > 0;
  const counts = {};
  for (const k of Object.keys(D.labels)) counts[k] = (emitCount[k] || 0) + (rolesKnown ? 0 : (audCount[k] || 0));
  const idx = {
    commercial_index: rolesKnown && comm + trade ? 100 * comm / (comm + trade) : null,
    audience_alert_index: nAud ? 100 * alert / nAud : null,
  };
  const flags = [];
  for (const f of D.flags) {
    const v = f.label ? counts[f.label] : idx[f.index];
    if (v != null && v >= f.min) flags.push({ ...f, value: v });
  }
  const score = Math.min(100, flags.reduce((s, f) => s + f.weight, 0));
  const level = D.levels.find(l => score >= l.min);
  const haters = Object.values(byAuthor).filter(a => a.hostile >= 2 && a.hostile / a.n >= 0.3).length;
  return { score, level, flags, rolesKnown, examples, emitCount, audCount, nEmit, nAud, haters, idx, reliability: reliability(msgs.length) };
}

"""

HOT = """<script type="module">const h=self.claude?.hot,$=i=>document.getElementById(i),v=e=>/checkbox|radio/.test(e.type)?e.checked:e.value,was={},t={},L=new Promise(r=>addEventListener('DOMContentLoaded',r)).then(()=>document.querySelectorAll('input,textarea,select').forEach(e=>{if(/^[cr]|-o/.test(e.type)||!/[^a-z](file|select-m.*|pass(wd|words?|code|phrase|port)?|pwd|[a-z]*(secret|token)|(api|private)[\\W_]*keys?|cc(n.*)?|(credit|debit)?card(n.*)?|cv[vc]|security[\\W_]*(code|num.*)|ssn|iban|pin(code)?|t?otp|(account|routing)[\\W_]*n(um(ber)?|o)|one-time)[^a-z]/i.test(['',e.type,e.id,e.name,e.autocomplete,e.ariaLabel,e.placeholder,e.labels?.[0]?.textContent,''].join().replace(/[A-Z]+/g,c=>' '+c)))was[e.id]=v(e)}));let n=0;for(const x of['keydown','pointerdown'])addEventListener(x,e=>e.isTrusted&&(n=0),true);addEventListener('input',e=>{t[e.target.id]=1;h?.snapshot(()=>({_:Object.keys(t).filter(i=>i in was&&$(i)).map(i=>[i,was[i],v($(i))]),n:n+1}))},true);h?.ready(async d=>{await L;if((n=d.n|0)<9)d._?.forEach(([i,a,b])=>{const e=$(i),c=e&&v(e);if(e&&was[i]===a&&c!==b)if(b===!!b)e.click();else if(e.value=b,e.value!==b)e.value=c;else for(const x of['input','change'])e.dispatchEvent(new Event(x,{bubbles:true}))})})</script>"""


def render_web(labels_path: str | None = None) -> str:
    data = json.dumps(build_data(labels_path), ensure_ascii=False).replace("</", "<\\/")
    return PAGE.replace("__ENGINE__", ENGINE).replace("__DATA__", data).replace("__HOT__", HOT)


def write_web(out_path: str | Path = "docs/index.html", labels_path: str | None = None) -> Path:
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_web(labels_path), encoding="utf-8")
    return out

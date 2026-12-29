"""Interface en ligne de commande : `ltca`.

    ltca demo                         # live fictif « piège » -> examples/output/
    ltca demo --scenario sain         # live fictif « sain », pour comparer
    ltca collect URL -o chat.jsonl    # YouTube (URL) ou TikTok (@compte, live en cours)
    ltca paste chat.txt --host @compte  # copier-coller de n'importe quelle plateforme
    ltca analyze chat.jsonl -o out/   # étiquettes, profils, score de risque + rapport
    ltca report out/summary.json -o out/dashboard.html
    ltca web -o docs/index.html       # page web de vérification, sans installation
    ltca check "investis 50 000 F et gagne 500 000"   # tester une phrase
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .analyze import Settings, analyze, write_outputs
from .classify import RuleClassifier, RuleToxicity
from .collect import collect_tiktok, collect_youtube, detect_platform, load_messages, parse_pasted, save_jsonl
from .config import load_taxonomy
from .privacy import Pseudonymizer
from .report import write_report


def _engines(args, taxonomy):
    if args.backend == "zeroshot":
        from .classify import ZeroShotClassifier
        clf = ZeroShotClassifier(taxonomy, threshold=args.zs_threshold)
    else:
        clf = RuleClassifier(taxonomy)
    if args.toxicity == "detoxify":
        from .classify import ToxicityScorer
        tox = ToxicityScorer()
    else:
        tox = RuleToxicity()
    return clf, tox


def _run(messages, args, demo=False) -> int:
    taxonomy = load_taxonomy(args.labels)
    clf, tox = _engines(args, taxonomy)
    settings = Settings(bucket_minutes=args.bucket, hater_min_hostile=args.hater_min,
                        hater_min_ratio=args.hater_ratio, stream_title=args.title)
    result = analyze(messages, taxonomy, clf, tox, Pseudonymizer(args.salt), settings)
    paths = write_outputs(result, args.out)
    html = write_report(result["summary"], Path(args.out) / "dashboard.html", demo=demo)
    s = result["summary"]
    r = s["risk"]
    print(f"Score de risque : {r['score']}/100 ({r['level_name']}) · drapeaux : "
          + (", ".join(f["title"] for f in r["flags"]) or "aucun"))
    rel = r["reliability"]
    if rel["key"] != "bonne":
        print(f"Attention : {rel['name'].lower()}. {rel['text']}")
    print(f"{s['n_messages']} messages · {s['n_authors']} auteurs · indice commercial {s['commercial_index']} · "
          f"haters potentiels {s['n_haters']} · critiques récurrents {s['n_critics']}")
    for p in [*paths.values(), html]:
        print(f"  -> {p}")
    return 0


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("-o", "--out", default="out", help="dossier de sortie (défaut : out)")
    p.add_argument("--labels", help="votre propre fichier labels.toml")
    p.add_argument("--backend", choices=["regles", "zeroshot"], default="regles",
                   help="moteur de classification (zeroshot demande ltca[ml])")
    p.add_argument("--zs-threshold", type=float, default=0.75, help="seuil du zero-shot (défaut 0.75)")
    p.add_argument("--toxicity", choices=["regles", "detoxify"], default="regles", help="moteur de toxicité")
    p.add_argument("--bucket", type=int, default=5, help="minutes par tranche de chronologie")
    p.add_argument("--hater-min", type=int, default=2, help="messages hostiles minimum pour un hater potentiel")
    p.add_argument("--hater-ratio", type=float, default=0.3, help="part minimale de messages hostiles")
    p.add_argument("--salt", help="sel du hachage (sinon LTCA_SALT, sinon aléatoire)")
    p.add_argument("--title", default="Live analysé", help="titre affiché sur le tableau de bord")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ltca", description="Analyse du chat des lives de trading (FR/EN).")
    parser.add_argument("--version", action="version", version=f"ltca {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("collect", help="lire le chat d'un live YouTube ou TikTok (fichier PRIVÉ, contient les pseudos)")
    p.add_argument("source", help="URL YouTube, ou @compte / URL TikTok d'un live en cours")
    p.add_argument("-o", "--out", default="chat.jsonl")
    p.add_argument("--platform", choices=["auto", "youtube", "tiktok"], default="auto")
    p.add_argument("--max", type=int, default=None, help="nombre maximum de messages")
    p.add_argument("--minutes", type=float, default=60, help="TikTok : durée d'écoute maximale")

    p = sub.add_parser("paste", help="analyser un chat copié-collé (.txt, ou - pour l'entrée standard)")
    p.add_argument("input", help="fichier texte, ou - pour coller dans le terminal")
    p.add_argument("--host", default="", help="pseudo(s) de l'hôte, séparés par des virgules")
    p.add_argument("--mods", default="", help="pseudo(s) des modérateurs, séparés par des virgules")
    _common(p)

    p = sub.add_parser("check", help="tester un ou plusieurs messages (pour les contributeurs)")
    p.add_argument("messages", nargs="+", help="messages à tester, entre guillemets")
    p.add_argument("--role", default="hote", choices=["hote", "moderateur", "spectateur"])
    p.add_argument("--labels", help="votre propre fichier labels.toml")

    p = sub.add_parser("web", help="générer la page web de vérification (un seul fichier HTML)")
    p.add_argument("-o", "--out", default="docs/index.html")
    p.add_argument("--labels", help="votre propre fichier labels.toml")

    p = sub.add_parser("analyze", help="analyser un fichier JSONL, JSON ou CSV")
    p.add_argument("input")
    _common(p)

    p = sub.add_parser("demo", help="lancer l'analyse sur un live fictif")
    _common(p)
    p.set_defaults(out=None, title=None, salt="demo-ltca")
    p.add_argument("--scenario", choices=["piege", "sain"], default="piege", help="live fictif à analyser")
    p.add_argument("--save-chat", default=None, help="où écrire le chat fictif")

    p = sub.add_parser("report", help="régénérer le tableau de bord depuis summary.json")
    p.add_argument("summary")
    p.add_argument("-o", "--out", default="dashboard.html")

    args = parser.parse_args(argv)
    if args.cmd == "collect":
        platform = detect_platform(args.source) if args.platform == "auto" else args.platform
        if platform == "tiktok":
            msgs = collect_tiktok(args.source, args.max, args.minutes)
        else:
            msgs = collect_youtube(args.source, args.max)
        n = save_jsonl(msgs, args.out)
        print(f"{n} messages {platform} enregistrés dans {args.out} (fichier privé : ne le publiez pas)")
        return 0
    if args.cmd == "paste":
        raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        return _run(parse_pasted(raw, args.host.split(","), args.mods.split(",")), args)
    if args.cmd == "check":
        clf = RuleClassifier(load_taxonomy(args.labels))
        for text in args.messages:
            pred = clf.predict(text, role=args.role)
            print(f"« {text} »")
            if not pred.labels:
                print("  -> aucune catégorie")
            for k in pred.labels:
                why = ", ".join(pred.evidence.get(k, [])) or "règle de rôle"
                print(f"  -> {k}  (motif : {why})")
        return 0
    if args.cmd == "web":
        from .web import write_web
        print(write_web(args.out, args.labels))
        return 0
    if args.cmd == "analyze":
        return _run(load_messages(args.input), args)
    if args.cmd == "demo":
        from .synthetic import generate, generate_healthy
        sain = args.scenario == "sain"
        messages = generate_healthy() if sain else generate()
        args.out = args.out or ("examples/output-sain" if sain else "examples/output")
        args.title = args.title or ("Live fictif : analyse sans promotion" if sain else "Live fictif : l'or en direct")
        args.save_chat = args.save_chat or ("examples/sample_chat_sain.jsonl" if sain else "examples/sample_chat.jsonl")
        if args.save_chat:
            Path(args.save_chat).parent.mkdir(parents=True, exist_ok=True)
            save_jsonl(messages, args.save_chat)
        return _run(messages, args, demo=True)
    if args.cmd == "report":
        print(write_report(args.summary, args.out))
        return 0
    return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

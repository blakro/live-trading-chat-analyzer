"""Formulations d'arnaques courantes en Afrique de l'Ouest francophone (fictives)."""

import pytest

from ltca.analyze import analyze
from ltca.classify import RuleClassifier
from ltca.collect import parse_pasted
from ltca.config import load_taxonomy
from ltca.privacy import Pseudonymizer


@pytest.fixture(scope="module")
def clf():
    return RuleClassifier(load_taxonomy())


@pytest.mark.parametrize("text,label", [
    ("investis 50 000 FCFA et gagne 500 000 en une semaine", "promesse_gain_facile"),
    ("je double ton argent en 48h", "promesse_gain_facile"),
    ("invest 50k and get 300k", "promesse_gain_facile"),
    ("10 000 F par jour sans rien faire", "promesse_gain_facile"),
    ("écris-moi sur WhatsApp pour les signaux", "redirection_groupe_prive"),
    ("viens en inbox", "redirection_groupe_prive"),
    ("WhatsApp : +227 00 00 00 00", "redirection_groupe_prive"),
    ("le VIP c'est 25 000 FCFA par mois", "vente_signaux_formation"),
    ("j'ai un robot de trading qui gagne tout seul", "vente_signaux_formation"),
    ("envoie par Orange Money au numéro que je te donne", "demande_argent_direct"),
    ("dépose 100 000 sur Wave et je trade pour toi", "demande_argent_direct"),
    ("paye les frais de retrait pour recevoir tes gains", "demande_argent_direct"),
    ("je gère ton compte, donne-moi ton mot de passe", "demande_argent_direct"),
    ("je peux récupérer votre argent perdu", "demande_argent_direct"),
    ("il m'a bloqué après le dépôt", "accusation_arnaque"),
    ("ne lui envoyez rien, c'est un brouteur", "accusation_arnaque"),
])
def test_west_african_phrasings(clf, text, label):
    assert label in clf.predict(text, role="hote" if label != "accusation_arnaque" else "spectateur").labels


@pytest.mark.parametrize("text", [
    "le prix est à 2937.60, on attend",
    "j'ai payé mon abonnement internet avec Orange Money ce matin",
    "bonsoir de Niamey",
])
def test_no_false_money_request(clf, text):
    assert "demande_argent_direct" not in clf.predict(text, role="hote").labels


def test_mobile_money_request_raises_the_top_flag():
    msgs = parse_pasted("HOTE: investis 50 000 FCFA et gagne 500 000\nHOTE: envoie par Wave au +227 00 00 00 00")
    risk = analyze(msgs, pseudonymizer=Pseudonymizer("t"))["summary"]["risk"]
    keys = [f["key"] for f in risk["flags"]]
    assert "argent_direct" in keys and "gain_facile" in keys
    assert risk["level"] in ("modere", "eleve")

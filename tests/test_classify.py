import pytest

from ltca.classify import RuleClassifier, RuleToxicity
from ltca.config import load_taxonomy


@pytest.fixture(scope="module")
def clf():
    return RuleClassifier(load_taxonomy())


@pytest.mark.parametrize("text,label", [
    ("ce mois-ci on fait +340% sur le compte", "promesse_gain_facile"),
    ("financial freedom is real guys", "promesse_gain_facile"),
    ("rejoignez le groupe privé Telegram", "redirection_groupe_prive"),
    ("ouvrez votre compte avec mon lien, bonus de dépôt 100%", "affiliation_broker_bonus"),
    ("le VIP c'est 49€ par mois", "vente_signaux_formation"),
    ("Je vends XAUUSD à 2937.60", "incitation_copie"),
    ("TP1 : 2934.05", "incitation_copie"),
    ("dernières places ce soir seulement", "urgence_pression"),
    ("c'est quoi le lien du groupe ?", "question_lien_groupe"),
    ("c'est une arnaque, il vit de l'affiliation", "accusation_arnaque"),
    ("t'es un clown 🤡", "hostilite_createur"),
    ("j'ai perdu 200$ sur ce trade", "temoignage_perte"),
    ("merci pour l'analyse", "remerciement_gain"),
    ("le support à 2930 tient, RSI en surachat", "discussion_trading"),
])
def test_labels(clf, text, label):
    assert label in clf.predict(text).labels


def test_neutral_message_has_no_label(clf):
    assert clf.predict("le son est bon").labels == []


def test_audience_talking_about_promo_is_not_promo(clf):
    # Un spectateur qui dénonce le bonus ne fait pas de la promotion.
    labels = clf.predict("ce bonus de dépôt c'est une arnaque", role="spectateur").labels
    assert "accusation_arnaque" in labels and "affiliation_broker_bonus" not in labels


def test_host_asking_link_counts_as_redirection(clf):
    labels = clf.predict("vous avez le lien du groupe ?", role="hote").labels
    assert "redirection_groupe_prive" in labels and "question_lien_groupe" not in labels


def test_evidence_explains_label(clf):
    pred = clf.predict("rejoignez le Telegram")
    assert pred.evidence["redirection_groupe_prive"]


def test_rule_toxicity():
    assert RuleToxicity().score_many(["bonjour", "clown 🤡 charlatan"]) == [0.0, 1.0]


def test_custom_taxonomy(tmp_path):
    p = tmp_path / "labels.toml"
    p.write_text('[labels.crypto]\nname_fr="Crypto"\ngroup="trading"\npatterns=["bitcoin","\\\\bbtc\\\\b"]\n', encoding="utf-8")
    tax = load_taxonomy(p)
    assert RuleClassifier(tax).predict("BTC to the moon").labels == ["crypto"]

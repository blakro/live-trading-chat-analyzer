from ltca.text import detect_language, fold, market_bias, sentiment, sentiment_label, tokens, top_words


def test_fold_removes_accents_keeps_emoji():
    assert fold("Arnaqué ! 🤡") == "arnaque ! 🤡"


def test_tokens_drop_stopwords_links_and_short_words():
    assert tokens("Le lien https://t.me/x est dans la description") == ["lien", "description"]
    assert tokens("l’affiliation privée") == ["affiliation", "privée"]


def test_language():
    assert detect_language("merci pour le live, c'est top") == "fr"
    assert detect_language("thanks for the stream, this is great") == "en"
    assert detect_language("🔥🔥") == "?"


def test_trading_jargon_is_not_negative_sentiment():
    # « short », « sell », « crash » décrivent le marché, pas l'humeur.
    assert sentiment("je short l'or, sell avant le crash") == 0.0
    assert market_bias("je short l'or, sell avant le crash") == "baissier"
    assert market_bias("long nasdaq 🚀") == "haussier"


def test_sentiment_polarity_and_negation():
    assert sentiment_label(sentiment("merci bravo top analyse")) == "positif"
    assert sentiment_label(sentiment("arnaque, menteur, honte")) == "negatif"
    assert sentiment("c'est pas nul") > 0


def test_top_words_counts_once_per_message():
    assert top_words(["lien lien lien", "lien groupe"])[0] == ("lien", 2)

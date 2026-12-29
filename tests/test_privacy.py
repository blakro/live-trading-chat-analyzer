from ltca.privacy import Pseudonymizer, redact


def test_pseudonymizer_is_stable_and_salted():
    a, b = Pseudonymizer("sel-1"), Pseudonymizer("sel-2")
    assert a("Moussa") == a("Moussa")
    assert a("Moussa") != b("Moussa")
    assert a("Moussa").startswith("u_") and "Moussa" not in a("Moussa")


def test_random_salt_by_default(monkeypatch):
    monkeypatch.delenv("LTCA_SALT", raising=False)
    assert Pseudonymizer()("x") != Pseudonymizer()("x")


def test_env_salt(monkeypatch):
    monkeypatch.setenv("LTCA_SALT", "fixe")
    assert Pseudonymizer()("x") == Pseudonymizer()("x")


def test_redact_masks_personal_data_but_keeps_signal():
    out = redact("@Awa_77 rejoins https://t.me/+AbC123 ou appelle le +227 00 00 00 00, mail a.b@x.com, prix 2937.60")
    assert "@membre" in out and "Awa" not in out
    assert "[lien t.me]" in out and "AbC123" not in out
    assert "[tel]" in out and "[email]" in out
    assert "2937.60" in out

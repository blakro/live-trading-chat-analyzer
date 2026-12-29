"""Chargement de la taxonomie des catégories (fichier TOML)."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from .text import fold

GROUP_ORDER = ["trading", "commercial", "positif", "critique", "autre"]


@dataclass
class Label:
    key: str
    name_fr: str
    name_en: str
    group: str
    side: str
    description_fr: str
    description_en: str
    patterns: list[str] = field(default_factory=list)
    regexes: list[re.Pattern] = field(default_factory=list, repr=False)

    def matches(self, folded_text: str) -> list[str]:
        """Renvoie les motifs trouvés (utile pour expliquer une étiquette)."""
        return [r.pattern for r in self.regexes if r.search(folded_text)]


@dataclass
class Taxonomy:
    labels: dict[str, Label]
    groups: dict[str, dict[str, str]]

    def by_group(self, group: str) -> list[str]:
        return [k for k, lab in self.labels.items() if lab.group == group]

    def group_name(self, group: str, lang: str = "fr") -> str:
        return self.groups.get(group, {}).get(f"name_{lang}", group)


def load_taxonomy(path: str | Path | None = None) -> Taxonomy:
    """Charge `labels.toml` (celui du paquet par défaut, ou le vôtre)."""
    if path is None:
        raw = resources.files("ltca").joinpath("data/labels.toml").read_bytes()
    else:
        raw = Path(path).read_bytes()
    data = tomllib.loads(raw.decode("utf-8"))
    labels = {}
    for key, d in data.get("labels", {}).items():
        lab = Label(
            key=key,
            name_fr=d.get("name_fr", key),
            name_en=d.get("name_en", key),
            group=d.get("group", "autre"),
            side=d.get("side", "tous"),
            description_fr=d.get("description_fr", ""),
            description_en=d.get("description_en", ""),
            patterns=list(d.get("patterns", [])),
        )
        # Les motifs sont écrits sans accents : on les « plie » aussi, au cas où.
        lab.regexes = [re.compile(fold(p)) for p in lab.patterns]
        labels[key] = lab
    return Taxonomy(labels=labels, groups=data.get("groups", {}))

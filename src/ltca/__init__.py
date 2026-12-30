"""ltca — Live Trading Chat Analyzer.

Repère dans le chat d'un live de trading les signaux commerciaux de l'hôte
(promesses, groupes privés, affiliation, copie de positions, urgence) et les
réactions de l'audience (critiques, pertes, hostilité, remerciements).
"""

__version__ = "0.3.0"

from .analyze import Settings, analyze  # noqa: E402,F401
from .config import load_taxonomy  # noqa: E402,F401

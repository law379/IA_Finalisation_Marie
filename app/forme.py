"""FORME : outils de mise en forme.

Groupe 1 — Police : police, taille, gras, italique, souligné, barré.
Une forme s'applique à un paragraphe entier. Le texte n'est jamais modifié.
"""

from dataclasses import dataclass

from PySide6.QtGui import QFont, QTextCharFormat

TAILLE_DEFAUT = 12
TAILLE_MIN = 6
TAILLE_MAX = 96


@dataclass
class FormePolice:
    """Apparence d'un paragraphe (groupe Police)."""

    police: str
    taille: int = TAILLE_DEFAUT
    gras: bool = False
    italique: bool = False
    souligne: bool = False
    barre: bool = False


def format_qt(forme):
    """Traduit une FormePolice en format Qt pour l'affichage."""
    f = QTextCharFormat()
    f.setFontFamilies([forme.police])
    f.setFontPointSize(forme.taille)
    f.setFontWeight(QFont.Weight.Bold if forme.gras else QFont.Weight.Normal)
    f.setFontItalic(forme.italique)
    f.setFontUnderline(forme.souligne)
    f.setFontStrikeOut(forme.barre)
    return f

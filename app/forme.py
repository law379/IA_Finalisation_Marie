"""FORME : outils de mise en forme.

Groupe 1 — Police : police, taille, gras, italique, souligné, barré.
Une forme s'applique à une sélection, ou au paragraphe entier s'il n'y a pas
de sélection. Le texte n'est jamais modifié.
"""

from dataclasses import dataclass

from PySide6.QtGui import QFont, QTextCharFormat

TAILLE_DEFAUT = 12
TAILLE_MIN = 6
TAILLE_MAX = 96
CHAMPS = ("police", "taille", "gras", "italique", "souligne", "barre")


@dataclass
class FormePolice:
    """Apparence d'un morceau de texte (groupe Police)."""

    police: str
    taille: int = TAILLE_DEFAUT
    gras: bool = False
    italique: bool = False
    souligne: bool = False
    barre: bool = False


def format_partiel(champ, valeur):
    """Format Qt qui ne change qu'un seul réglage (les autres restent)."""
    f = QTextCharFormat()
    if champ == "police":
        f.setFontFamilies([valeur])
    elif champ == "taille":
        f.setFontPointSize(valeur)
    elif champ == "gras":
        f.setFontWeight(QFont.Weight.Bold if valeur else QFont.Weight.Normal)
    elif champ == "italique":
        f.setFontItalic(valeur)
    elif champ == "souligne":
        f.setFontUnderline(valeur)
    elif champ == "barre":
        f.setFontStrikeOut(valeur)
    else:
        raise ValueError(f"Réglage de police inconnu : {champ}")
    return f


def format_qt(forme):
    """Format Qt complet à partir d'une FormePolice."""
    f = QTextCharFormat()
    for champ in CHAMPS:
        f.merge(format_partiel(champ, getattr(forme, champ)))
    return f


def lire_forme(fmt, police_defaut):
    """FormePolice à partir d'un format Qt (pour l'affichage de la barre et la sortie)."""
    familles = fmt.fontFamilies()
    return FormePolice(
        police=familles[0] if familles else police_defaut,
        taille=round(fmt.fontPointSize()) or TAILLE_DEFAUT,
        gras=fmt.fontWeight() >= QFont.Weight.Bold,
        italique=fmt.fontItalic(),
        souligne=fmt.fontUnderline(),
        barre=fmt.fontStrikeOut(),
    )

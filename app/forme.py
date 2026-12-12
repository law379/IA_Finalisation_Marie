"""FORME : outils de mise en forme.

Groupe 1 — Police : police, taille, gras, italique, souligné, barré.
Groupe 2 — Paragraphe : alignement, interligne, espaces, retrait (plus bas).
Groupe 6a — Listes : puces ou numéros (tout en bas).
Une forme de police s'applique à une sélection, ou au paragraphe entier s'il n'y a pas
de sélection. Le texte n'est jamais modifié.
"""

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFormat, QTextListFormat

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


# ---------- Groupe 2 — Paragraphe ----------
# Alignement, interligne, espace avant et après (pt), retrait de 1re ligne (cm),
# nouvelle page (saut de page avant le paragraphe, groupe 4),
# lignes vides avant / après et position sur la page (voir `app/position.py`).
# S'applique aux paragraphes entiers touchés par la sélection.

ALIGNEMENTS = {
    "gauche": Qt.AlignmentFlag.AlignLeft,
    "centre": Qt.AlignmentFlag.AlignHCenter,
    "droite": Qt.AlignmentFlag.AlignRight,
    "justifie": Qt.AlignmentFlag.AlignJustify,
}
INTERLIGNES = (1.0, 1.15, 1.5, 2.0)  # valeurs rapides ; toute valeur entre MIN et MAX est permise
INTERLIGNE_MIN = 0.5
INTERLIGNE_MAX = 5.0
ESPACE_MAX = 72  # pt
RETRAIT_MAX = 5.0  # cm
RETRAIT_COTE_MAX = 10.0  # cm, retrait gauche ou droite de tout le paragraphe
LIGNES_MAX = 50  # lignes vides avant ou après
# clé : nom affiché ; « aucune » = le paragraphe suit le texte
POSITIONS = {
    "aucune": "Aucune (suit le texte)",
    "haut": "En haut de la page",
    "centre": "Au centre de la page",
    "bas": "En bas de la page",
}
# Ajouts à la fin seulement : le rang donne le numéro de propriété gardé dans les .msb.
CHAMPS_PARAGRAPHE = (
    "alignement",
    "interligne",
    "espace_avant",
    "espace_apres",
    "retrait",
    "nouvelle_page",
    "lignes_avant",
    "lignes_apres",
    "position",
)
CHAMPS_PLACEMENT = ("nouvelle_page", "lignes_avant", "lignes_apres", "position")

# Les valeurs choisies sont gardées telles quelles dans le paragraphe,
# pour les relire sans arrondi.
_PROPRIETES = {champ: QTextFormat.Property.UserProperty + 1 + i for i, champ in enumerate(CHAMPS_PARAGRAPHE)}
_PX_PAR_PT = 96 / 72
_PX_PAR_CM = 96 / 2.54


@dataclass
class FormeParagraphe:
    """Réglages d'un paragraphe (groupe Paragraphe)."""

    alignement: str = "gauche"
    interligne: float = 1.0
    espace_avant: int = 0  # pt
    espace_apres: int = 8  # pt
    retrait: float = 0.0  # cm
    nouvelle_page: bool = False  # saut de page avant le paragraphe
    lignes_avant: int = 0  # lignes vides réservées avant (aucun caractère ajouté)
    lignes_apres: int = 0
    position: str = "aucune"  # voir POSITIONS


def format_paragraphe_partiel(champ, valeur):
    """Format de paragraphe Qt qui ne change qu'un seul réglage."""
    f = QTextBlockFormat()
    if champ == "alignement":
        f.setAlignment(ALIGNEMENTS[valeur])
    elif champ == "interligne":
        f.setLineHeight(valeur * 100, QTextBlockFormat.LineHeightTypes.ProportionalHeight.value)
    elif champ == "espace_avant":
        f.setTopMargin(valeur * _PX_PAR_PT)
    elif champ == "espace_apres":
        f.setBottomMargin(valeur * _PX_PAR_PT)
    elif champ == "retrait":
        f.setTextIndent(valeur * _PX_PAR_CM)
    elif champ == "nouvelle_page":
        f.setPageBreakPolicy(
            QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore if valeur else QTextFormat.PageBreakFlag.PageBreak_Auto
        )
    elif champ in ("lignes_avant", "lignes_apres"):
        if not isinstance(valeur, int) or not 0 <= valeur <= LIGNES_MAX:
            raise ValueError(f"Nombre de lignes vides impossible : {valeur} (de 0 à {LIGNES_MAX}).")
        # Gardé seulement : l'espace est calculé à la sortie (`app/position.py`).
    elif champ == "position":
        if valeur not in POSITIONS:
            raise ValueError(f"Position sur la page inconnue : {valeur}")
    else:
        raise ValueError(f"Réglage de paragraphe inconnu : {champ}")
    f.setProperty(_PROPRIETES[champ], valeur)
    return f


def format_paragraphe(forme):
    """Format de paragraphe Qt complet à partir d'une FormeParagraphe."""
    f = QTextBlockFormat()
    for champ in CHAMPS_PARAGRAPHE:
        f.merge(format_paragraphe_partiel(champ, getattr(forme, champ)))
    return f


def garder_placement(ancien, nouveau):
    """Ajoute à `nouveau` le saut de page, les lignes vides et la position de `ancien`
    (un rôle ou un profil ne les efface pas)."""
    para = lire_paragraphe(ancien)
    for champ in CHAMPS_PLACEMENT:
        nouveau.merge(format_paragraphe_partiel(champ, getattr(para, champ)))
    return nouveau


def lire_paragraphe(fmt):
    """FormeParagraphe à partir d'un format de paragraphe Qt."""
    forme = FormeParagraphe()
    for champ, prop in _PROPRIETES.items():
        if fmt.hasProperty(prop):
            setattr(forme, champ, fmt.property(prop))
    return forme


# ---------- Groupe 6a — Listes ----------
# Puces ou numéros affichés à côté du paragraphe. Le texte n'est pas modifié.

STYLES_LISTE = {
    "puces": QTextListFormat.Style.ListDisc,
    "numeros": QTextListFormat.Style.ListDecimal,
}


def style_liste(bloc):
    """« puces », « numeros » ou None pour un paragraphe."""
    liste = bloc.textList()
    if liste is None:
        return None
    for cle, style in STYLES_LISTE.items():
        if liste.format().style() == style:
            return cle
    return None


def blocs_touches(curseur):
    """Paragraphes entiers touchés par la sélection (ou celui du curseur)."""
    doc = curseur.document()
    bloc = doc.findBlock(curseur.selectionStart())
    dernier = doc.findBlock(curseur.selectionEnd())
    blocs = []
    while bloc.isValid():
        blocs.append(bloc)
        if bloc == dernier:
            break
        bloc = bloc.next()
    return blocs


def retirer_liste(blocs):
    for bloc in blocs:
        liste = bloc.textList()
        if liste is not None:
            liste.remove(bloc)
            c = QTextCursor(bloc)
            fmt = c.blockFormat()
            fmt.setIndent(0)
            c.setBlockFormat(fmt)


def mettre_en_liste(curseur, cle):
    """Met les paragraphes touchés dans une seule liste (puces ou numéros)."""
    mettre_blocs_en_liste(blocs_touches(curseur), cle)


def mettre_blocs_en_liste(blocs, cle):
    """Met les paragraphes donnés dans une seule liste (puces ou numéros)."""
    if cle not in STYLES_LISTE:
        raise ValueError(f"Style de liste inconnu : {cle}")
    if not blocs:
        raise ValueError("Aucun paragraphe à mettre en liste.")
    retirer_liste(blocs)
    fmt = QTextListFormat()
    fmt.setStyle(STYLES_LISTE[cle])
    if cle == "numeros":
        fmt.setNumberSuffix(".")
    liste = QTextCursor(blocs[0]).createList(fmt)
    for bloc in blocs[1:]:
        liste.add(bloc)

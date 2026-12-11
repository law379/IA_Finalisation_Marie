"""FORME : groupe 7 — Modèles (roman, CV, lettre, poème, journal).

Un modèle règle d'un coup la page et les paragraphes de tout le document.
Ensuite, tout reste modifiable avec les barres et « Mise en page ».
Le texte n'est jamais modifié : un modèle n'ajoute ni séparateur ni page de titre.
L'en-tête et le pied de page (textes de l'utilisateur) sont gardés.
"""

from dataclasses import replace

from PySide6.QtGui import QTextCursor

from app.forme import format_paragraphe_partiel
from app.roles import lire_role

# Rôles qui peuvent commencer sur une nouvelle page selon le modèle.
ROLES_SAUT = ("titre", "date")

# clé : (nom affiché, réglages de page, réglages des paragraphes de rôle Paragraphe,
#        rôles qui commencent sur une nouvelle page)
MODELES = {
    "roman": (
        "Roman",
        {
            "format": "A5", "paysage": False, "haut": 2.0, "bas": 2.0, "gauche": 2.0, "droite": 1.5,
            "miroir": True, "numero": "bas_centre", "rien_premiere_page": True,
            "sommaire": "apres_premiere", "sommaire_titres_seuls": False,
        },
        {"alignement": "justifie", "interligne": 1.15, "espace_avant": 0, "espace_apres": 0, "retrait": 0.7},
        ("titre",),
    ),
    "cv": (
        "CV",
        {
            "format": "A4", "paysage": False, "haut": 2.0, "bas": 2.0, "gauche": 2.0, "droite": 2.0,
            "miroir": False, "numero": "aucun", "rien_premiere_page": False,
            "sommaire": "aucun", "sommaire_titres_seuls": False,
        },
        {"alignement": "gauche", "interligne": 1.0, "espace_avant": 0, "espace_apres": 6, "retrait": 0.0},
        (),
    ),
    "lettre": (
        "Lettre",
        {
            "format": "A4", "paysage": False, "haut": 2.5, "bas": 2.5, "gauche": 2.5, "droite": 2.5,
            "miroir": False, "numero": "aucun", "rien_premiere_page": False,
            "sommaire": "aucun", "sommaire_titres_seuls": False,
        },
        {"alignement": "gauche", "interligne": 1.0, "espace_avant": 0, "espace_apres": 8, "retrait": 0.0},
        (),
    ),
    "poeme": (
        "Poème",
        {
            "format": "A5", "paysage": False, "haut": 2.0, "bas": 2.0, "gauche": 2.0, "droite": 2.0,
            "miroir": False, "numero": "aucun", "rien_premiere_page": False,
            "sommaire": "aucun", "sommaire_titres_seuls": False,
        },
        {"alignement": "gauche", "interligne": 1.15, "espace_avant": 0, "espace_apres": 12, "retrait": 0.0},
        (),
    ),
    "journal": (
        "Journal",
        {
            "format": "A5", "paysage": False, "haut": 2.0, "bas": 2.0, "gauche": 2.0, "droite": 2.0,
            "miroir": False, "numero": "bas_centre", "rien_premiere_page": False,
            "sommaire": "aucun", "sommaire_titres_seuls": False,
        },
        {"alignement": "justifie", "interligne": 1.15, "espace_avant": 0, "espace_apres": 8, "retrait": 0.0},
        ("date",),
    ),
}


def nom_modele(cle):
    return MODELES[cle][0]


def appliquer_modele(document, mise_en_page, cle):
    """Règle les paragraphes du document et renvoie la nouvelle MiseEnPage.

    - Paragraphes de rôle « Paragraphe » : alignement, interligne, espaces, retrait du modèle.
    - Rôles Titre et Date : nouvelle page ou non, selon le modèle
      (jamais sur le 1er paragraphe, pour ne pas créer une page vide).
    - Les autres rôles gardent leurs réglages. Les listes sont gardées.
    """
    if cle not in MODELES:
        raise ValueError(f"Modèle inconnu : {cle}")
    _, page, para, _ = MODELES[cle]

    fmt_para = None
    for champ, valeur in para.items():
        partiel = format_paragraphe_partiel(champ, valeur)
        if fmt_para is None:
            fmt_para = partiel
        else:
            fmt_para.merge(partiel)

    curseur = QTextCursor(document)
    curseur.beginEditBlock()
    bloc = document.begin()
    while bloc.isValid():
        if lire_role(bloc.blockFormat()) == "paragraphe":
            QTextCursor(bloc).mergeBlockFormat(fmt_para)
        bloc = bloc.next()
    appliquer_sauts(document, cle)
    curseur.endEditBlock()

    return replace(mise_en_page, **page)


def appliquer_sauts(document, cle):
    """Rôles Titre et Date : nouvelle page ou non, selon le modèle
    (jamais sur le 1er paragraphe, pour ne pas créer une page vide)."""
    if cle not in MODELES:
        raise ValueError(f"Modèle inconnu : {cle}")
    sauts = MODELES[cle][3]
    bloc = document.begin()
    while bloc.isValid():
        role = lire_role(bloc.blockFormat())
        if role in ROLES_SAUT:
            saut = role in sauts and bloc.blockNumber() > 0
            QTextCursor(bloc).mergeBlockFormat(format_paragraphe_partiel("nouvelle_page", saut))
        bloc = bloc.next()

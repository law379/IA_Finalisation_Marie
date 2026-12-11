"""FORME : groupe 3 — Rôle du bloc.

Un rôle (titre, citation…) donne un réglage de départ à un paragraphe entier.
Les barres Police et Paragraphe peuvent ensuite tout changer.
Le rôle reste mémorisé dans le paragraphe pour la sortie (table des matières…).
Le texte n'est jamais modifié.
"""

from PySide6.QtGui import QTextFormat

from app.forme import FormeParagraphe, FormePolice, format_paragraphe, format_qt

PX_PAR_CM = 96 / 2.54
PROPRIETE_ROLE = QTextFormat.Property.UserProperty + 50
ROLE_DEFAUT = "paragraphe"

# clé : (nom affiché, réglages Police, réglages Paragraphe, marge gauche et droite en cm)
ROLES = {
    "paragraphe": ("Paragraphe", {}, {}, 0.0),
    "titre": (
        "Titre",
        {"taille": 20, "gras": True},
        {"alignement": "centre", "espace_avant": 24, "espace_apres": 12},
        0.0,
    ),
    "sous_titre": (
        "Sous-titre",
        {"taille": 15, "gras": True},
        {"espace_avant": 18, "espace_apres": 6},
        0.0,
    ),
    "citation": ("Citation", {"italique": True}, {}, 1.0),
    "date": ("Date", {}, {"alignement": "droite", "espace_apres": 12}, 0.0),
    "signature": ("Signature", {}, {"alignement": "droite", "espace_avant": 24}, 0.0),
}


def nom_role(cle):
    return ROLES[cle][0]


def format_bloc_role(cle, reglages=None):
    """Format de paragraphe complet d'un rôle (remplace l'ancien).

    reglages : réglages des rôles d'un profil (voir `app/profils.py`), sinon ceux de départ.
    """
    if cle not in ROLES:
        raise ValueError(f"Rôle inconnu : {cle}")
    if reglages is not None:
        para, marge = reglages[cle]["paragraphe"], reglages[cle]["marge"]
    else:
        _, _, para, marge = ROLES[cle]
    f = format_paragraphe(FormeParagraphe(**para))
    f.setLeftMargin(marge * PX_PAR_CM)
    f.setRightMargin(marge * PX_PAR_CM)
    f.setProperty(PROPRIETE_ROLE, cle)
    return f


def format_texte_role(cle, police_defaut, reglages=None):
    """Format de police complet d'un rôle (remplace l'ancien).

    reglages : réglages des rôles d'un profil ; une police vide = police par défaut de l'app.
    """
    if cle not in ROLES:
        raise ValueError(f"Rôle inconnu : {cle}")
    if reglages is not None:
        police = dict(reglages[cle]["police"])
        police["police"] = police["police"] or police_defaut
        return format_qt(FormePolice(**police))
    _, police, _, _ = ROLES[cle]
    return format_qt(FormePolice(police=police_defaut, **police))


def lire_role(fmt):
    """Rôle mémorisé dans un format de paragraphe."""
    if fmt.hasProperty(PROPRIETE_ROLE):
        return fmt.property(PROPRIETE_ROLE)
    return ROLE_DEFAUT

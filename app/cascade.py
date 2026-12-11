"""FORME : styles en cascade.

Un Titre peut porter une « cascade » : une police et une taille.
Tout paragraphe de rôle « Paragraphe » placé sous ce Titre (jusqu'au Titre suivant)
prend automatiquement cette police et cette taille. Gras, italique, souligné,
barré et réglages de paragraphe ne changent pas. Les Sous-titres ne coupent pas
la cascade. Le texte avant le 1er Titre ne change pas.

Tout est gardé dans les paragraphes eux-mêmes (propriétés Qt) : le fichier .msb
et Annuler / Rétablir les retrouvent sans rien de plus.
Le texte de Marie n'est jamais modifié.
"""

from PySide6.QtGui import QFont, QTextCursor, QTextFormat
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFontComboBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from app.champs import ChampEntier
from app.forme import TAILLE_DEFAUT, TAILLE_MAX, TAILLE_MIN, format_partiel
from app.roles import lire_role

ROLE_TITRE = "titre"
ROLE_CIBLE = "paragraphe"
# Sur un Titre : la cascade réglée. Sur un Paragraphe : la cascade reçue.
PROPRIETE_POLICE = QTextFormat.Property.UserProperty + 60
PROPRIETE_TAILLE = QTextFormat.Property.UserProperty + 61
PROPRIETE_RECUE = QTextFormat.Property.UserProperty + 62


class ErreurCascade(Exception):
    """Réglage de cascade impossible (message clair pour l'utilisateur)."""


def _verifier(police, taille):
    if not isinstance(police, str) or not police.strip():
        raise ErreurCascade("Choisissez une police pour la cascade.")
    if not isinstance(taille, int) or isinstance(taille, bool) or not TAILLE_MIN <= taille <= TAILLE_MAX:
        raise ErreurCascade(f"Taille de cascade invalide : {taille} (de {TAILLE_MIN} à {TAILLE_MAX}).")


def lire_cascade(bloc):
    """(police, taille) portée par un Titre, ou None."""
    fmt = bloc.blockFormat()
    if lire_role(fmt) != ROLE_TITRE or not fmt.hasProperty(PROPRIETE_POLICE):
        return None
    return fmt.property(PROPRIETE_POLICE), int(fmt.property(PROPRIETE_TAILLE))


def _recue(bloc):
    fmt = bloc.blockFormat()
    if not fmt.hasProperty(PROPRIETE_RECUE):
        return None
    police, _, taille = fmt.property(PROPRIETE_RECUE).rpartition("|")
    return police, int(taille)


def titres(document):
    """Tous les paragraphes de rôle Titre, dans l'ordre."""
    resultat = []
    bloc = document.begin()
    while bloc.isValid():
        if lire_role(bloc.blockFormat()) == ROLE_TITRE:
            resultat.append(bloc)
        bloc = bloc.next()
    return resultat


def _poser(bloc, cascade):
    """Pose (ou enlève si None) la cascade sur un Titre."""
    fmt = bloc.blockFormat()
    if cascade is None:
        fmt.clearProperty(PROPRIETE_POLICE)
        fmt.clearProperty(PROPRIETE_TAILLE)
    else:
        fmt.setProperty(PROPRIETE_POLICE, cascade[0])
        fmt.setProperty(PROPRIETE_TAILLE, cascade[1])
    QTextCursor(bloc).setBlockFormat(fmt)


def regler(blocs_titres, police, taille):
    """Donne la cascade (police, taille) aux Titres donnés."""
    _verifier(police, taille)
    if not blocs_titres:
        raise ErreurCascade("Aucun Titre : donnez d'abord le rôle Titre à un paragraphe.")
    for bloc in blocs_titres:
        if lire_role(bloc.blockFormat()) != ROLE_TITRE:
            raise ErreurCascade("La cascade se règle seulement sur un Titre.")
    for bloc in blocs_titres:
        _poser(bloc, (police, taille))


def enlever(blocs_titres):
    """Enlève la cascade des Titres donnés."""
    if not blocs_titres:
        raise ErreurCascade("Aucun Titre : rien à enlever.")
    for bloc in blocs_titres:
        _poser(bloc, None)


def heriter(bloc):
    """Un nouveau Titre sans cascade prend celle du Titre précédent qui en a une,
    sinon celle du Titre suivant. Le texte qui était en cascade le reste."""
    if lire_role(bloc.blockFormat()) != ROLE_TITRE or lire_cascade(bloc) is not None:
        return
    for voisin in (lambda b: b.previous(), lambda b: b.next()):
        autre = voisin(bloc)
        while autre.isValid():
            cascade = lire_cascade(autre)
            if cascade is not None:
                _poser(bloc, cascade)
                return
            autre = voisin(autre)


def _mettre_police(bloc, police, taille, recue):
    c = QTextCursor(bloc)
    c.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
    fmt = format_partiel("police", police)
    fmt.merge(format_partiel("taille", taille))
    c.mergeCharFormat(fmt)
    c.mergeBlockCharFormat(fmt)
    para = bloc.blockFormat()
    if recue is None:
        para.clearProperty(PROPRIETE_RECUE)
    else:
        para.setProperty(PROPRIETE_RECUE, f"{recue[0]}|{recue[1]}")
    QTextCursor(bloc).setBlockFormat(para)


def cascader(document, police_defaut, taille_defaut=TAILLE_DEFAUT):
    """Met chaque Paragraphe à jour selon le Titre au-dessus.

    - Entre dans une cascade (ou la cascade a changé) : police et taille de la cascade.
    - Sort d'une cascade : police et taille par défaut (celles du profil s'il y en a un).
    - Rien n'a changé : le paragraphe n'est pas touché (un réglage fait à la main reste).
    Renvoie le nombre de paragraphes changés.
    """
    changes = 0
    actuelle = None
    curseur = QTextCursor(document)
    curseur.beginEditBlock()
    bloc = document.begin()
    while bloc.isValid():
        role = lire_role(bloc.blockFormat())
        if role == ROLE_TITRE:
            actuelle = lire_cascade(bloc)
        elif role == ROLE_CIBLE:
            recue = _recue(bloc)
            if actuelle != recue:
                if actuelle is None:
                    _mettre_police(bloc, police_defaut, taille_defaut, None)
                else:
                    _mettre_police(bloc, actuelle[0], actuelle[1], actuelle)
                changes += 1
        elif _recue(bloc) is not None:  # n'est plus un Paragraphe : il ne reçoit plus rien
            para = bloc.blockFormat()
            para.clearProperty(PROPRIETE_RECUE)
            QTextCursor(bloc).setBlockFormat(para)
        bloc = bloc.next()
    curseur.endEditBlock()
    return changes


# ---------- Fenêtre de réglage ----------


class DialogueCascade(QDialog):
    """Choix de la police et de la taille du texte sous les Titres.

    Après exec() : self.choix vaut "appliquer" ou "enlever".
    """

    def __init__(self, parent, police, taille, portee):
        super().__init__(parent)
        self.setWindowTitle("Styles en cascade")
        self.choix = None
        explication = QLabel(
            "Le texte (rôle Paragraphe) sous un Titre prend cette police et cette taille.\n"
            f"S'applique à : {portee}."
        )
        explication.setWordWrap(True)
        self.choix_police = QFontComboBox()
        self.choix_police.setCurrentFont(QFont(police))
        self.choix_taille = ChampEntier(TAILLE_MIN, TAILLE_MAX, " pt", "Taille du texte sous les Titres")
        self.choix_taille.setValue(taille)
        champs = QFormLayout()
        champs.addRow("Police", self.choix_police)
        champs.addRow("Taille", self.choix_taille)

        boutons = QDialogButtonBox()
        appliquer = QPushButton("Appliquer")
        enlever_ = QPushButton("Enlever la cascade")
        boutons.addButton(appliquer, QDialogButtonBox.ButtonRole.AcceptRole)
        boutons.addButton(enlever_, QDialogButtonBox.ButtonRole.DestructiveRole)
        boutons.addButton(QDialogButtonBox.StandardButton.Cancel)
        appliquer.clicked.connect(lambda: self._fin("appliquer"))
        enlever_.clicked.connect(lambda: self._fin("enlever"))
        boutons.rejected.connect(self.reject)

        plan = QVBoxLayout(self)
        plan.addWidget(explication)
        plan.addLayout(champs)
        plan.addWidget(boutons)

    def _fin(self, choix):
        self.choix = choix
        self.accept()

    def valeur(self):
        return self.choix_police.currentFont().family(), self.choix_taille.value()

"""FORME : profils utilisateur (façon de travailler de l'utilisateur).

Un profil contient, sous un nom choisi par l'utilisateur :
1. le texte par défaut (rôle Paragraphe) et chaque rôle : police, taille, gras, italique,
   souligné, barré, alignement, interligne, espaces avant / après, retrait, marges ;
2. la page (format, marges, miroir, numéros, en-tête / pied, table des matières, sortie ODT) ;
3. un modèle (aucun, roman, CV…) : remplit la page et le texte au choix, et met les
   Titres ou les Dates sur une nouvelle page ;
4. des habitudes : dossier d'entrée, dossier de sortie, sortie préférée (PDF ou ODT),
   mode CSS ouvert, cascade sous les Titres.

Un profil est « actif » : il s'applique tout seul à chaque nouveau texte, et un rôle donné
plus tard prend ses réglages. Les profils sont gardés dans un fichier sur le PC de
l'utilisateur (dossier de l'application), jamais dans le dépôt.
Fichier abîmé : ErreurProfil avec un message clair, rien n'est écrasé.
Le texte de Marie n'est jamais modifié.
"""

import copy
import json
import os
from dataclasses import dataclass, field, fields, replace

from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFontComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QMenu,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.cascade import PROPRIETE_RECUE, ROLE_TITRE, cascader, lire_cascade, regler, titres
from app.champs import ChampDecimal, ChampEntier
from app.forme import (
    ALIGNEMENTS,
    ESPACE_MAX,
    INTERLIGNE_MAX,
    INTERLIGNE_MIN,
    INTERLIGNES,
    RETRAIT_COTE_MAX,
    RETRAIT_MAX,
    TAILLE_DEFAUT,
    TAILLE_MAX,
    TAILLE_MIN,
    FormeParagraphe,
    garder_placement,
    lire_forme,
    lire_paragraphe,
)
from app.modeles import MODELES, appliquer_sauts, nom_modele
from app.page import DialogueMiseEnPage, MiseEnPage
from app.projet import ErreurProjet, dict_en_page, page_en_dict
from app.roles import PX_PAR_CM, ROLES, format_bloc_role, format_texte_role, lire_role, nom_role

VERSION_PROFILS = 1
NOM_FICHIER = "profils.json"
NOM_MAX = 60
MARGE_ROLE_MAX = RETRAIT_COTE_MAX  # cm
MODELE_AUCUN = "aucun"
SORTIES = {"pdf": "PDF", "odt": "ODT (LibreOffice)"}
CHAMPS_POLICE = ("police", "taille", "gras", "italique", "souligne", "barre")
CHAMPS_PARA = ("alignement", "interligne", "espace_avant", "espace_apres", "retrait")
NOMS_ALIGNEMENT = {"gauche": "Gauche", "centre": "Centré", "droite": "Droite", "justifie": "Justifié"}


class ErreurProfil(Exception):
    """Profil invalide, fichier des profils illisible ou abîmé (message clair)."""


# ---------- Données ----------

def roles_depart():
    """Réglages de départ de chaque rôle (ceux de l'application). Police vide = police de l'app."""
    roles = {}
    depart = FormeParagraphe()
    for cle, (_, police, para, marge) in ROLES.items():
        p = {"police": "", "taille": TAILLE_DEFAUT, "gras": False, "italique": False, "souligne": False, "barre": False}
        p.update(police)
        q = {c: getattr(depart, c) for c in CHAMPS_PARA}
        q.update(para)
        roles[cle] = {"police": p, "paragraphe": q, "marge": float(marge)}
    return roles


@dataclass
class Profil:
    nom: str
    roles: dict = field(default_factory=roles_depart)
    page: MiseEnPage = field(default_factory=MiseEnPage)
    modele: str = MODELE_AUCUN
    dossier_entree: str = ""
    dossier_sortie: str = ""
    sortie: str = "pdf"
    mode_css: bool = False
    cascade: tuple = None  # (police, taille) ou None

    def copie(self, nom):
        return replace(self, nom=nom, roles=copy.deepcopy(self.roles), page=replace(self.page))

    def texte_defaut(self, police_app):
        """(police, taille) du texte (rôle Paragraphe)."""
        p = self.roles["paragraphe"]["police"]
        return p["police"] or police_app, p["taille"]


def verifier_nom(nom, profils, ancien=None):
    """Nom propre (sans espaces autour), non vide, pas déjà pris. Renvoie le nom."""
    if not isinstance(nom, str) or not nom.strip():
        raise ErreurProfil("Donnez un nom au profil.")
    nom = nom.strip()
    if len(nom) > NOM_MAX:
        raise ErreurProfil(f"Nom trop long ({len(nom)} caractères, {NOM_MAX} au plus).")
    for p in profils:
        if p.nom.casefold() == nom.casefold() and p.nom != ancien:
            raise ErreurProfil(f"Un profil s'appelle déjà « {p.nom} ».")
    return nom


def remplir_avec_modele(profil, cle):
    """Met dans le profil la page et le texte (rôle Paragraphe) du modèle. Le reste ne change pas."""
    if cle == MODELE_AUCUN:
        profil.modele = MODELE_AUCUN
        return
    if cle not in MODELES:
        raise ErreurProfil(f"Modèle inconnu : {cle}")
    _, page, para, _ = MODELES[cle]
    profil.modele = cle
    profil.page = replace(profil.page, **page)
    profil.roles["paragraphe"]["paragraphe"].update(para)


# ---------- Profil <-> dictionnaire (fichier) ----------

def _type(valeur, attendu, ou):
    if attendu is float:
        ok = isinstance(valeur, (int, float)) and not isinstance(valeur, bool)
    elif attendu is int:
        ok = isinstance(valeur, int) and not isinstance(valeur, bool)
    else:
        ok = isinstance(valeur, attendu)
    if not ok:
        raise ErreurProfil(f"Valeur invalide : {ou}.")
    return float(valeur) if attendu is float else valeur


def _borne(valeur, mini, maxi, ou):
    if not mini <= valeur <= maxi:
        raise ErreurProfil(f"Valeur hors limites : {ou} ({valeur}, de {mini} à {maxi}).")
    return valeur


def _cles(dico, attendues, ou):
    if not isinstance(dico, dict):
        raise ErreurProfil(f"Réglages abîmés : {ou}.")
    if set(dico) != set(attendues):
        manque = sorted(set(attendues) - set(dico))
        trop = sorted(set(dico) - set(attendues))
        raise ErreurProfil(f"Réglages différents ({ou}) : manque {manque}, en trop {trop}.")


def verifier_roles(roles, ou="rôles"):
    """Contrôle complet des réglages des rôles. Renvoie une copie propre."""
    _cles(roles, ROLES, ou)
    propre = {}
    for cle in ROLES:
        r = roles[cle]
        ici = f"{ou}, {nom_role(cle)}"
        _cles(r, ("police", "paragraphe", "marge"), ici)
        _cles(r["police"], CHAMPS_POLICE, ici + ", police")
        _cles(r["paragraphe"], CHAMPS_PARA, ici + ", paragraphe")
        p, q = r["police"], r["paragraphe"]
        police = {
            "police": _type(p["police"], str, ici + " : police"),
            "taille": _borne(_type(p["taille"], int, ici + " : taille"), TAILLE_MIN, TAILLE_MAX, ici + " : taille"),
        }
        for c in ("gras", "italique", "souligne", "barre"):
            police[c] = _type(p[c], bool, f"{ici} : {c}")
        alignement = _type(q["alignement"], str, ici + " : alignement")
        if alignement not in ALIGNEMENTS:
            raise ErreurProfil(f"Valeur invalide : {ici} : alignement « {alignement} ».")
        para = {
            "alignement": alignement,
            "interligne": _borne(_type(q["interligne"], float, ici + " : interligne"),
                                 INTERLIGNE_MIN, INTERLIGNE_MAX, ici + " : interligne"),
            "espace_avant": _borne(_type(q["espace_avant"], int, ici + " : espace avant"), 0, ESPACE_MAX, ici + " : espace avant"),
            "espace_apres": _borne(_type(q["espace_apres"], int, ici + " : espace après"), 0, ESPACE_MAX, ici + " : espace après"),
            "retrait": _borne(_type(q["retrait"], float, ici + " : retrait"), 0, RETRAIT_MAX, ici + " : retrait"),
        }
        marge = _borne(_type(r["marge"], float, ici + " : marge"), 0, MARGE_ROLE_MAX, ici + " : marge")
        propre[cle] = {"police": police, "paragraphe": para, "marge": marge}
    return propre


def profil_en_dict(profil):
    return {
        "nom": profil.nom,
        "roles": copy.deepcopy(profil.roles),
        "page": page_en_dict(profil.page),
        "modele": profil.modele,
        "dossier_entree": profil.dossier_entree,
        "dossier_sortie": profil.dossier_sortie,
        "sortie": profil.sortie,
        "mode_css": profil.mode_css,
        "cascade": None if profil.cascade is None else {"police": profil.cascade[0], "taille": profil.cascade[1]},
    }


def dict_en_profil(dico):
    _cles(dico, [f.name for f in fields(Profil)], "profil")
    nom = dico["nom"]
    if not isinstance(nom, str) or not nom.strip() or nom != nom.strip() or len(nom) > NOM_MAX:
        raise ErreurProfil(f"Nom de profil invalide : {nom!r}.")
    ou = f"profil « {nom} »"
    try:
        page = dict_en_page(dico["page"])
    except ErreurProjet as e:
        raise ErreurProfil(f"{ou} : {e}") from e
    modele = _type(dico["modele"], str, ou + " : modèle")
    if modele != MODELE_AUCUN and modele not in MODELES:
        raise ErreurProfil(f"{ou} : modèle inconnu « {modele} ».")
    sortie = _type(dico["sortie"], str, ou + " : sortie")
    if sortie not in SORTIES:
        raise ErreurProfil(f"{ou} : sortie inconnue « {sortie} ».")
    cascade = dico["cascade"]
    if cascade is not None:
        _cles(cascade, ("police", "taille"), ou + ", cascade")
        police = _type(cascade["police"], str, ou + " : police de la cascade")
        if not police.strip():
            raise ErreurProfil(f"{ou} : police de la cascade vide.")
        taille = _borne(_type(cascade["taille"], int, ou + " : taille de la cascade"), TAILLE_MIN, TAILLE_MAX,
                        ou + " : taille de la cascade")
        cascade = (police, taille)
    return Profil(
        nom=nom,
        roles=verifier_roles(dico["roles"], ou),
        page=page,
        modele=modele,
        dossier_entree=_type(dico["dossier_entree"], str, ou + " : dossier d'entrée"),
        dossier_sortie=_type(dico["dossier_sortie"], str, ou + " : dossier de sortie"),
        sortie=sortie,
        mode_css=_type(dico["mode_css"], bool, ou + " : mode CSS"),
        cascade=cascade,
    )


# ---------- Fichier des profils ----------

def fichier_profils():
    """Chemin du fichier des profils, dans le dossier de l'application sur ce PC."""
    dossier = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    if not dossier:
        raise ErreurProfil("Dossier de l'application introuvable : les profils ne peuvent pas être gardés.")
    return os.path.join(dossier, NOM_FICHIER)


def lire_profils(chemin):
    """Renvoie (profils, nom du profil actif ou None). Pas de fichier : aucun profil."""
    if not os.path.exists(chemin):
        return [], None
    try:
        with open(chemin, encoding="utf-8") as f:
            donnees = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ErreurProfil(f"Fichier des profils illisible ({e}).\n{chemin}") from e
    try:
        _cles(donnees, ("format_profils", "actif", "profils"), "fichier des profils")
        if donnees["format_profils"] != VERSION_PROFILS:
            raise ErreurProfil(f"Version du fichier des profils inconnue : {donnees['format_profils']!r}.")
        if not isinstance(donnees["profils"], list):
            raise ErreurProfil("Liste des profils abîmée.")
        profils = []
        for d in donnees["profils"]:
            p = dict_en_profil(d)
            verifier_nom(p.nom, profils)
            profils.append(p)
        actif = donnees["actif"]
        if actif is not None and actif not in [p.nom for p in profils]:
            raise ErreurProfil(f"Profil actif introuvable : {actif!r}.")
    except ErreurProfil as e:
        raise ErreurProfil(f"{e}\n{chemin}") from e
    return profils, actif


def ecrire_profils(chemin, profils, actif):
    """Écrit le fichier. Il n'est remplacé que si tout a réussi."""
    if actif is not None and actif not in [p.nom for p in profils]:
        raise ErreurProfil(f"Profil actif introuvable : {actif!r}.")
    donnees = {"format_profils": VERSION_PROFILS, "actif": actif, "profils": [profil_en_dict(p) for p in profils]}
    provisoire = chemin + ".enregistrement"
    try:
        os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
        with open(provisoire, "w", encoding="utf-8", newline="\n") as f:
            json.dump(donnees, f, ensure_ascii=False, indent=1)
        os.replace(provisoire, chemin)
    except OSError as e:
        raise ErreurProfil(f"Profils non enregistrés : {e}") from e
    finally:
        if os.path.exists(provisoire):
            os.remove(provisoire)


# ---------- Document <-> profil ----------

def _premier_format(bloc):
    it = bloc.begin()
    while not it.atEnd():
        morceau = it.fragment()
        if morceau.isValid():
            return morceau.charFormat()
        it += 1
    return bloc.charFormat()


def profil_du_travail(nom, document, mise_en_page, police_app, base=None):
    """Nouveau profil avec les réglages du travail affiché.

    Pour chaque rôle : le 1er paragraphe qui l'a (un Paragraphe en cascade est sauté :
    sa police vient du Titre). Rôle absent du texte : réglage de `base`, sinon de départ.
    Cascade : celle du 1er Titre qui en a une.
    """
    roles = copy.deepcopy(base.roles) if base is not None else roles_depart()
    vus = set()
    cascade = None
    bloc = document.begin()
    while bloc.isValid():
        fmt = bloc.blockFormat()
        role = lire_role(fmt)
        if role == ROLE_TITRE and cascade is None:
            cascade = lire_cascade(bloc)
        if role in ROLES and role not in vus and not fmt.hasProperty(PROPRIETE_RECUE):
            vus.add(role)
            forme = lire_forme(_premier_format(bloc), police_app)
            para = lire_paragraphe(fmt)
            roles[role] = {
                "police": {c: getattr(forme, c) for c in CHAMPS_POLICE},
                "paragraphe": {c: getattr(para, c) for c in CHAMPS_PARA},
                "marge": round(fmt.leftMargin() / PX_PAR_CM, 2),
            }
            roles[role]["police"]["taille"] = min(max(roles[role]["police"]["taille"], TAILLE_MIN), TAILLE_MAX)
        bloc = bloc.next()
    profil = base.copie(nom) if base is not None else Profil(nom=nom)
    profil.roles = verifier_roles(roles)
    profil.page = replace(mise_en_page)
    profil.cascade = cascade
    return profil


def appliquer_profil(document, profil, police_app):
    """Met les réglages du profil sur tout le document. Renvoie la nouvelle MiseEnPage.

    Chaque paragraphe reprend les réglages de son rôle (les réglages faits à la main
    sont remplacés ; Annuler les remet). Gardés : listes, nouvelle page, cascade des Titres.
    Puis modèle (nouvelle page des Titres / Dates) et cascade du profil.
    Le texte n'est jamais touché.
    """
    curseur = QTextCursor(document)
    curseur.beginEditBlock()
    bloc = document.begin()
    while bloc.isValid():
        ancien = bloc.blockFormat()
        role = lire_role(ancien)
        if role not in ROLES:
            raise ErreurProfil(f"Rôle inconnu dans le texte : {role}")
        # garde le saut de page, les lignes vides et la position sur la page
        fmt = garder_placement(ancien, format_bloc_role(role, profil.roles))
        cascade = lire_cascade(bloc)
        liste = bloc.textList()
        if liste is not None:
            fmt.setObjectIndex(liste.objectIndex())
        c = QTextCursor(bloc)
        c.setBlockFormat(fmt)
        texte = format_texte_role(role, police_app, profil.roles)
        c.setBlockCharFormat(texte)
        c.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        c.setCharFormat(texte)
        if cascade is not None:
            regler([bloc], *cascade)
        bloc = bloc.next()
    if profil.modele != MODELE_AUCUN:
        appliquer_sauts(document, profil.modele)
    if profil.cascade is not None and titres(document):
        regler(titres(document), *profil.cascade)
    cascader(document, *profil.texte_defaut(police_app))
    curseur.endEditBlock()
    return replace(profil.page)


# ---------- Fenêtres ----------

class DialogueProfil(QDialog):
    """Modifier un profil : nom, texte et rôles, page, modèle, habitudes."""

    def __init__(self, parent, profil, autres, police_app):
        super().__init__(parent)
        self.setWindowTitle(f"Profil « {profil.nom} »")
        self.profil = profil.copie(profil.nom)
        self.autres = autres
        self.police_app = police_app
        self.role = None

        self.champ_nom = QLineEdit(profil.nom)
        self.champ_nom.setMaxLength(NOM_MAX)
        haut = QFormLayout()
        haut.addRow("Nom du profil", self.champ_nom)

        onglets = QTabWidget()
        onglets.addTab(self._onglet_roles(), "Texte et rôles")
        onglets.addTab(self._onglet_page(), "Page")
        onglets.addTab(self._onglet_modele(), "Modèle")
        onglets.addTab(self._onglet_habitudes(), "Habitudes")

        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
        boutons.accepted.connect(self.valider)
        boutons.rejected.connect(self.reject)

        plan = QVBoxLayout(self)
        plan.addLayout(haut)
        plan.addWidget(onglets)
        plan.addWidget(boutons)
        self.montrer_role(self.choix_role.currentData())

    # --- Texte et rôles ---
    def _onglet_roles(self):
        self.choix_role = QComboBox()
        for cle in ROLES:
            nom = nom_role(cle) + (" (texte par défaut)" if cle == "paragraphe" else "")
            self.choix_role.addItem(nom, cle)
        self.choix_role.currentIndexChanged.connect(lambda i: self.montrer_role(self.choix_role.itemData(i)))

        self.choix_police = QFontComboBox()
        self.choix_taille = ChampEntier(TAILLE_MIN, TAILLE_MAX, " pt", "Taille")
        self.cases = {}
        styles = QHBoxLayout()
        for c, nom in (("gras", "Gras"), ("italique", "Italique"), ("souligne", "Souligné"), ("barre", "Barré")):
            self.cases[c] = QCheckBox(nom)
            styles.addWidget(self.cases[c])
        self.choix_alignement = QComboBox()
        for c, nom in NOMS_ALIGNEMENT.items():
            self.choix_alignement.addItem(nom, c)
        self.choix_interligne = ChampDecimal(INTERLIGNE_MIN, INTERLIGNE_MAX, 0.05, 2, "", "Interligne (1 = simple)")
        rapides = QToolButton()
        rapides.setText("▾")
        rapides.setToolTip("Valeurs courantes")
        rapides.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(rapides)
        for valeur in INTERLIGNES:
            menu.addAction(f"{valeur:g}".replace(".", ","), lambda v=valeur: self.choix_interligne.setValue(v))
        rapides.setMenu(menu)
        interligne = QHBoxLayout()
        interligne.addWidget(self.choix_interligne)
        interligne.addWidget(rapides)
        self.choix_avant = ChampEntier(0, ESPACE_MAX, " pt", "Espace avant le paragraphe")
        self.choix_apres = ChampEntier(0, ESPACE_MAX, " pt", "Espace après le paragraphe")
        self.choix_retrait = ChampDecimal(0, RETRAIT_MAX, 0.1, 2, " cm", "Retrait de la première ligne")
        self.choix_marge = ChampDecimal(0, MARGE_ROLE_MAX, 0.1, 2, " cm", "Marges gauche et droite du paragraphe")

        f = QFormLayout()
        f.addRow("Rôle", self.choix_role)
        f.addRow("Police", self.choix_police)
        f.addRow("Taille", self.choix_taille)
        f.addRow("Style", styles)
        f.addRow("Alignement", self.choix_alignement)
        f.addRow("Interligne", interligne)
        f.addRow("Espace avant", self.choix_avant)
        f.addRow("Espace après", self.choix_apres)
        f.addRow("Retrait 1re ligne", self.choix_retrait)
        f.addRow("Marges gauche et droite", self.choix_marge)
        page = QWidget()
        page.setLayout(f)
        return page

    def garder_role(self):
        """Met les champs affichés dans le rôle en cours."""
        if self.role is None:
            return
        r = self.profil.roles[self.role]
        r["police"] = {
            "police": self.choix_police.currentFont().family(),
            "taille": self.choix_taille.value(),
            **{c: case.isChecked() for c, case in self.cases.items()},
        }
        r["paragraphe"] = {
            "alignement": self.choix_alignement.currentData(),
            "interligne": round(self.choix_interligne.value(), 2),
            "espace_avant": self.choix_avant.value(),
            "espace_apres": self.choix_apres.value(),
            "retrait": round(self.choix_retrait.value(), 2),
        }
        r["marge"] = round(self.choix_marge.value(), 2)

    def montrer_role(self, cle):
        self.garder_role()
        self.role = cle
        r = self.profil.roles[cle]
        p, q = r["police"], r["paragraphe"]
        self.choix_police.setCurrentFont(QFont(p["police"] or self.police_app))
        self.choix_taille.setValue(p["taille"])
        for c, case in self.cases.items():
            case.setChecked(p[c])
        self.choix_alignement.setCurrentIndex(self.choix_alignement.findData(q["alignement"]))
        self.choix_interligne.setValue(q["interligne"])
        self.choix_avant.setValue(q["espace_avant"])
        self.choix_apres.setValue(q["espace_apres"])
        self.choix_retrait.setValue(q["retrait"])
        self.choix_marge.setValue(r["marge"])

    # --- Page ---
    def _onglet_page(self):
        self.resume_page = QLabel(self.profil.page.resume())
        self.resume_page.setWordWrap(True)
        bouton = QPushButton("Régler la page…")
        bouton.clicked.connect(self.regler_page)
        plan = QVBoxLayout()
        plan.addWidget(self.resume_page)
        plan.addWidget(bouton)
        plan.addStretch()
        page = QWidget()
        page.setLayout(plan)
        return page

    def regler_page(self):
        dialogue = DialogueMiseEnPage(self, self.profil.page)
        if dialogue.exec():
            self.profil.page = dialogue.valeur()
            self.resume_page.setText(self.profil.page.resume())

    # --- Modèle ---
    def _onglet_modele(self):
        self.choix_modele = QComboBox()
        self.choix_modele.addItem("Aucun", MODELE_AUCUN)
        for cle in MODELES:
            self.choix_modele.addItem(nom_modele(cle), cle)
        self.choix_modele.setCurrentIndex(self.choix_modele.findData(self.profil.modele))
        self.choix_modele.activated.connect(lambda i: self.choisir_modele(self.choix_modele.itemData(i)))
        explication = QLabel(
            "Choisir un modèle remplit la page et le texte (rôle Paragraphe) avec ses réglages. "
            "Vous pouvez ensuite tout changer dans les autres onglets.\n"
            "Le modèle met aussi les Titres (roman) ou les Dates (journal) sur une nouvelle page."
        )
        explication.setWordWrap(True)
        f = QFormLayout()
        f.addRow("Modèle", self.choix_modele)
        f.addRow(explication)
        page = QWidget()
        page.setLayout(f)
        return page

    def choisir_modele(self, cle):
        self.garder_role()
        remplir_avec_modele(self.profil, cle)
        self.resume_page.setText(self.profil.page.resume())
        role, self.role = self.role, None
        self.montrer_role(role)

    # --- Habitudes ---
    def _ligne_dossier(self, valeur, titre):
        champ = QLineEdit(valeur)
        champ.setReadOnly(True)
        champ.setPlaceholderText("Aucun")
        choisir = QPushButton("Choisir…")
        effacer = QPushButton("Effacer")

        def _choisir():
            dossier = QFileDialog.getExistingDirectory(self, titre, champ.text())
            if dossier:
                champ.setText(dossier)

        choisir.clicked.connect(_choisir)
        effacer.clicked.connect(champ.clear)
        ligne = QHBoxLayout()
        ligne.addWidget(champ)
        ligne.addWidget(choisir)
        ligne.addWidget(effacer)
        return champ, ligne

    def _onglet_habitudes(self):
        p = self.profil
        self.champ_entree, ligne_entree = self._ligne_dossier(p.dossier_entree, "Dossier d'entrée du profil")
        self.champ_sortie, ligne_sortie = self._ligne_dossier(p.dossier_sortie, "Dossier de sortie du profil")
        self.choix_sortie = QComboBox()
        for c, nom in SORTIES.items():
            self.choix_sortie.addItem(nom, c)
        self.choix_sortie.setCurrentIndex(self.choix_sortie.findData(p.sortie))
        self.case_css = QCheckBox("Ouvrir le mode CSS avec chaque nouveau texte")
        self.case_css.setChecked(p.mode_css)

        self.cadre_cascade = QGroupBox("Cascade sous les Titres")
        self.cadre_cascade.setCheckable(True)
        self.cadre_cascade.setChecked(p.cascade is not None)
        police, taille = p.cascade or p.texte_defaut(self.police_app)
        self.cascade_police = QFontComboBox()
        self.cascade_police.setCurrentFont(QFont(police))
        self.cascade_taille = ChampEntier(TAILLE_MIN, TAILLE_MAX, " pt", "Taille du texte sous les Titres")
        self.cascade_taille.setValue(taille)
        fc = QFormLayout(self.cadre_cascade)
        fc.addRow("Police", self.cascade_police)
        fc.addRow("Taille", self.cascade_taille)

        f = QFormLayout()
        f.addRow("Dossier d'entrée", ligne_entree)
        f.addRow("Dossier de sortie", ligne_sortie)
        f.addRow("Sortie préférée", self.choix_sortie)
        f.addRow(self.case_css)
        f.addRow(self.cadre_cascade)
        page = QWidget()
        page.setLayout(f)
        return page

    # --- Fin ---
    def valeur(self):
        """Profil tel qu'il est réglé dans la fenêtre (ErreurProfil si invalide)."""
        self.garder_role()
        p = self.profil
        p.nom = verifier_nom(self.champ_nom.text(), self.autres)
        p.roles = verifier_roles(p.roles)
        p.dossier_entree = self.champ_entree.text()
        p.dossier_sortie = self.champ_sortie.text()
        p.sortie = self.choix_sortie.currentData()
        p.mode_css = self.case_css.isChecked()
        p.cascade = (
            (self.cascade_police.currentFont().family(), self.cascade_taille.value())
            if self.cadre_cascade.isChecked() else None
        )
        return p.copie(p.nom)

    def valider(self):
        try:
            self.valeur()
        except ErreurProfil as e:
            QMessageBox.warning(self, "Profil invalide", str(e))
            return
        self.accept()


class DialogueProfils(QDialog):
    """Liste des profils : créer, modifier, copier, renommer, supprimer, choisir le profil actif.

    Travaille sur une copie : rien ne change si l'utilisateur annule.
    `du_travail(nom)` : crée un profil depuis le travail affiché (None si aucun texte).
    """

    def __init__(self, parent, profils, actif, police_app, du_travail=None):
        super().__init__(parent)
        self.setWindowTitle("Profils")
        self.profils = [p.copie(p.nom) for p in profils]
        self.actif = actif
        self.police_app = police_app
        self.du_travail = du_travail

        explication = QLabel(
            "Un profil garde votre façon de travailler : texte, rôles, page, modèle, habitudes.\n"
            "Le profil actif s'applique tout seul à chaque nouveau texte."
        )
        explication.setWordWrap(True)
        self.liste = QListWidget()
        self.liste.itemDoubleClicked.connect(lambda _: self.modifier())

        self.boutons = {}
        colonne = QVBoxLayout()
        for cle, texte in (
            ("nouveau", "Nouveau…"),
            ("travail", "Depuis le travail en cours…"),
            ("modifier", "Modifier…"),
            ("copier", "Copier…"),
            ("renommer", "Renommer…"),
            ("supprimer", "Supprimer"),
            ("rendre_actif", "Rendre actif"),
            ("aucun_actif", "Aucun profil actif"),
        ):
            bouton = QPushButton(texte)
            bouton.clicked.connect(getattr(self, cle))
            colonne.addWidget(bouton)
            self.boutons[cle] = bouton
        colonne.addStretch()
        self.boutons["travail"].setEnabled(du_travail is not None)

        milieu = QHBoxLayout()
        milieu.addWidget(self.liste)
        milieu.addLayout(colonne)

        fin = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        fin.button(QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
        fin.accepted.connect(self.accept)
        fin.rejected.connect(self.reject)

        plan = QVBoxLayout(self)
        plan.addWidget(explication)
        plan.addLayout(milieu)
        plan.addWidget(fin)
        self.resize(560, 380)
        self.remplir()

    def remplir(self, choisi=None):
        self.liste.clear()
        for p in self.profils:
            self.liste.addItem(p.nom + ("   (actif)" if p.nom == self.actif else ""))
        noms = [p.nom for p in self.profils]
        if choisi in noms:
            self.liste.setCurrentRow(noms.index(choisi))
        elif noms:
            self.liste.setCurrentRow(0)

    def choisi(self):
        i = self.liste.currentRow()
        if not 0 <= i < len(self.profils):
            QMessageBox.information(self, "Profils", "Choisissez d'abord un profil dans la liste.")
            return None
        return self.profils[i]

    def demander_nom(self, titre, depart="", ancien=None):
        nom, ok = QInputDialog.getText(self, titre, "Nom du profil :", text=depart)
        if not ok:
            return None
        try:
            return verifier_nom(nom, self.profils, ancien)
        except ErreurProfil as e:
            QMessageBox.warning(self, titre, str(e))
            return None

    def ajouter(self, profil):
        self.profils.append(profil)
        if self.actif is None:
            self.actif = profil.nom
        self.remplir(profil.nom)

    def nouveau(self):
        nom = self.demander_nom("Nouveau profil")
        if nom is not None:
            self.ajouter(Profil(nom=nom))
            self.modifier()

    def travail(self):
        if self.du_travail is None:
            return
        nom = self.demander_nom("Profil depuis le travail en cours")
        if nom is not None:
            self.ajouter(self.du_travail(nom))

    def modifier(self):
        p = self.choisi()
        if p is None:
            return
        autres = [q for q in self.profils if q is not p]
        dialogue = DialogueProfil(self, p, autres, self.police_app)
        if dialogue.exec():
            nouveau = dialogue.valeur()
            if self.actif == p.nom:
                self.actif = nouveau.nom
            self.profils[self.profils.index(p)] = nouveau
            self.remplir(nouveau.nom)

    def copier(self):
        p = self.choisi()
        if p is None:
            return
        nom = self.demander_nom("Copier le profil", f"{p.nom} (copie)")
        if nom is not None:
            self.profils.append(p.copie(nom))
            self.remplir(nom)

    def renommer(self):
        p = self.choisi()
        if p is None:
            return
        nom = self.demander_nom("Renommer le profil", p.nom, ancien=p.nom)
        if nom is not None:
            if self.actif == p.nom:
                self.actif = nom
            p.nom = nom
            self.remplir(nom)

    def supprimer(self):
        p = self.choisi()
        if p is None:
            return
        reponse = QMessageBox.question(self, "Supprimer", f"Supprimer le profil « {p.nom} » ?")
        if reponse != QMessageBox.StandardButton.Yes:
            return
        self.profils.remove(p)
        if self.actif == p.nom:
            self.actif = None
        self.remplir()

    def rendre_actif(self):
        p = self.choisi()
        if p is not None:
            self.actif = p.nom
            self.remplir(p.nom)

    def aucun_actif(self):
        self.actif = None
        self.remplir()

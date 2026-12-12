"""FORME : mode CSS.

Le CSS montre les réglages actuels et permet de les changer, comme les menus :
- une règle par rôle (titre, sous_titre, paragraphe, citation, date, signature) ;
- une règle @page (format, orientation, marges).

Les deux sens marchent :
- `vers_css` : document + mise en page -> texte CSS ;
- `lire_css` puis `appliquer` : texte CSS -> mêmes réglages que les barres Police et Paragraphe.

Une valeur qui n'est pas la même partout dans un rôle est écrite en commentaire (« varie »).
Seules les valeurs qui changent vraiment sont appliquées.
Une erreur (propriété inconnue, valeur fausse) est signalée avec sa ligne et rien n'est appliqué.
Le texte de Marie n'est jamais modifié.
"""

import re
from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase, QTextCursor
from PySide6.QtWidgets import QDockWidget, QHBoxLayout, QLabel, QPlainTextEdit, QToolButton, QVBoxLayout, QWidget

from app.forme import (
    ESPACE_MAX,
    INTERLIGNE_MAX,
    INTERLIGNE_MIN,
    LIGNES_MAX,
    POSITIONS,
    RETRAIT_COTE_MAX,
    RETRAIT_MAX,
    TAILLE_MAX,
    TAILLE_MIN,
    format_paragraphe_partiel,
    format_partiel,
    lire_forme,
    lire_paragraphe,
)
from app.page import FORMATS, MARGE_MAX
from app.roles import PX_PAR_CM, ROLES, lire_role

MARGE_ROLE_MAX = RETRAIT_COTE_MAX  # cm, retraits gauche et droite d'un paragraphe (Citation : 1 cm)

ALIGNEMENTS_CSS = {"gauche": "left", "centre": "center", "droite": "right", "justifie": "justify"}
POSITIONS_CSS = {"aucune": "none", "haut": "top", "centre": "center", "bas": "bottom"}
assert set(POSITIONS_CSS) == set(POSITIONS), "Chaque position sur la page doit avoir son nom CSS."
FORMATS_CSS = {"A4": "A4", "A5": "A5", "Lettre US": "letter", "Livre (13 × 20 cm)": "13cm 20cm"}
assert set(FORMATS_CSS) == set(FORMATS), "Chaque format de page doit avoir son nom CSS."

# propriété CSS -> (nature, champs de l'application)
PROPRIETES = {
    "font-family": ("police", ("police",)),
    "font-size": ("police", ("taille",)),
    "font-weight": ("police", ("gras",)),
    "font-style": ("police", ("italique",)),
    "text-decoration": ("police", ("souligne", "barre")),
    "text-align": ("paragraphe", ("alignement",)),
    "line-height": ("paragraphe", ("interligne",)),
    "margin-top": ("paragraphe", ("espace_avant",)),
    "margin-bottom": ("paragraphe", ("espace_apres",)),
    "text-indent": ("paragraphe", ("retrait",)),
    "break-before": ("paragraphe", ("nouvelle_page",)),
    "margin-left": ("marge", ("gauche",)),
    "margin-right": ("marge", ("droite",)),
    "--lignes-avant": ("paragraphe", ("lignes_avant",)),
    "--lignes-apres": ("paragraphe", ("lignes_apres",)),
    "--position": ("paragraphe", ("position",)),
}
PROPRIETES_PAGE = ("size", "margin", "margin-top", "margin-right", "margin-bottom", "margin-left")

ENTETE = (
    "/* Mode CSS — Finalisation Marie\n"
    "   Rôles : titre, sous_titre, paragraphe,\n"
    "           citation, date, signature.\n"
    "   @page : A4, A5, letter ou 13cm 20cm,\n"
    "           portrait ou landscape ; marges en cm.\n"
    "   En pt : font-size, margin-top, margin-bottom.\n"
    "   En cm : text-indent, margin-left, margin-right.\n"
    "   Lignes vides : --lignes-avant, --lignes-apres\n"
    "           (nombre entier, aucun caractère ajouté).\n"
    "   --position : none, top, center ou bottom\n"
    "           (seul sur sa page, en haut, au centre, en bas).\n"
    "   « Appliquer » change tous les paragraphes\n"
    "   du rôle. Le texte de Marie ne change jamais. */\n"
)


class ErreurCss(Exception):
    """CSS impossible à appliquer (message clair, avec la ligne)."""


# ---------- Valeurs : application <-> CSS ----------

def _nombre(n):
    return f"{n:g}"


def _police_css(nom):
    return f'"{nom}"' if re.search(r"[^A-Za-z0-9_-]", nom) else nom


def valeur_css(propriete, valeurs):
    """Texte CSS d'une propriété, à partir des valeurs de l'application (tuple, dans l'ordre des champs)."""
    if propriete == "font-family":
        return _police_css(valeurs[0])
    if propriete == "font-size":
        return f"{_nombre(valeurs[0])}pt"
    if propriete == "font-weight":
        return "bold" if valeurs[0] else "normal"
    if propriete == "font-style":
        return "italic" if valeurs[0] else "normal"
    if propriete == "text-decoration":
        mots = [m for m, actif in zip(("underline", "line-through"), valeurs) if actif]
        return " ".join(mots) or "none"
    if propriete == "text-align":
        return ALIGNEMENTS_CSS[valeurs[0]]
    if propriete == "line-height":
        return _nombre(valeurs[0])
    if propriete in ("margin-top", "margin-bottom"):
        return f"{_nombre(valeurs[0])}pt"
    if propriete in ("text-indent", "margin-left", "margin-right"):
        return f"{_nombre(valeurs[0])}cm"
    if propriete == "break-before":
        return "page" if valeurs[0] else "auto"
    if propriete in ("--lignes-avant", "--lignes-apres"):
        return str(valeurs[0])
    if propriete == "--position":
        return POSITIONS_CSS[valeurs[0]]
    raise ValueError(f"Propriété inconnue : {propriete}")


def _mesure(texte, unite, mini, maxi, entier, ligne, propriete):
    t = texte.strip().replace(",", ".")
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?|-?\.\d+)\s*([a-z]*)", t)
    if not m:
        raise ErreurCss(f"Ligne {ligne} : « {propriete} » attend un nombre en {unite or 'nombre simple'}, pas « {texte} ».")
    nombre, u = float(m.group(1)), m.group(2)
    if u != unite and not (u == "" and nombre == 0):
        attendu = f"en {unite}" if unite else "sans unité"
        raise ErreurCss(f"Ligne {ligne} : « {propriete} » s'écrit {attendu} (ex. 12{unite}), pas « {texte} ».")
    if not mini <= nombre <= maxi:
        raise ErreurCss(f"Ligne {ligne} : « {propriete} » doit être entre {_nombre(mini)} et {_nombre(maxi)}{unite}.")
    if entier:
        if nombre != int(nombre):
            raise ErreurCss(f"Ligne {ligne} : « {propriete} » attend un nombre entier, pas « {texte} ».")
        return int(nombre)
    return round(nombre, 2)


def _mot(texte, permis, ligne, propriete):
    t = texte.strip().lower()
    if t not in permis:
        liste = ", ".join(permis)
        raise ErreurCss(f"Ligne {ligne} : « {propriete} » vaut {liste}, pas « {texte} ».")
    return permis[t]


def valeur_appli(propriete, texte, ligne, polices_permises):
    """Valeurs de l'application (tuple) à partir du texte CSS. ErreurCss si c'est faux."""
    if propriete == "font-family":
        nom = texte.strip()
        if len(nom) >= 2 and nom[0] == nom[-1] and nom[0] in "\"'":
            nom = nom[1:-1]
        if not nom or "," in nom:
            raise ErreurCss(f"Ligne {ligne} : « font-family » attend une seule police, pas « {texte} ».")
        if nom not in polices_permises:
            raise ErreurCss(f"Ligne {ligne} : police introuvable sur cet ordinateur : « {nom} ».")
        return (nom,)
    if propriete == "font-size":
        return (_mesure(texte, "pt", TAILLE_MIN, TAILLE_MAX, True, ligne, propriete),)
    if propriete == "font-weight":
        return (_mot(texte, {"bold": True, "normal": False}, ligne, propriete),)
    if propriete == "font-style":
        return (_mot(texte, {"italic": True, "normal": False}, ligne, propriete),)
    if propriete == "text-decoration":
        mots = texte.strip().lower().split()
        if mots == ["none"]:
            return (False, False)
        if not mots or any(m not in ("underline", "line-through") for m in mots) or len(set(mots)) != len(mots):
            raise ErreurCss(
                f"Ligne {ligne} : « text-decoration » vaut none, underline, line-through "
                f"ou « underline line-through », pas « {texte} »."
            )
        return ("underline" in mots, "line-through" in mots)
    if propriete == "text-align":
        return (_mot(texte, {v: k for k, v in ALIGNEMENTS_CSS.items()}, ligne, propriete),)
    if propriete == "line-height":
        return (_mesure(texte, "", INTERLIGNE_MIN, INTERLIGNE_MAX, False, ligne, propriete),)
    if propriete in ("margin-top", "margin-bottom"):
        return (_mesure(texte, "pt", 0, ESPACE_MAX, True, ligne, propriete),)
    if propriete == "text-indent":
        return (_mesure(texte, "cm", 0, RETRAIT_MAX, False, ligne, propriete),)
    if propriete in ("margin-left", "margin-right"):
        return (_mesure(texte, "cm", 0, MARGE_ROLE_MAX, False, ligne, propriete),)
    if propriete == "break-before":
        return (_mot(texte, {"page": True, "auto": False}, ligne, propriete),)
    if propriete in ("--lignes-avant", "--lignes-apres"):
        return (_mesure(texte, "", 0, LIGNES_MAX, True, ligne, propriete),)
    if propriete == "--position":
        return (_mot(texte, {v: k for k, v in POSITIONS_CSS.items()}, ligne, propriete),)
    raise ErreurCss(f"Ligne {ligne} : propriété inconnue « {propriete} ».")


# ---------- Lecture des réglages d'un paragraphe ----------

def _blocs_du_role(document, role):
    blocs = []
    bloc = document.begin()
    while bloc.isValid():
        if lire_role(bloc.blockFormat()) == role:
            blocs.append(bloc)
        bloc = bloc.next()
    return blocs


def _formats_texte(bloc):
    """Formats de caractères de chaque morceau du paragraphe (ou celui du paragraphe s'il est vide)."""
    formats = []
    it = bloc.begin()
    while not it.atEnd():
        morceau = it.fragment()
        if morceau.isValid():
            formats.append(morceau.charFormat())
        it += 1
    return formats or [bloc.charFormat()]


def _valeurs_bloc(bloc, propriete, police_defaut):
    """Ensemble des valeurs (tuples) de la propriété dans ce paragraphe."""
    nature, champs = PROPRIETES[propriete]
    if nature == "police":
        return {
            tuple(getattr(lire_forme(f, police_defaut), c) for c in champs) for f in _formats_texte(bloc)
        }
    fmt = bloc.blockFormat()
    if nature == "paragraphe":
        para = lire_paragraphe(fmt)
        return {tuple(getattr(para, c) for c in champs)}
    marge = fmt.leftMargin() if champs[0] == "gauche" else fmt.rightMargin()
    return {(round(marge / PX_PAR_CM, 2),)}


# ---------- Document -> CSS ----------

def _page_css(mp):
    orientation = "landscape" if mp.paysage else "portrait"
    marges = " ".join(f"{_nombre(v)}cm" for v in (mp.haut, mp.droite, mp.bas, mp.gauche))
    note = "  /* haut droite bas gauche" + (" ; miroir : gauche = intérieur" if mp.miroir else "") + " */\n"
    return f"@page {{\n  size: {FORMATS_CSS[mp.format]} {orientation};\n  margin: {marges};\n{note}}}\n"


def vers_css(document, mise_en_page, police_defaut):
    """Texte CSS des réglages actuels."""
    morceaux = [ENTETE, _page_css(mise_en_page)]
    for role in ROLES:
        blocs = _blocs_du_role(document, role)
        if not blocs:
            morceaux.append(f"/* {role} : aucun paragraphe n'a ce rôle. */\n")
            continue
        lignes = [f"{role} {{  /* {len(blocs)} paragraphe{'s' if len(blocs) > 1 else ''} */"]
        for propriete in PROPRIETES:
            valeurs = set()
            for bloc in blocs:
                valeurs |= _valeurs_bloc(bloc, propriete, police_defaut)
            if len(valeurs) == 1:
                lignes.append(f"  {propriete}: {valeur_css(propriete, valeurs.pop())};")
            else:
                vues = ", ".join(sorted(valeur_css(propriete, v) for v in valeurs))
                lignes.append(f"  /* {propriete} : varie ({vues}) */")
        lignes.append("}")
        morceaux.append("\n".join(lignes) + "\n")
    return "\n".join(morceaux)


# ---------- CSS -> règles ----------

def _ligne(texte, position):
    return texte.count("\n", 0, position) + 1


def _sans_commentaires(texte):
    """Remplace les commentaires par des espaces (les numéros de ligne restent justes)."""
    debut = texte.find("/*")
    while debut != -1:
        fin = texte.find("*/", debut + 2)
        if fin == -1:
            raise ErreurCss(f"Ligne {_ligne(texte, debut)} : commentaire « /* » jamais fermé par « */ ».")
        fin += 2
        texte = texte[:debut] + re.sub(r"[^\n]", " ", texte[debut:fin]) + texte[fin:]
        debut = texte.find("/*", fin)
    return texte


def lire_css(texte, polices_permises):
    """Lit le CSS. Renvoie (règles par rôle, règles @page).

    Règles par rôle : {rôle: {propriété: valeurs}} ; @page : {propriété: (texte, ligne)}.
    ErreurCss à la première faute : rien n'est appliqué.
    """
    propre = _sans_commentaires(texte)
    roles = {}
    page = {}
    position = 0
    for m in re.finditer(r"([^{}]*)\{([^{}]*)\}", propre):
        avant = propre[position:m.start()]
        if avant.strip():
            raise ErreurCss(f"Ligne {_ligne(propre, position + len(avant) - len(avant.lstrip()))} : texte en trop « {avant.strip()[:30]} ».")
        position = m.end()
        selecteurs_texte = m.group(1)
        ligne_sel = _ligne(propre, m.start(1) + len(selecteurs_texte) - len(selecteurs_texte.lstrip()))
        selecteurs = [s.strip() for s in selecteurs_texte.split(",")]
        if any(not s for s in selecteurs):
            raise ErreurCss(f"Ligne {ligne_sel} : il manque le nom du rôle avant « {{ ».")
        for s in selecteurs:
            if s != "@page" and s not in ROLES:
                raise ErreurCss(f"Ligne {ligne_sel} : rôle inconnu « {s} ». Rôles : {', '.join(ROLES)}, ou @page.")
        if "@page" in selecteurs and len(selecteurs) > 1:
            raise ErreurCss(f"Ligne {ligne_sel} : @page doit être seul dans sa règle.")
        debut_corps = m.start(2)
        for decl in re.finditer(r"[^;]+", m.group(2)):
            if not decl.group().strip():
                continue
            ligne = _ligne(propre, debut_corps + decl.start() + len(decl.group()) - len(decl.group().lstrip()))
            nom, deux_points, valeur = decl.group().partition(":")
            nom = nom.strip().lower()
            if not deux_points or not valeur.strip():
                raise ErreurCss(f"Ligne {ligne} : il faut « propriété: valeur; », pas « {decl.group().strip()} ».")
            if selecteurs == ["@page"]:
                if nom not in PROPRIETES_PAGE:
                    raise ErreurCss(f"Ligne {ligne} : propriété inconnue dans @page « {nom} ». Permises : {', '.join(PROPRIETES_PAGE)}.")
                page[nom] = (valeur.strip(), ligne)
                continue
            if nom not in PROPRIETES:
                raise ErreurCss(f"Ligne {ligne} : propriété inconnue « {nom} ». Permises : {', '.join(PROPRIETES)}.")
            valeurs = valeur_appli(nom, valeur, ligne, polices_permises)
            for s in selecteurs:
                roles.setdefault(s, {})[nom] = valeurs
    reste = propre[position:]
    if reste.strip():
        raise ErreurCss(f"Ligne {_ligne(propre, position + len(reste) - len(reste.lstrip()))} : règle non fermée ou texte en trop « {reste.strip()[:30]} ».")
    return roles, page


def page_depuis_css(regles_page, mp):
    """Nouvelle MiseEnPage d'après @page (les autres réglages de page ne changent pas)."""
    changements = {}
    if "size" in regles_page:
        texte, ligne = regles_page["size"]
        mots = texte.split()
        orientation = None
        if mots and mots[-1].lower() in ("portrait", "landscape"):
            orientation = mots.pop().lower()
        nom = " ".join(mots)
        formats = {v.lower(): k for k, v in FORMATS_CSS.items()}
        if nom.lower() not in formats:
            raise ErreurCss(
                f"Ligne {ligne} : format inconnu « {nom} ». Formats : {', '.join(FORMATS_CSS.values())}, "
                "suivi de portrait ou landscape."
            )
        changements["format"] = formats[nom.lower()]
        if orientation is not None:
            changements["paysage"] = orientation == "landscape"
    if "margin" in regles_page:
        texte, ligne = regles_page["margin"]
        valeurs = [_mesure(v, "cm", 0, MARGE_MAX, False, ligne, "margin") for v in texte.split()]
        if not 1 <= len(valeurs) <= 4:
            raise ErreurCss(f"Ligne {ligne} : « margin » attend de 1 à 4 valeurs en cm.")
        haut, droite, bas, gauche = {
            1: lambda v: (v[0],) * 4,
            2: lambda v: (v[0], v[1], v[0], v[1]),
            3: lambda v: (v[0], v[1], v[2], v[1]),
            4: lambda v: tuple(v),
        }[len(valeurs)](valeurs)
        changements.update(haut=float(haut), droite=float(droite), bas=float(bas), gauche=float(gauche))
    for nom, champ in (("margin-top", "haut"), ("margin-right", "droite"), ("margin-bottom", "bas"), ("margin-left", "gauche")):
        if nom in regles_page:
            texte, ligne = regles_page[nom]
            changements[champ] = float(_mesure(texte, "cm", 0, MARGE_MAX, False, ligne, nom))
    return replace(mp, **changements)


# ---------- Appliquer ----------

def polices_permises(document, police_defaut):
    """Polices installées + celles déjà utilisées dans le document (projet venu d'un autre ordinateur)."""
    permises = set(QFontDatabase.families())
    permises.add(police_defaut)
    bloc = document.begin()
    while bloc.isValid():
        for f in _formats_texte(bloc):
            permises.update(f.fontFamilies() or [])
        bloc = bloc.next()
    return permises


def _poser(bloc, propriete, valeurs):
    nature, champs = PROPRIETES[propriete]
    if nature == "police":
        c = QTextCursor(bloc)
        c.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        for champ, valeur in zip(champs, valeurs):
            fmt = format_partiel(champ, valeur)
            c.mergeCharFormat(fmt)
            c.mergeBlockCharFormat(fmt)
        return
    c = QTextCursor(bloc)
    if nature == "paragraphe":
        c.mergeBlockFormat(format_paragraphe_partiel(champs[0], valeurs[0]))
        return
    fmt = bloc.blockFormat()
    if champs[0] == "gauche":
        fmt.setLeftMargin(valeurs[0] * PX_PAR_CM)
    else:
        fmt.setRightMargin(valeurs[0] * PX_PAR_CM)
    c.setBlockFormat(fmt)


def appliquer(document, mise_en_page, police_defaut, texte):
    """Applique le CSS. Renvoie (nouvelle MiseEnPage, rôles sans paragraphe).

    ErreurCss : rien n'a changé. Le texte de Marie n'est jamais touché.
    """
    roles, regles_page = lire_css(texte, polices_permises(document, police_defaut))
    nouvelle_page = page_depuis_css(regles_page, mise_en_page)
    sans_bloc = []
    for role, regles in roles.items():
        blocs = _blocs_du_role(document, role)
        if not blocs:
            sans_bloc.append(role)
            continue
        for bloc in blocs:
            for propriete, valeurs in regles.items():
                if _valeurs_bloc(bloc, propriete, police_defaut) != {valeurs}:
                    _poser(bloc, propriete, valeurs)
    return nouvelle_page, sans_bloc


# ---------- Panneau « Mode CSS » ----------

def _bouton(texte):
    """Petit bouton du panneau (pas de gros bouton dans la fenêtre)."""
    bouton = QToolButton()
    bouton.setText(texte)
    bouton.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
    return bouton


class PanneauCss(QDockWidget):
    """Panneau à droite du texte : le CSS des réglages, « Appliquer », « Relire »."""

    def __init__(self, parent):
        super().__init__("Mode CSS", parent)
        self.setObjectName("panneau_css")
        self.setFeatures(QDockWidget.DockWidgetFeature.DockWidgetClosable | QDockWidget.DockWidgetFeature.DockWidgetMovable)
        self.editeur = QPlainTextEdit()
        police = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self.editeur.setFont(police)
        self.editeur.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.editeur.setMinimumWidth(self.editeur.fontMetrics().horizontalAdvance("x" * 52))
        self.bouton_appliquer = _bouton("Appliquer")
        self.bouton_appliquer.setToolTip("Appliquer le CSS (un seul pas d'Annuler)")
        self.bouton_relire = _bouton("Relire")
        self.bouton_relire.setToolTip("Remettre le CSS des réglages actuels (efface ce qui n'est pas appliqué)")
        self.etat = QLabel()
        self.etat.setWordWrap(True)
        boutons = QHBoxLayout()
        boutons.addWidget(self.bouton_appliquer)
        boutons.addWidget(self.bouton_relire)
        boutons.addStretch()
        plan = QVBoxLayout()
        plan.addWidget(self.editeur)
        plan.addLayout(boutons)
        plan.addWidget(self.etat)
        contenu = QWidget()
        contenu.setLayout(plan)
        self.setWidget(contenu)

    def montrer_css(self, texte):
        """Met le CSS des réglages actuels (l'éditeur n'est plus « modifié »)."""
        barre = self.editeur.verticalScrollBar().value()
        self.editeur.setPlainText(texte)
        self.editeur.document().setModified(False)
        self.editeur.verticalScrollBar().setValue(barre)

    def modifie(self):
        return self.editeur.document().isModified()

    def dire(self, texte, erreur=False):
        self.etat.setStyleSheet("color: #b00020;" if erreur else "")
        self.etat.setText(texte)

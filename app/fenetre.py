"""FENETRE : interface.

Menus (les fonctions sont rangées, aucune n'est perdue) :
- Fichier : Entrée (texte puis ordre), Ouvrir / Enregistrer (.msb, Ctrl+O / Ctrl+S),
  Dossier de sortie, Écrire en PDF, Écrire en ODT, Écrire (sortie préférée, Ctrl+E),
  Profils…, Profil actif, Annuler le travail, Quitter (Ctrl+Q).
- Édition : Annuler / Rétablir (Ctrl+Z / Ctrl+Y) : la mise en forme seulement, jamais le texte.
- Format : Mise en page, Modèle (roman, CV, lettre, poème, journal), Cascade,
  Appliquer le profil actif (voir `app/profils.py`).
- Affichage : Aperçu (vraies pages), Mode CSS (panneau à droite, voir `app/css.py`).
- Aide : À propos.
Barre d'icônes : Entrée, Ouvrir, Enregistrer, Annuler, Rétablir, Aperçu, PDF, ODT.
Ctrl+C (copier) et Ctrl+A (tout sélectionner) restent ceux de la zone de texte.
Barre Police : s'applique à la sélection, ou au paragraphe entier sans sélection.
Multisélection (Ctrl + glisser) : chaque outil s'applique à tous les morceaux d'un coup, en un seul pas.
Barre Paragraphe : s'applique aux paragraphes entiers touchés par la sélection.
Rôle (titre, citation…) : réglage de départ pour les paragraphes entiers.
Cascade : le texte sous un Titre prend la police et la taille choisies.
Affichage : le texte dans l'ordre de lecture, ou la liste des erreurs.
"""

import os
import re
import sys
import tempfile

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QFont,
    QKeySequence,
    QPainter,
    QPen,
    QTextCursor,
    QTextDocument,
    QTextFormat,
)
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFontComboBox,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QStyle,
    QTextEdit,
    QToolBar,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from app.forme import (
    ESPACE_MAX,
    INTERLIGNE_MAX,
    INTERLIGNE_MIN,
    INTERLIGNES,
    LIGNES_MAX,
    POSITIONS,
    RETRAIT_COTE_MAX,
    RETRAIT_MAX,
    TAILLE_DEFAUT,
    TAILLE_MAX,
    TAILLE_MIN,
    mettre_blocs_en_liste,
    retirer_liste,
    style_liste,
    format_paragraphe_partiel,
    format_partiel,
    garder_placement,
    lire_forme,
    lire_paragraphe,
)
from app.cascade import (
    ROLE_TITRE, DialogueCascade, ErreurCascade, cascader, enlever, heriter, lire_cascade, regler, titres,
)
from app.champs import ChampDecimal, ChampEntier
from app.css import ErreurCss, PanneauCss, appliquer as appliquer_css, vers_css
from app.historique import Historique, etat, remettre
from app.lecture import charger
from app.modeles import MODELES, appliquer_modele, nom_modele
from app.multiselection import Morceaux, blocs_des_curseurs, surlignages
from app.page import DialogueMiseEnPage, MiseEnPage, montrer_apercu
from app.odt import EXTENSION_ODT, ErreurOdt, exporter_odt, nom_odt
from app.position import format_retrait_cote, lire_retraits, marques
from app.pdf import EXTENSION_PDF, ErreurPdf, exporter_pdf, nom_pdf
from app.profils import (
    DialogueProfils, ErreurProfil, appliquer_profil, ecrire_profils, fichier_profils, lire_profils, profil_du_travail,
)
from app.projet import EXTENSION, ErreurProjet, enregistrer, ouvrir, restaurer_document
from app.roles import ROLE_DEFAUT, ROLES, format_bloc_role, format_texte_role, lire_role, nom_role

# Retour à la ligne à l'intérieur d'un paragraphe (poème) :
# garde le paragraphe en un seul bloc d'affichage.
RETOUR_INTERNE = "\u2028"


class ZoneTexte(QTextEdit):
    """Zone de travail : texte continu, avec une marque visible pour chaque saut de page.

    Multisélection : Ctrl + glisser ajoute un morceau, Ctrl + clic sur un morceau l'enlève,
    clic simple ou Échap désélectionne tout.
    """

    def __init__(self):
        super().__init__()
        self.morceaux = Morceaux()

    def maj_surlignage(self):
        self.setExtraSelections(surlignages(self.morceaux, self.document()))

    def vider_morceaux(self):
        self.morceaux.vider()
        self.maj_surlignage()

    def garder_selection(self):
        """Ajoute la sélection actuelle aux morceaux, puis l'efface (le surlignage la montre)."""
        curseur = self.textCursor()
        if not curseur.hasSelection():
            return
        self.morceaux.ajouter(curseur.selectionStart(), curseur.selectionEnd())
        curseur.clearSelection()
        self.setTextCursor(curseur)
        self.maj_surlignage()

    def mousePressEvent(self, evenement):
        if evenement.button() == Qt.MouseButton.LeftButton:
            if evenement.modifiers() & Qt.KeyboardModifier.ControlModifier:
                position = self.cursorForPosition(evenement.position().toPoint()).position()
                if self.morceaux.retirer_a(position):
                    self.maj_surlignage()
                    evenement.accept()
                    return
                self.garder_selection()  # la sélection faite avant Ctrl compte aussi
            elif self.morceaux:
                self.vider_morceaux()
        super().mousePressEvent(evenement)

    def mouseReleaseEvent(self, evenement):
        super().mouseReleaseEvent(evenement)
        if (
            evenement.button() == Qt.MouseButton.LeftButton
            and evenement.modifiers() & Qt.KeyboardModifier.ControlModifier
        ):
            self.garder_selection()

    def keyPressEvent(self, evenement):
        if evenement.key() == Qt.Key.Key_Escape and (self.morceaux or self.textCursor().hasSelection()):
            self.vider_morceaux()
            curseur = self.textCursor()
            curseur.clearSelection()
            self.setTextCursor(curseur)
            evenement.accept()
            return
        super().keyPressEvent(evenement)

    def paintEvent(self, evenement):
        super().paintEvent(evenement)
        doc = self.document()
        mise_en_page = doc.documentLayout()
        decalage = self.verticalScrollBar().value()
        peintre = QPainter(self.viewport())
        stylo = QPen(QColor(120, 120, 120))
        stylo.setStyle(Qt.PenStyle.DashLine)
        peintre.setPen(stylo)
        police = peintre.font()
        police.setPointSize(8)
        peintre.setFont(police)
        largeur = self.viewport().width()
        bloc = doc.begin()
        while bloc.isValid():
            y = int(mise_en_page.blockBoundingRect(bloc).top()) - decalage + 1
            if bloc.blockFormat().pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore:
                peintre.drawLine(0, y, largeur, y)
                peintre.drawText(largeur - 90, y + 10, "Nouvelle page")
            # Lignes vides, position sur la page : marque seulement (l'espace se voit à l'aperçu).
            vues = marques(bloc.blockFormat())
            if vues:
                texte = " · ".join(vues)
                peintre.drawText(largeur - 20 - peintre.fontMetrics().horizontalAdvance(texte), y + 22, texte)
            bloc = bloc.next()
        peintre.end()


SEPARATEUR_INFOS = "   |   "


class LigneInfos(QLabel):
    """Entrée, Sortie, Page les unes après les autres ; passe à la ligne si la fenêtre est étroite."""

    def __init__(self):
        super().__init__()
        self.setWordWrap(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.morceaux = []

    def ajouter(self, texte):
        morceau = MorceauInfo(self)
        self.morceaux.append(morceau)
        morceau.setText(texte)
        return morceau

    def remettre(self):
        self.setText(SEPARATEUR_INFOS.join(m.text() for m in self.morceaux))


class MorceauInfo:
    """Une info de la ligne (Entrée, Sortie ou Page)."""

    def __init__(self, ligne):
        self.ligne = ligne
        self._texte = ""

    def text(self):
        return self._texte

    def setText(self, texte):
        self._texte = texte
        self.ligne.remettre()


class Fenetre(QMainWindow):
    def __init__(self, chemin_profils=None):
        """chemin_profils : fichier des profils sur ce PC. None : profils gardés en mémoire seulement (tests)."""
        super().__init__()
        self.setWindowTitle("Finalisation Marie")
        self.resize(900, 700)
        self.dossier_sortie = None
        self.sortie_du_profil = False  # le dossier de sortie vient du profil actif
        self.mise_en_page = MiseEnPage()
        self.texte_charge = False
        self.maj_barres = False
        self.police_defaut = ""
        self.octets_texte = None  # fichiers de Marie, gardés tels quels pour le .msb
        self.octets_ordre = None
        self.chemin_projet = ""  # nom proposé par « Enregistrer » (modifiable)
        self.historique = Historique()
        self.chemin_profils = chemin_profils
        self.profils = []
        self.nom_profil_actif = None
        self.erreur_profils = None  # fichier des profils abîmé : on ne l'écrase pas
        if chemin_profils is not None:
            try:
                self.profils, self.nom_profil_actif = lire_profils(chemin_profils)
            except ErreurProfil as e:
                self.erreur_profils = str(e)

        self.creer_actions()
        self.creer_menus()
        self.creer_barre_icones()

        # Entrée, Sortie, Page : les unes après les autres sur une seule ligne,
        # qui passe à la ligne toute seule sur un petit écran.
        self.ligne_infos = LigneInfos()
        self.info_entree = self.ligne_infos.ajouter("Entrée : aucun fichier choisi.")
        self.info_sortie = self.ligne_infos.ajouter("Sortie : aucun dossier choisi.")
        self.info_page = self.ligne_infos.ajouter(self.mise_en_page.resume())
        self.info_profil = self.ligne_infos.ajouter("Profil : aucun.")

        self.barre_police = self.creer_barre_police()
        self.barre_paragraphe = self.creer_barre_paragraphe()
        self.barre_placement = self.creer_barre_placement()

        self.zone = ZoneTexte()
        self.zone.setReadOnly(True)
        self.zone.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        self.zone.cursorPositionChanged.connect(self.montrer_forme)
        self.zone.selectionChanged.connect(self.montrer_forme)

        plan = QVBoxLayout()
        plan.addWidget(self.ligne_infos)
        plan.addWidget(self.barre_police)
        plan.addWidget(self.barre_paragraphe)
        plan.addWidget(self.barre_placement)
        plan.addWidget(self.zone)

        centre = QWidget()
        centre.setLayout(plan)
        self.setCentralWidget(centre)

        # Mode CSS : panneau à droite du texte (Affichage → Mode CSS)
        self.panneau_css = PanneauCss(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.panneau_css)
        self.panneau_css.hide()
        self.panneau_css.bouton_appliquer.clicked.connect(self.appliquer_css)
        self.panneau_css.bouton_relire.clicked.connect(self.relire_css)
        self.panneau_css.visibilityChanged.connect(self.panneau_css_visible)

        self.activer_barres(False)
        self.maj_historique()
        self.maj_profils()
        self.habitudes_sortie()

    def activer_barres(self, actif):
        self.barre_police.setEnabled(actif)
        self.barre_paragraphe.setEnabled(actif)
        self.barre_placement.setEnabled(actif)
        for action in (
            self.action_apercu,
            self.action_pdf,
            self.action_odt,
            self.action_enregistrer,
            self.action_cascade,
            self.action_css,
            self.action_ecrire,
        ):
            action.setEnabled(actif)
        self.action_appliquer_profil.setEnabled(actif and self.profil_actif() is not None)
        if not actif:
            self.panneau_css.hide()
        self.menu_modele.setEnabled(actif)
        self.menu_position.setEnabled(actif)

    # ---------- Menus et barre d'icônes ----------

    def nouvelle_action(self, texte, fonction, aide="", raccourcis=(), icone=None):
        """Une action de menu (et de la barre d'icônes), avec ses raccourcis."""
        action = QAction(texte, self)
        if icone is not None:
            action.setIcon(self.style().standardIcon(icone))
        if raccourcis:
            action.setShortcuts([QKeySequence(r) for r in raccourcis])
            action.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
        if aide:
            action.setToolTip(aide)
            action.setStatusTip(aide)
        action.triggered.connect(fonction)
        self.addAction(action)
        return action

    def creer_actions(self):
        icone = QStyle.StandardPixmap
        self.action_entree = self.nouvelle_action(
            "Entrée…", self.choisir_entree, "Choisir les fichiers FINAL de Marie (texte puis ordre)", icone=icone.SP_DirOpenIcon
        )
        self.action_ouvrir = self.nouvelle_action(
            "Ouvrir…", self.ouvrir_projet, "Ouvrir un travail enregistré (.msb) (Ctrl+O)", ["Ctrl+O"], icone.SP_DialogOpenButton
        )
        self.action_enregistrer = self.nouvelle_action(
            "Enregistrer…", self.enregistrer_projet, "Enregistrer le travail dans un fichier .msb (Ctrl+S)", ["Ctrl+S"],
            icone.SP_DialogSaveButton,
        )
        self.action_sortie = self.nouvelle_action(
            "Dossier de sortie…", self.choisir_sortie, "Choisir le dossier où écrire le PDF ou l'ODT"
        )
        self.action_pdf = self.nouvelle_action(
            "Écrire en PDF…", self.sortie_pdf, "Écrire le document mis en forme en PDF (comme l'aperçu)"
        )
        self.action_odt = self.nouvelle_action(
            "Écrire en ODT…", self.sortie_odt,
            "Écrire le document mis en forme en ODT (LibreOffice), avec colonnes, césure, lignes seules",
        )
        self.action_ecrire = self.nouvelle_action(
            "Écrire (sortie préférée)…", self.sortie_preferee, "Écrire en PDF ou en ODT, selon le profil actif (Ctrl+E)",
            ["Ctrl+E"],
        )
        self.action_profils = self.nouvelle_action(
            "Profils…", self.gerer_profils, "Créer, modifier, supprimer les profils ; choisir le profil actif"
        )
        self.action_appliquer_profil = self.nouvelle_action(
            "Appliquer le profil actif", self.appliquer_profil_actif,
            "Mettre les réglages du profil actif sur tout le travail (un seul pas d'Annuler)",
        )
        self.action_annuler_travail = self.nouvelle_action(
            "Annuler le travail", self.annuler_travail, "Tout remettre à zéro, sans sauvegarder"
        )
        self.action_quitter = self.nouvelle_action("Quitter", self.close, "Fermer l'application (Ctrl+Q)", ["Ctrl+Q"])
        self.action_annuler = self.nouvelle_action(
            "↶ Annuler", self.annuler, "Annuler le dernier choix de mise en forme (Ctrl+Z)", ["Ctrl+Z"]
        )
        self.action_retablir = self.nouvelle_action(
            "↷ Rétablir", self.retablir, "Rétablir le choix annulé (Ctrl+Y)", ["Ctrl+Y", "Ctrl+Shift+Z"]
        )
        self.action_page = self.nouvelle_action(
            "Mise en page…", self.regler_page, "Format, orientation, marges, en-tête et pied, sortie ODT"
        )
        self.action_cascade = self.nouvelle_action(
            "Cascade…", self.regler_cascade, "Police et taille du texte sous les Titres (styles en cascade)"
        )
        self.action_apercu = self.nouvelle_action(
            "Aperçu", self.apercu, "Voir les vraies pages", icone=icone.SP_FileDialogContentsView
        )
        self.action_css = self.nouvelle_action(
            "Mode CSS", self.basculer_css, "Voir et régler la mise en forme en CSS (panneau à droite)"
        )
        self.action_css.setCheckable(True)
        self.action_pdf.setIconText("PDF")  # nom court dans la barre d'icônes
        self.action_odt.setIconText("ODT")
        self.action_a_propos = self.nouvelle_action("À propos…", self.a_propos, "À quoi sert l'application")

    def creer_menus(self):
        barre = self.menuBar()
        fichier = barre.addMenu("&Fichier")
        fichier.addAction(self.action_entree)
        fichier.addSeparator()
        fichier.addAction(self.action_ouvrir)
        fichier.addAction(self.action_enregistrer)
        fichier.addSeparator()
        fichier.addAction(self.action_sortie)
        fichier.addAction(self.action_pdf)
        fichier.addAction(self.action_odt)
        fichier.addAction(self.action_ecrire)
        fichier.addSeparator()
        fichier.addAction(self.action_profils)
        self.menu_profil_actif = fichier.addMenu("Profil actif")
        self.groupe_profils = QActionGroup(self)
        self.groupe_profils.setExclusive(True)
        fichier.addSeparator()
        fichier.addAction(self.action_annuler_travail)
        fichier.addSeparator()
        fichier.addAction(self.action_quitter)

        edition = barre.addMenu("É&dition")
        edition.addAction(self.action_annuler)
        edition.addAction(self.action_retablir)

        forme = barre.addMenu("F&ormat")
        forme.addAction(self.action_page)
        self.menu_modele = forme.addMenu("Modèle")
        self.menu_modele.setToolTipsVisible(True)
        self.actions_modele = {}
        for cle in MODELES:
            action = self.menu_modele.addAction(nom_modele(cle))
            action.setToolTip("Règle d'un coup la page et les paragraphes (texte inchangé)")
            action.triggered.connect(lambda _=False, c=cle: self.appliquer_modele(c))
            self.actions_modele[cle] = action
        self.menu_position = forme.addMenu("Position sur la page")
        self.menu_position.setToolTipsVisible(True)
        groupe_position = QActionGroup(self)
        self.actions_position = {}
        for cle, nom in POSITIONS.items():
            action = self.menu_position.addAction(nom)
            action.setCheckable(True)
            action.setToolTip("Seul sur sa page ; plusieurs paragraphes qui se suivent restent ensemble")
            groupe_position.addAction(action)
            action.triggered.connect(lambda _=False, c=cle: self.changer_paragraphe("position", c))
            self.actions_position[cle] = action
        self.actions_position["aucune"].setChecked(True)
        forme.addAction(self.action_cascade)
        forme.addSeparator()
        forme.addAction(self.action_appliquer_profil)

        affichage = barre.addMenu("&Affichage")
        affichage.addAction(self.action_apercu)
        affichage.addAction(self.action_css)

        aide = barre.addMenu("Ai&de")
        aide.addAction(self.action_a_propos)

    def creer_barre_icones(self):
        """Petite barre sous les menus : les actions les plus utilisées."""
        self.barre_icones = QToolBar("Raccourcis")
        self.barre_icones.setMovable(False)
        self.barre_icones.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        for action in (self.action_entree, self.action_ouvrir, self.action_enregistrer):
            self.barre_icones.addAction(action)
        self.barre_icones.addSeparator()
        self.barre_icones.addAction(self.action_annuler)
        self.barre_icones.addAction(self.action_retablir)
        self.barre_icones.addSeparator()
        self.barre_icones.addAction(self.action_apercu)
        self.barre_icones.addAction(self.action_pdf)
        self.barre_icones.addAction(self.action_odt)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.barre_icones)

    def a_propos(self):
        QMessageBox.about(self, "À propos", A_PROPOS)

    # ---------- Barre Police ----------

    def creer_barre_police(self):
        barre = QToolBar("Police")

        self.choix_police = QFontComboBox()
        self.choix_police.currentFontChanged.connect(lambda f: self.changer("police", f.family()))
        barre.addWidget(self.choix_police)

        self.choix_taille = ChampEntier(TAILLE_MIN, TAILLE_MAX, " pt", "Taille de la police")
        self.choix_taille.valueChanged.connect(lambda v: self.changer("taille", v))
        barre.addWidget(self.choix_taille)

        barre.addSeparator()
        self.actions_style = {}
        for champ, lettre, nom, reglage in (
            ("gras", "G", "Gras", QFont.setBold),
            ("italique", "I", "Italique", QFont.setItalic),
            ("souligne", "S", "Souligné", QFont.setUnderline),
            ("barre", "B", "Barré", QFont.setStrikeOut),
        ):
            action = QAction(lettre, self)
            action.setToolTip(nom)
            action.setCheckable(True)
            police = action.font()
            reglage(police, True)
            action.setFont(police)
            action.toggled.connect(lambda actif, c=champ: self.changer(c, actif))
            barre.addAction(action)
            self.actions_style[champ] = action
        return barre

    # ---------- Barre Paragraphe ----------

    def creer_barre_placement(self):
        """Barre « Placement » : retraits gauche / droite, lignes vides, position sur la page."""
        barre = QToolBar("Placement")
        barre.addWidget(QLabel(" Retrait du paragraphe "))
        self.choix_retrait_gauche = ChampDecimal(0, RETRAIT_COTE_MAX, 0.1, 2, " cm", "Retrait gauche de tout le paragraphe")
        self.choix_retrait_droite = ChampDecimal(0, RETRAIT_COTE_MAX, 0.1, 2, " cm", "Retrait droite de tout le paragraphe")
        for boite, nom, cote in (
            (self.choix_retrait_gauche, " Gauche ", "gauche"),
            (self.choix_retrait_droite, " Droite ", "droite"),
        ):
            boite.valueChanged.connect(lambda v, c=cote: self.changer_retrait_cote(c, v))
            barre.addWidget(QLabel(nom))
            barre.addWidget(boite)

        barre.addSeparator()
        self.choix_lignes_avant = ChampEntier(0, LIGNES_MAX, "", "Lignes vides avant le paragraphe (aucun caractère ajouté)")
        self.choix_lignes_apres = ChampEntier(0, LIGNES_MAX, "", "Lignes vides après le paragraphe (aucun caractère ajouté)")
        for boite, nom, champ in (
            (self.choix_lignes_avant, " Lignes vides avant ", "lignes_avant"),
            (self.choix_lignes_apres, " après ", "lignes_apres"),
        ):
            boite.valueChanged.connect(lambda v, c=champ: self.changer_paragraphe(c, v))
            barre.addWidget(QLabel(nom))
            barre.addWidget(boite)

        barre.addSeparator()
        barre.addWidget(QLabel(" Position sur la page "))
        self.choix_position = QComboBox()
        self.choix_position.setToolTip("Seul sur sa page ; plusieurs paragraphes qui se suivent restent ensemble")
        for cle, nom in POSITIONS.items():
            self.choix_position.addItem(nom, cle)
        self.choix_position.activated.connect(
            lambda i: self.changer_paragraphe("position", self.choix_position.itemData(i))
        )
        barre.addWidget(self.choix_position)
        return barre

    def creer_barre_paragraphe(self):
        barre = QToolBar("Paragraphe")

        barre.addWidget(QLabel(" Rôle "))
        self.choix_role = QComboBox()
        self.choix_role.setToolTip("Rôle du paragraphe : donne un réglage de départ")
        for cle in ROLES:
            self.choix_role.addItem(nom_role(cle), cle)
        self.choix_role.activated.connect(lambda i: self.appliquer_role(self.choix_role.itemData(i)))
        barre.addWidget(self.choix_role)
        barre.addSeparator()

        groupe = QActionGroup(self)
        groupe.setExclusive(True)
        self.actions_alignement = {}
        for cle, nom in (("gauche", "Gauche"), ("centre", "Centré"), ("droite", "Droite"), ("justifie", "Justifié")):
            action = QAction(nom, self)
            action.setToolTip(f"Aligner : {nom.lower()}")
            action.setCheckable(True)
            action.triggered.connect(lambda _=False, c=cle: self.changer_paragraphe("alignement", c))
            groupe.addAction(action)
            barre.addAction(action)
            self.actions_alignement[cle] = action

        barre.addSeparator()
        barre.addWidget(QLabel(" Interligne "))
        self.choix_interligne = ChampDecimal(INTERLIGNE_MIN, INTERLIGNE_MAX, 0.05, 2, "", "Interligne (1 = simple)")
        self.choix_interligne.valueChanged.connect(lambda v: self.changer_paragraphe("interligne", v))
        barre.addWidget(self.choix_interligne)
        rapides = QToolButton()
        rapides.setText("▾")
        rapides.setToolTip("Valeurs courantes")
        rapides.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(rapides)
        for valeur in INTERLIGNES:
            menu.addAction(f"{valeur:g}".replace(".", ","), lambda v=valeur: self.choix_interligne.setValue(v))
        rapides.setMenu(menu)
        barre.addWidget(rapides)

        barre.addSeparator()
        self.choix_avant = ChampEntier(0, ESPACE_MAX, " pt", "Espace avant le paragraphe")
        self.choix_apres = ChampEntier(0, ESPACE_MAX, " pt", "Espace après le paragraphe")
        for boite, nom, champ in (
            (self.choix_avant, " Avant ", "espace_avant"),
            (self.choix_apres, " Après ", "espace_apres"),
        ):
            boite.valueChanged.connect(lambda v, c=champ: self.changer_paragraphe(c, v))
            barre.addWidget(QLabel(nom))
            barre.addWidget(boite)

        barre.addSeparator()
        barre.addWidget(QLabel(" Retrait "))
        self.choix_retrait = ChampDecimal(0, RETRAIT_MAX, 0.1, 2, " cm", "Retrait de la première ligne")
        self.choix_retrait.valueChanged.connect(lambda v: self.changer_paragraphe("retrait", v))
        barre.addWidget(self.choix_retrait)
        barre.addSeparator()
        self.action_nouvelle_page = QAction("Nouvelle page", self)
        self.action_nouvelle_page.setToolTip("Commencer ce paragraphe sur une nouvelle page (re-cliquer pour enlever)")
        self.action_nouvelle_page.setCheckable(True)
        self.action_nouvelle_page.toggled.connect(lambda v: self.changer_paragraphe("nouvelle_page", v))
        barre.addAction(self.action_nouvelle_page)

        barre.addSeparator()
        self.actions_liste = {}
        for cle, nom, aide in (
            ("puces", "• Puces", "Liste à puces (re-cliquer pour enlever)"),
            ("numeros", "1. Numéros", "Liste numérotée (re-cliquer pour enlever)"),
        ):
            action = QAction(nom, self)
            action.setToolTip(aide)
            action.setCheckable(True)
            action.toggled.connect(lambda actif, c=cle: self.changer_liste(c, actif))
            barre.addAction(action)
            self.actions_liste[cle] = action
        return barre

    def changer_paragraphe(self, champ, valeur):
        """Applique un réglage aux paragraphes entiers touchés par la sélection."""
        if not self.texte_charge or self.maj_barres:
            return
        avant = self.etat_actuel()
        fmt = format_paragraphe_partiel(champ, valeur)
        for curseur in self.cibles():
            curseur.mergeBlockFormat(fmt)
        self.zone.viewport().update()
        self.retenir(avant)

    def changer_retrait_cote(self, cote, cm):
        """Retrait gauche ou droite de tout le paragraphe (paragraphes touchés par la sélection)."""
        if not self.texte_charge or self.maj_barres:
            return
        avant = self.etat_actuel()
        fmt = format_retrait_cote(cote, cm)
        for curseur in self.cibles():
            curseur.mergeBlockFormat(fmt)
        self.retenir(avant)

    def appliquer_role(self, cle):
        """Donne un rôle aux paragraphes entiers touchés par la sélection."""
        if not self.texte_charge or self.maj_barres:
            return
        avant = self.etat_actuel()
        for bloc in blocs_des_curseurs(self.cibles()):
            c = QTextCursor(bloc)
            cascade = lire_cascade(bloc)  # un Titre qui reste Titre garde sa cascade
            ancien = bloc.blockFormat()
            liste = bloc.textList()  # le rôle garde la liste
            # ... et le saut de page, les lignes vides, la position sur la page
            fmt = garder_placement(ancien, format_bloc_role(cle, self.reglages_roles()))
            if liste is not None:
                fmt.setObjectIndex(liste.objectIndex())
            c.setBlockFormat(fmt)
            c.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
            c.setCharFormat(format_texte_role(cle, self.police_defaut, self.reglages_roles()))
            if cle == ROLE_TITRE:
                if cascade is not None:
                    regler([bloc], *cascade)
                else:
                    heriter(bloc)
        cascader(self.zone.document(), *self.texte_defaut())
        self.retenir(avant)
        self.montrer_forme()

    # ---------- Styles en cascade ----------

    def titres_vises(self):
        """Titres touchés par les morceaux choisis avec Ctrl, sinon tous les Titres.
        Renvoie (titres, texte qui dit la portée)."""
        if self.zone.morceaux:
            blocs = blocs_des_curseurs(self.cibles())
            choisis = [b for b in blocs if lire_role(b.blockFormat()) == ROLE_TITRE]
            if not choisis:
                raise ErreurCascade("Aucun Titre parmi les morceaux choisis avec Ctrl.")
            return choisis, f"les Titres choisis avec Ctrl ({len(choisis)})"
        tous = titres(self.zone.document())
        if not tous:
            raise ErreurCascade("Aucun Titre dans le texte : donnez d'abord le rôle Titre à un paragraphe.")
        return tous, f"tous les Titres ({len(tous)})"

    def regler_cascade(self):
        if not self.texte_charge:
            return
        try:
            vises, portee = self.titres_vises()
        except ErreurCascade as e:
            QMessageBox.warning(self, "Cascade impossible", str(e))
            return
        depart = next((lire_cascade(b) for b in vises if lire_cascade(b) is not None), None)
        police, taille = depart or self.texte_defaut()
        dialogue = DialogueCascade(self, police, taille, portee)
        if not dialogue.exec():
            return
        avant = self.etat_actuel()
        try:
            if dialogue.choix == "enlever":
                enlever(vises)
            else:
                regler(vises, *dialogue.valeur())
        except ErreurCascade as e:
            QMessageBox.warning(self, "Cascade impossible", str(e))
            return
        cascader(self.zone.document(), *self.texte_defaut())
        self.retenir(avant)
        self.montrer_forme()

    def changer_liste(self, cle, actif):
        """Met ou enlève puces / numéros sur les paragraphes entiers touchés par la sélection."""
        if not self.texte_charge or self.maj_barres:
            return
        avant = self.etat_actuel()
        blocs = blocs_des_curseurs(self.cibles())
        if actif:
            mettre_blocs_en_liste(blocs, cle)
        else:
            retirer_liste(blocs)
        self.retenir(avant)
        self.montrer_forme()

    # ---------- Mise à jour des barres ----------

    def montrer_forme(self):
        """Met les barres à jour selon l'endroit où est le curseur."""
        if not self.texte_charge:
            return
        forme = lire_forme(self.zone.currentCharFormat(), self.police_defaut)
        para = lire_paragraphe(self.zone.textCursor().blockFormat())
        # Pendant la mise à jour, les changements de la barre ne s'appliquent pas au texte.
        self.maj_barres = True
        try:
            self.choix_police.setCurrentFont(QFont(forme.police))
            self.choix_taille.setValue(forme.taille)
            for champ, action in self.actions_style.items():
                action.setChecked(getattr(forme, champ))
            self.choix_role.setCurrentIndex(self.choix_role.findData(lire_role(self.zone.textCursor().blockFormat())))
            self.actions_alignement[para.alignement].setChecked(True)
            self.choix_interligne.setValue(para.interligne)
            self.choix_avant.setValue(para.espace_avant)
            self.choix_apres.setValue(para.espace_apres)
            self.choix_retrait.setValue(para.retrait)
            gauche, droite = lire_retraits(self.zone.textCursor().blockFormat())
            self.choix_retrait_gauche.setValue(gauche)
            self.choix_retrait_droite.setValue(droite)
            self.choix_lignes_avant.setValue(para.lignes_avant)
            self.choix_lignes_apres.setValue(para.lignes_apres)
            self.actions_position[para.position].setChecked(True)
            self.choix_position.setCurrentIndex(self.choix_position.findData(para.position))
            self.action_nouvelle_page.setChecked(para.nouvelle_page)
            style = style_liste(self.zone.textCursor().block())
            for cle, action in self.actions_liste.items():
                action.setChecked(cle == style)
        finally:
            self.maj_barres = False

    def changer(self, champ, valeur):
        """Applique un outil à la sélection, ou au paragraphe entier sans sélection."""
        if not self.texte_charge or self.maj_barres:
            return
        avant = self.etat_actuel()
        fmt = format_partiel(champ, valeur)
        for curseur in self.cibles():
            if not curseur.hasSelection():
                curseur.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                curseur.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
            curseur.mergeCharFormat(fmt)
        self.retenir(avant)

    def cibles(self):
        """Où appliquer un outil : les morceaux choisis avec Ctrl (+ la sélection en cours),
        sinon la sélection ou le curseur. Un seul pas d'historique pour tout le lot."""
        curseurs = self.zone.morceaux.curseurs(self.zone.document())
        actuel = self.zone.textCursor()
        if not curseurs or actuel.hasSelection():
            curseurs.append(actuel)
        return curseurs

    # ---------- Entrée / affichage ----------

    def choisir_entree(self):
        texte, _ = QFileDialog.getOpenFileName(
            self, "Choisir le texte (texte.txt ou <nom>_FINAL.txt)", self.dossier_entree(), "Texte (*.txt)"
        )
        if not texte:
            return
        ordre, _ = QFileDialog.getOpenFileName(
            self, "Choisir l'ordre (order.json ou <nom>_FINAL_order.json)", "", "Ordre (*.json)"
        )
        if not ordre:
            return
        self.info_entree.setText(f"Entrée : {texte}  +  {ordre}")
        self.afficher(texte, ordre)

    def afficher(self, texte, ordre):
        self.texte_charge = False
        self.zone.vider_morceaux()
        self.activer_barres(False)
        self.vider_historique()
        self.octets_texte = self.octets_ordre = None
        try:
            with open(texte, "rb") as f:
                octets_texte = f.read()
            with open(ordre, "rb") as f:
                octets_ordre = f.read()
        except OSError as e:
            self.zone.setPlainText(f"ERREUR — lecture impossible : {e}")
            return
        paragraphes, erreurs = charger(texte, ordre)
        if erreurs:
            self.zone.setPlainText(
                "ERREURS — le texte n'est pas affiché :\n\n" + "\n".join(f"• {e}" for e in erreurs)
            )
            return

        self.zone.clear()
        self.police_defaut = self.zone.document().defaultFont().family()
        remplir(self.zone.document(), paragraphes, self.police_defaut)
        profil = self.profil_actif()
        if profil is not None:  # le profil actif s'applique tout seul à chaque nouveau texte
            self.mise_en_page = appliquer_profil(self.zone.document(), profil, self.police_defaut)
            self.info_page.setText(self.mise_en_page.resume())
        self.octets_texte, self.octets_ordre = octets_texte, octets_ordre
        self.chemin_projet = os.path.splitext(texte)[0] + EXTENSION
        self.texte_charge = True
        self.activer_barres(True)
        self.zone.moveCursor(QTextCursor.MoveOperation.Start)
        self.montrer_forme()
        self.vider_historique()
        if profil is not None and profil.mode_css:
            self.action_css.setChecked(True)
            self.basculer_css(True)
        self.relire_css()

    # ---------- Fichier de projet .msb ----------

    def enregistrer_projet(self):
        if not self.texte_charge or self.octets_texte is None:
            return
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer le travail", self.chemin_projet, f"Projet Finalisation Marie (*{EXTENSION})"
        )
        if not chemin:
            return
        if not chemin.lower().endswith(EXTENSION):
            chemin += EXTENSION
        try:
            enregistrer(chemin, self.octets_texte, self.octets_ordre, self.zone.document(), self.mise_en_page)
        except OSError as e:
            QMessageBox.critical(self, "Enregistrement impossible", str(e))
            return
        self.chemin_projet = chemin
        QMessageBox.information(self, "Enregistré", f"Travail enregistré :\n{chemin}")

    def ouvrir_projet(self):
        chemin, _ = QFileDialog.getOpenFileName(
            self, "Ouvrir un travail", "", f"Projet Finalisation Marie (*{EXTENSION});;Tous les fichiers (*)"
        )
        if not chemin:
            return
        try:
            self.charger_projet(chemin)
        except ErreurProjet as e:
            QMessageBox.critical(
                self, "Ouverture impossible",
                f"{e}\n\nLe fichier n'est pas ouvert. Le travail affiché n'a pas changé.",
            )

    def charger_projet(self, chemin):
        """Ouvre un .msb. En cas d'erreur : ErreurProjet, et rien ne change à l'écran."""
        octets_texte, octets_ordre, page, description = ouvrir(chemin)
        with tempfile.TemporaryDirectory() as dossier:
            texte = os.path.join(dossier, "texte.txt")
            ordre = os.path.join(dossier, "order.json")
            with open(texte, "wb") as f:
                f.write(octets_texte)
            with open(ordre, "wb") as f:
                f.write(octets_ordre)
            paragraphes, erreurs = charger(texte, ordre)
        if erreurs:
            raise ErreurProjet("Texte de Marie invalide dans le projet :\n" + "\n".join(f"• {e}" for e in erreurs))
        # Essai sur une copie : le travail affiché ne bouge pas si ça échoue.
        essai = QTextDocument()
        essai.setDefaultFont(self.zone.document().defaultFont())
        remplir(essai, paragraphes, self.police_defaut or essai.defaultFont().family())
        restaurer_document(essai, description)

        self.texte_charge = False
        self.zone.vider_morceaux()
        self.zone.clear()
        self.police_defaut = self.zone.document().defaultFont().family()
        remplir(self.zone.document(), paragraphes, self.police_defaut)
        restaurer_document(self.zone.document(), description)
        self.octets_texte, self.octets_ordre = octets_texte, octets_ordre
        self.mise_en_page = page
        self.info_page.setText(page.resume())
        self.chemin_projet = chemin
        self.info_entree.setText(f"Entrée : projet {chemin}")
        self.texte_charge = True
        self.activer_barres(True)
        self.zone.moveCursor(QTextCursor.MoveOperation.Start)
        self.zone.viewport().update()
        self.montrer_forme()
        self.vider_historique()
        self.relire_css()

    def choisir_sortie(self):
        dossier = QFileDialog.getExistingDirectory(self, "Choisir le dossier de sortie")
        if dossier:
            self.dossier_sortie = dossier
            self.sortie_du_profil = False
            self.info_sortie.setText(f"Sortie : {dossier}")

    # ---------- Page ----------

    def regler_page(self):
        dialogue = DialogueMiseEnPage(self, self.mise_en_page)
        if dialogue.exec():
            avant = self.etat_actuel()
            self.mise_en_page = dialogue.valeur()
            self.info_page.setText(self.mise_en_page.resume())
            self.retenir(avant)

    def appliquer_modele(self, cle):
        """Applique un modèle à tout le document et à la page."""
        if not self.texte_charge or cle is None:
            return
        avant = self.etat_actuel()
        self.mise_en_page = appliquer_modele(self.zone.document(), self.mise_en_page, cle)
        self.retenir(avant)
        self.info_page.setText(self.mise_en_page.resume())
        self.zone.viewport().update()
        self.montrer_forme()

    def apercu(self):
        if not self.texte_charge:
            return
        try:
            montrer_apercu(self, self.zone.document(), self.mise_en_page)
        except ValueError as e:
            QMessageBox.warning(self, "Aperçu impossible", str(e))

    def sortie_pdf(self):
        """Bouton « PDF » : écrit le document mis en forme, comme l'aperçu."""
        if not self.texte_charge:
            return
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Écrire le PDF", nom_pdf(self.chemin_projet, self.dossier_sortie), f"PDF (*{EXTENSION_PDF})"
        )
        if not chemin:
            return
        try:
            chemin, total = exporter_pdf(self.zone.document(), self.mise_en_page, chemin)
        except ErreurPdf as e:
            QMessageBox.critical(self, "PDF impossible", str(e))
            return
        QMessageBox.information(self, "PDF écrit", f"PDF écrit ({total} pages) :\n{chemin}")

    def sortie_odt(self):
        """Bouton « ODT » : écrit le document mis en forme pour LibreOffice."""
        if not self.texte_charge:
            return
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Écrire l'ODT", nom_odt(self.chemin_projet, self.dossier_sortie), f"ODT – LibreOffice (*{EXTENSION_ODT})"
        )
        if not chemin:
            return
        try:
            chemin = exporter_odt(self.zone.document(), self.mise_en_page, chemin)
        except ErreurOdt as e:
            QMessageBox.critical(self, "ODT impossible", str(e))
            return
        QMessageBox.information(self, "ODT écrit", f"ODT écrit :\n{chemin}")

    def sortie_preferee(self):
        """Ctrl+E : PDF ou ODT selon le profil actif (PDF sans profil)."""
        profil = self.profil_actif()
        if profil is not None and profil.sortie == "odt":
            self.sortie_odt()
        else:
            self.sortie_pdf()

    def annuler_travail(self):
        self.dossier_sortie = None
        self.sortie_du_profil = False
        self.mise_en_page = MiseEnPage()
        self.info_page.setText(self.mise_en_page.resume())
        self.texte_charge = False
        self.octets_texte = self.octets_ordre = None
        self.chemin_projet = ""
        self.activer_barres(False)
        self.info_entree.setText("Entrée : aucun fichier choisi.")
        self.info_sortie.setText("Sortie : aucun dossier choisi.")
        self.zone.vider_morceaux()
        self.zone.clear()
        self.vider_historique()
        self.habitudes_sortie()

    # ---------- Profils ----------

    def profil_actif(self):
        for p in self.profils:
            if p.nom == self.nom_profil_actif:
                return p
        return None

    def reglages_roles(self):
        """Réglages des rôles du profil actif (None : réglages de départ)."""
        profil = self.profil_actif()
        return profil.roles if profil is not None else None

    def texte_defaut(self):
        """(police, taille) du texte hors cascade : celles du profil actif, sinon de l'app."""
        profil = self.profil_actif()
        if profil is not None:
            return profil.texte_defaut(self.police_defaut)
        return self.police_defaut, TAILLE_DEFAUT

    def dossier_entree(self):
        profil = self.profil_actif()
        if profil is not None and profil.dossier_entree and os.path.isdir(profil.dossier_entree):
            return profil.dossier_entree
        return ""

    def habitudes_sortie(self):
        """Dossier de sortie du profil actif (si aucun dossier n'est choisi pour ce travail)."""
        profil = self.profil_actif()
        if self.sortie_du_profil:  # venait de l'ancien profil actif
            self.dossier_sortie = None
            self.sortie_du_profil = False
            self.info_sortie.setText("Sortie : aucun dossier choisi.")
        if self.dossier_sortie is not None or profil is None or not profil.dossier_sortie:
            return
        if os.path.isdir(profil.dossier_sortie):
            self.dossier_sortie = profil.dossier_sortie
            self.sortie_du_profil = True
            self.info_sortie.setText(f"Sortie : {profil.dossier_sortie} (profil)")
        else:
            self.info_sortie.setText(f"Sortie : dossier du profil introuvable ({profil.dossier_sortie}).")

    def maj_profils(self):
        """Ligne d'infos et menu « Profil actif »."""
        self.info_profil.setText(f"Profil : {self.nom_profil_actif or 'aucun'}.")
        self.menu_profil_actif.clear()
        for action in self.groupe_profils.actions():
            self.groupe_profils.removeAction(action)
        for nom in [None] + [p.nom for p in self.profils]:
            action = self.menu_profil_actif.addAction(nom or "Aucun")
            action.setCheckable(True)
            action.setChecked(nom == self.nom_profil_actif)
            action.triggered.connect(lambda _=False, n=nom: self.choisir_profil_actif(n))
            self.groupe_profils.addAction(action)
        self.action_appliquer_profil.setEnabled(self.texte_charge and self.profil_actif() is not None)

    def garder_profils(self, profils, actif):
        """Écrit les profils sur le PC. Renvoie False (et le dit) si c'est impossible."""
        if self.erreur_profils is not None:
            QMessageBox.critical(
                self, "Profils non enregistrés",
                f"Le fichier des profils est abîmé, il n'est pas écrasé :\n{self.erreur_profils}",
            )
            return False
        if self.chemin_profils is not None:
            try:
                ecrire_profils(self.chemin_profils, profils, actif)
            except ErreurProfil as e:
                QMessageBox.critical(self, "Profils non enregistrés", str(e))
                return False
        self.profils, self.nom_profil_actif = profils, actif
        self.maj_profils()
        self.habitudes_sortie()
        return True

    def choisir_profil_actif(self, nom):
        """Le profil actif sert aux prochains textes. Le travail affiché ne change pas."""
        if not self.garder_profils(self.profils, nom):
            self.maj_profils()

    def gerer_profils(self):
        def depuis_le_travail(nom):
            return profil_du_travail(nom, self.zone.document(), self.mise_en_page, self.police_defaut, self.profil_actif())

        du_travail = depuis_le_travail if self.texte_charge else None
        dialogue = DialogueProfils(self, self.profils, self.nom_profil_actif, self.police_defaut or self.font().family(),
                                   du_travail)
        if dialogue.exec():
            self.garder_profils(dialogue.profils, dialogue.actif)

    def appliquer_profil_actif(self):
        """Met les réglages du profil actif sur tout le travail, en un seul pas d'Annuler."""
        profil = self.profil_actif()
        if not self.texte_charge or profil is None:
            return
        avant = self.etat_actuel()
        try:
            self.mise_en_page = appliquer_profil(self.zone.document(), profil, self.police_defaut)
        except ErreurProfil as e:
            QMessageBox.critical(self, "Profil non appliqué", str(e))
            return
        self.info_page.setText(self.mise_en_page.resume())
        self.retenir(avant)
        self.zone.viewport().update()
        self.montrer_forme()

    def showEvent(self, evenement):
        super().showEvent(evenement)
        if self.erreur_profils is not None and not getattr(self, "_erreur_profils_dite", False):
            self._erreur_profils_dite = True
            QMessageBox.warning(
                self, "Profils illisibles",
                f"{self.erreur_profils}\n\nAucun profil n'est chargé. Le fichier n'est pas modifié.",
            )

    # ---------- Mode CSS ----------

    def basculer_css(self, actif):
        if actif and self.texte_charge:
            self.panneau_css.show()
            self.relire_css()
        else:
            self.panneau_css.hide()

    def panneau_css_visible(self, visible):
        """Le panneau fermé par sa croix décoche « Mode CSS »."""
        self.action_css.setChecked(visible)

    def relire_css(self):
        """Remet dans le panneau le CSS des réglages actuels."""
        if not self.texte_charge:
            return
        self.panneau_css.montrer_css(vers_css(self.zone.document(), self.mise_en_page, self.police_defaut))
        self.panneau_css.dire("CSS des réglages actuels.")

    def maj_css(self):
        """Après un changement (menus, barres, Annuler…) : le CSS suit, sauf s'il a été modifié sans être appliqué."""
        if not self.texte_charge or not self.panneau_css.isVisible():
            return
        if self.panneau_css.modifie():
            self.panneau_css.dire(
                "Les réglages ont changé. Votre CSS n'est pas appliqué : « Appliquer » ou « Relire ».", erreur=True
            )
            return
        self.relire_css()

    def appliquer_css(self):
        """Bouton « Appliquer » : un seul pas d'Annuler. Rien ne change si le CSS est faux."""
        if not self.texte_charge:
            return
        avant = self.etat_actuel()
        try:
            page, sans_bloc = appliquer_css(
                self.zone.document(), self.mise_en_page, self.police_defaut, self.panneau_css.editeur.toPlainText()
            )
        except ErreurCss as e:
            self.panneau_css.dire(f"Rien n'est appliqué. {e}", erreur=True)
            m = re.match(r"Ligne (\d+)", str(e))
            if m:
                bloc = self.panneau_css.editeur.document().findBlockByNumber(int(m.group(1)) - 1)
                curseur = self.panneau_css.editeur.textCursor()
                curseur.setPosition(bloc.position())
                self.panneau_css.editeur.setTextCursor(curseur)
            return
        self.mise_en_page = page
        self.info_page.setText(page.resume())
        self.panneau_css.editeur.document().setModified(False)
        self.retenir(avant)
        self.relire_css()
        message = "CSS appliqué."
        if sans_bloc:
            message += " Sans effet (aucun paragraphe) : " + ", ".join(sans_bloc) + "."
        self.panneau_css.dire(message)
        self.zone.viewport().update()
        self.montrer_forme()

    # ---------- Annuler / Rétablir (mise en forme seulement) ----------

    def etat_actuel(self):
        return etat(self.zone.document(), self.mise_en_page)

    def retenir(self, avant):
        """Garde l'état d'avant un choix de mise en forme (rien si rien n'a changé)."""
        self.historique.noter(avant, self.etat_actuel())
        self.maj_historique()
        self.maj_css()

    def vider_historique(self):
        self.historique.vider()
        self.maj_historique()

    def maj_historique(self):
        self.action_annuler.setEnabled(self.texte_charge and self.historique.peut_annuler())
        self.action_retablir.setEnabled(self.texte_charge and self.historique.peut_retablir())

    def annuler(self):
        if self.texte_charge:
            self.remettre_etat(self.historique.annuler(self.etat_actuel()))

    def retablir(self):
        if self.texte_charge:
            self.remettre_etat(self.historique.retablir(self.etat_actuel()))

    def remettre_etat(self, cible):
        if cible is None:
            return
        position = self.zone.textCursor().position()
        self.mise_en_page = remettre(self.zone.document(), cible)
        self.info_page.setText(self.mise_en_page.resume())
        curseur = self.zone.textCursor()
        curseur.setPosition(min(position, self.zone.document().characterCount() - 1))
        self.zone.setTextCursor(curseur)
        self.zone.viewport().update()
        self.montrer_forme()
        self.maj_historique()
        self.maj_css()


A_PROPOS = (
    "<b>Finalisation Marie</b><br><br>"
    "Prend la sortie FINAL de Marie (texte + ordre) et la met en forme : "
    "ordre de lecture, police, paragraphes, rôles, page, modèles, profils.<br>"
    "Sortie : PDF, ODT (LibreOffice) et fichier de travail .msb.<br><br>"
    "<b>Le texte de Marie n'est jamais modifié</b> : il est seulement remis dans l'ordre et mis en forme.<br><br>"
    "Auteur : law379 (https://github.com/law379)<br>"
    "Licence PolyForm Noncommercial 1.0.0 : usage commercial seulement avec une licence accordée par l'auteur."
)


def remplir(document, paragraphes, police):
    """Met le texte de Marie dans le document, avec le rôle de départ."""
    depart = format_texte_role(ROLE_DEFAUT, police)
    para = format_bloc_role(ROLE_DEFAUT)
    curseur = QTextCursor(document)
    for i, p in enumerate(paragraphes):
        if i > 0:
            curseur.insertBlock()
        curseur.setBlockFormat(para)
        curseur.insertText(p.replace("\n", RETOUR_INTERNE), depart)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Finalisation Marie")
    try:
        chemin_profils = fichier_profils()
    except ErreurProfil as e:
        QMessageBox.warning(None, "Profils", str(e))
        chemin_profils = None
    fenetre = Fenetre(chemin_profils)
    fenetre.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

"""PAGE : groupes 4, 5, 6b, 6c — format, orientation, marges (et miroir), en-tête, pied de page,
table des matières (voir `app/sommaire.py`), aperçu.

Les réglages de page valent pour tout le document.
Le saut de page (« Nouvelle page ») est un réglage de paragraphe : voir `app/forme.py`.
L'en-tête et le pied de page sont des textes de l'utilisateur, pas de Marie.
"""

from dataclasses import dataclass

from PySide6.QtCore import QMarginsF, QPointF, QRectF, QSizeF, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPageLayout, QPageSize, QPainter
from PySide6.QtPrintSupport import QPrinter, QPrintPreviewDialog, QPrintPreviewWidget
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QRadioButton,
    QVBoxLayout,
)

from app.champs import ChampDecimal, ChampEntier
from app.position import preparer
from app.sommaire import PLACES_SOMMAIRE, ajouter_sommaire

# nom affiché : (largeur, hauteur) en cm, en portrait
FORMATS = {
    "A4": (21.0, 29.7),
    "A5": (14.8, 21.0),
    "Lettre US": (21.59, 27.94),
    "Livre (13 × 20 cm)": (13.0, 20.0),
}
MARGE_MAX = 10.0  # cm
COLONNES_MAX = 3

# clé : nom affiché
POSITIONS_NUMERO = {
    "aucun": "Aucun",
    "bas_centre": "En bas au centre",
    "bas_droite": "En bas à droite",
    "haut_droite": "En haut à droite",
}
STYLES_NUMERO = {"simple": "1", "page": "Page 1", "total": "1 / 12"}
TAILLE_ENTETE = 9  # pt


@dataclass
class MiseEnPage:
    format: str = "A4"
    paysage: bool = False
    haut: float = 2.5  # cm
    bas: float = 2.5
    gauche: float = 2.5
    droite: float = 2.5
    entete: str = ""
    pied: str = ""
    numero: str = "aucun"
    style_numero: str = "simple"
    rien_premiere_page: bool = False
    miroir: bool = False  # livre : gauche = intérieur, droite = extérieur
    sommaire: str = "aucun"  # table des matières : aucun, debut, apres_premiere
    sommaire_titres_seuls: bool = False
    # Sortie ODT seulement (Qt ne sait pas les montrer à l'aperçu ni dans le PDF) :
    colonnes: int = 1  # 1, 2 ou 3
    cesure: bool = False  # coupure des mots en fin de ligne
    eviter_lignes_seules: bool = True  # pas de ligne seule en haut ou en bas de page

    def resume(self):
        orientation = "paysage" if self.paysage else "portrait"
        marges = {self.haut, self.bas, self.gauche, self.droite}
        if len(marges) == 1:
            texte_marges = f"marges {self.haut:g} cm"
        else:
            texte_marges = f"marges {self.haut:g} / {self.bas:g} / {self.gauche:g} / {self.droite:g} cm"
        texte = f"Page : {self.format}, {orientation}, {texte_marges}".replace(".", ",")
        if self.miroir:
            texte += " (miroir)"
        extras = []
        if self.entete:
            extras.append("en-tête")
        if self.pied:
            extras.append("pied de page")
        if self.numero != "aucun":
            extras.append("numéros " + POSITIONS_NUMERO[self.numero].lower())
        if self.sommaire != "aucun":
            extras.append("table des matières " + PLACES_SOMMAIRE[self.sommaire].lower())
        if self.colonnes > 1:
            extras.append(f"{self.colonnes} colonnes (ODT)")
        if self.cesure:
            extras.append("césure (ODT)")
        if extras:
            texte += " ; " + ", ".join(extras)
        return texte


def texte_numero(style, n, total):
    if style == "simple":
        return str(n)
    if style == "page":
        return f"Page {n}"
    if style == "total":
        return f"{n} / {total}"
    raise ValueError(f"Style de numéro inconnu : {style}")


def elements_de_page(mp, n, total):
    """Textes à placer dans les marges de la page n : {(haut|bas, gauche|centre|droite): texte}."""
    if mp.numero not in POSITIONS_NUMERO:
        raise ValueError(f"Position de numéro inconnue : {mp.numero}")
    if n == 1 and mp.rien_premiere_page:
        return {}
    places = {}
    if mp.entete:
        places[("haut", "centre")] = mp.entete
    if mp.pied:
        places[("bas", "centre")] = mp.pied
    if mp.numero != "aucun":
        cote, colonne = {"bas_centre": ("bas", "centre"), "bas_droite": ("bas", "droite"), "haut_droite": ("haut", "droite")}[
            mp.numero
        ]
        numero = texte_numero(mp.style_numero, n, total)
        if (cote, colonne) in places:  # pied de page et numéro au même endroit
            places[(cote, colonne)] += "   —   " + numero
        else:
            places[(cote, colonne)] = numero
    return places


def decalage_miroir_cm(mp, n):
    """Décalage horizontal de la page n (en cm) pour les marges en miroir.

    Page impaire (à droite dans un livre) : intérieur à gauche, rien à décaler.
    Page paire (à gauche) : intérieur à droite, le texte se décale de (extérieur - intérieur).
    """
    if not mp.miroir or n % 2 == 1:
        return 0.0
    return mp.droite - mp.gauche


def marge_cote_qt(mp):
    """Marges gauche et droite données à Qt (cm).

    En miroir, le texte des pages paires glisse vers la gauche : Qt reçoit la plus petite
    des deux marges des deux côtés, sinon l'aperçu grise le texte qui passe dans sa marge.
    Le vrai placement est fait dans `imprimer`.
    """
    if mp.miroir:
        m = min(mp.gauche, mp.droite)
        return m, m
    return mp.gauche, mp.droite


def zone_texte_cm(mp):
    """(largeur, hauteur) de la zone de texte en cm. ValueError si les marges sont trop grandes."""
    if mp.format not in FORMATS:
        raise ValueError(f"Format de page inconnu : {mp.format}")
    largeur, hauteur = FORMATS[mp.format]
    if mp.paysage:
        largeur, hauteur = hauteur, largeur
    largeur -= mp.gauche + mp.droite
    hauteur -= mp.haut + mp.bas
    if largeur <= 0 or hauteur <= 0:
        raise ValueError("Mise en page refusée : marges trop grandes pour ce format.")
    return largeur, hauteur


def mise_en_page_qt(mp):
    """QPageLayout de Qt à partir d'une MiseEnPage."""
    if mp.format not in FORMATS:
        raise ValueError(f"Format de page inconnu : {mp.format}")
    largeur, hauteur = FORMATS[mp.format]
    taille = QPageSize(QSizeF(largeur * 10, hauteur * 10), QPageSize.Unit.Millimeter, mp.format)
    orientation = QPageLayout.Orientation.Landscape if mp.paysage else QPageLayout.Orientation.Portrait
    gauche, droite = marge_cote_qt(mp)
    marges = QMarginsF(gauche * 10, mp.haut * 10, droite * 10, mp.bas * 10)
    return QPageLayout(taille, orientation, marges, QPageLayout.Unit.Millimeter)


def imprimante(mp):
    """Imprimante virtuelle réglée sur la mise en page (pour l'aperçu)."""
    p = QPrinter(QPrinter.PrinterMode.HighResolution)
    if not p.setPageLayout(mise_en_page_qt(mp)):
        raise ValueError("Mise en page refusée : marges trop grandes pour ce format.")
    zone = p.pageLayout().paintRect(QPageLayout.Unit.Millimeter)
    if zone.width() <= 0 or zone.height() <= 0:
        raise ValueError("Mise en page refusée : marges trop grandes pour ce format.")
    zone_texte_cm(mp)  # même refus si la zone de texte (marges vraies) est vide
    return p


def taille_page_doc(mp, dpi):
    """Taille d'une page de texte pour le document Qt (px à `dpi`)."""
    largeur, hauteur = zone_texte_cm(mp)
    return QSizeF(largeur / 2.54 * dpi, hauteur / 2.54 * dpi)


def imprimer(document, imp, mp):
    """Met le document en pages sur l'imprimante, avec en-tête, pied de page et numéros.

    Les pages sont dessinées une par une : Qt n'ajoute ni ses marges de 2 cm ni ses numéros.
    """
    copie = document.clone()
    copie.setDocumentMargin(0)
    # Un saut de page sur le tout premier paragraphe donne une page 1 vide (couverture) : voulu.
    ecran = QGuiApplication.primaryScreen()
    dpi = ecran.logicalDotsPerInch() if ecran else 96
    page_doc = taille_page_doc(mp, dpi)
    copie.setPageSize(page_doc)
    ajouter_sommaire(copie, mp.sommaire, mp.sommaire_titres_seuls, copie.defaultFont().family())
    preparer(copie, page_doc.height())  # lignes vides, position sur la page
    total = copie.pageCount()

    sx = imp.logicalDpiX() / dpi
    sy = imp.logicalDpiY() / dpi
    largeur = page_doc.width() * sx
    hauteur = page_doc.height() * sy
    marge_haut = mp.haut / 2.54 * imp.logicalDpiY()
    marge_bas = mp.bas / 2.54 * imp.logicalDpiY()

    peintre = QPainter()
    if not peintre.begin(imp):
        raise ValueError("Impossible de dessiner les pages.")
    try:
        police = peintre.font()
        police.setPointSize(TAILLE_ENTETE)
        for n in range(1, total + 1):
            if n > 1:
                imp.newPage()
            peintre.save()
            # Qt dessine à partir de sa marge gauche (`marge_cote_qt`) : on va jusqu'à la vraie marge.
            decalage = mp.gauche - marge_cote_qt(mp)[0] + decalage_miroir_cm(mp, n)
            peintre.translate(QPointF(decalage / 2.54 * imp.logicalDpiX(), 0))
            # Le texte de la page n
            peintre.save()
            peintre.scale(sx, sy)
            peintre.translate(QPointF(0, -(n - 1) * page_doc.height()))
            # Hauteur - 1 px : un paragraphe qui commence la page suivante est parfois placé
            # une fraction de pixel trop tôt ; sans cela il serait aussi dessiné (caché) ici.
            zone_page = QRectF(0, (n - 1) * page_doc.height(), page_doc.width(), page_doc.height() - 1)
            copie.drawContents(peintre, zone_page)
            peintre.restore()
            # En-tête, pied de page, numéro : au milieu des marges haute et basse
            peintre.save()
            peintre.setFont(police)
            for (cote, colonne), texte in elements_de_page(mp, n, total).items():
                if cote == "haut":
                    cadre = QRectF(0, -marge_haut, largeur, marge_haut)
                else:
                    cadre = QRectF(0, hauteur, largeur, marge_bas)
                alignement = {
                    "gauche": Qt.AlignmentFlag.AlignLeft,
                    "centre": Qt.AlignmentFlag.AlignHCenter,
                    "droite": Qt.AlignmentFlag.AlignRight,
                }[colonne]
                peintre.drawText(cadre, int(alignement | Qt.AlignmentFlag.AlignVCenter), texte)
            peintre.restore()
            peintre.restore()  # décalage miroir
    finally:
        peintre.end()
    return total


def preparer_apercu(parent, document, mp):
    """Fenêtre d'aperçu des vraies pages, grande et redimensionnable.

    Renvoie (dialogue, imprimante, vue) : garder l'imprimante tant que l'aperçu est ouvert (sinon plantage).
    """
    imp = imprimante(mp)
    dialogue = QPrintPreviewDialog(imp, parent)
    dialogue.setWindowTitle("Aperçu")
    # Boutons agrandir / réduire, et grande taille de départ.
    dialogue.setWindowFlags(
        dialogue.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint | Qt.WindowType.WindowCloseButtonHint
    )
    dialogue.setSizeGripEnabled(True)
    ecran = QGuiApplication.primaryScreen()
    if ecran is not None:
        zone = ecran.availableGeometry()
        dialogue.resize(int(zone.width() * 0.9), int(zone.height() * 0.9))
    dialogue.paintRequested.connect(lambda p: imprimer(document, p, mp))
    vue = dialogue.findChild(QPrintPreviewWidget)
    if mp.miroir and vue is not None:
        # Pages en vis-à-vis, comme un livre ouvert : page 1 seule à droite, puis 2 | 3, 4 | 5…
        # Réglé juste après l'ouverture, sinon la fenêtre revient à une seule page.
        def vis_a_vis():
            vue.setViewMode(QPrintPreviewWidget.ViewMode.FacingPagesView)
            vue.fitInView()

        QTimer.singleShot(0, vis_a_vis)
    return dialogue, imp, vue


def montrer_apercu(parent, document, mp):
    """Ouvre l'aperçu des vraies pages."""
    dialogue, imp, _ = preparer_apercu(parent, document, mp)
    dialogue.exec()


class DialogueMiseEnPage(QDialog):
    """Fenêtre « Mise en page » : format, orientation, marges, en-tête et pied de page."""

    def __init__(self, parent, mp):
        super().__init__(parent)
        self.setWindowTitle("Mise en page")

        self.choix_format = QComboBox()
        self.choix_format.addItems(list(FORMATS))
        self.choix_format.setCurrentText(mp.format)

        self.portrait = QRadioButton("Portrait")
        self.paysage = QRadioButton("Paysage")
        groupe = QButtonGroup(self)
        groupe.addButton(self.portrait)
        groupe.addButton(self.paysage)
        (self.paysage if mp.paysage else self.portrait).setChecked(True)
        orientation = QHBoxLayout()
        orientation.addWidget(self.portrait)
        orientation.addWidget(self.paysage)

        self.marges = {}
        self.etiquettes = {}
        formulaire = QFormLayout()
        formulaire.addRow("Format", self.choix_format)
        formulaire.addRow("Orientation", orientation)
        for cle, nom in (("haut", "Marge haut"), ("bas", "Marge bas"), ("gauche", "Marge gauche"), ("droite", "Marge droite")):
            champ = ChampDecimal(0, MARGE_MAX, 0.1, 2, " cm", nom)
            champ.setValue(getattr(mp, cle))
            self.marges[cle] = champ
            self.etiquettes[cle] = QLabel(nom)
            formulaire.addRow(self.etiquettes[cle], champ)
        self.miroir = QCheckBox("Marges en miroir (livre : intérieur / extérieur)")
        self.miroir.setChecked(mp.miroir)
        self.miroir.toggled.connect(self.nommer_marges)
        formulaire.addRow(self.miroir)
        self.nommer_marges(mp.miroir)

        # En-tête et pied de page
        self.entete = QLineEdit(mp.entete)
        self.entete.setPlaceholderText("Vide : pas d'en-tête")
        self.pied = QLineEdit(mp.pied)
        self.pied.setPlaceholderText("Vide : pas de pied de page")
        self.choix_numero = QComboBox()
        for cle, nom in POSITIONS_NUMERO.items():
            self.choix_numero.addItem(nom, cle)
        self.choix_numero.setCurrentIndex(self.choix_numero.findData(mp.numero))
        self.choix_style = QComboBox()
        for cle, nom in STYLES_NUMERO.items():
            self.choix_style.addItem(nom, cle)
        self.choix_style.setCurrentIndex(self.choix_style.findData(mp.style_numero))
        self.rien_premiere = QCheckBox("Pas d'en-tête, de pied ni de numéro sur la première page")
        self.rien_premiere.setChecked(mp.rien_premiere_page)

        self.choix_sommaire = QComboBox()
        for cle, nom in PLACES_SOMMAIRE.items():
            self.choix_sommaire.addItem(nom, cle)
        self.choix_sommaire.setCurrentIndex(self.choix_sommaire.findData(mp.sommaire))
        self.titres_seuls = QCheckBox("Titres seulement (sans les sous-titres)")
        self.titres_seuls.setChecked(mp.sommaire_titres_seuls)
        cadre_sommaire = QGroupBox("Table des matières")
        f3 = QFormLayout(cadre_sommaire)
        f3.addRow("Place", self.choix_sommaire)
        f3.addRow(self.titres_seuls)

        # Sortie ODT seulement
        self.colonnes = ChampEntier(1, COLONNES_MAX, "", "Nombre de colonnes (ODT seulement)")
        self.colonnes.setValue(mp.colonnes)
        self.cesure = QCheckBox("Césure : couper les mots en fin de ligne")
        self.cesure.setChecked(mp.cesure)
        self.lignes_seules = QCheckBox("Éviter une ligne seule en haut ou en bas de page")
        self.lignes_seules.setChecked(mp.eviter_lignes_seules)
        cadre_odt = QGroupBox("Sortie ODT seulement (pas visible à l'aperçu ni dans le PDF)")
        f4 = QFormLayout(cadre_odt)
        f4.addRow("Colonnes", self.colonnes)
        f4.addRow(self.cesure)
        f4.addRow(self.lignes_seules)

        cadre = QGroupBox("En-tête et pied de page")
        f2 = QFormLayout(cadre)
        f2.addRow("En-tête", self.entete)
        f2.addRow("Pied de page", self.pied)
        f2.addRow("Numéro de page", self.choix_numero)
        f2.addRow("Style du numéro", self.choix_style)
        f2.addRow(self.rien_premiere)

        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)

        plan = QVBoxLayout(self)
        plan.addLayout(formulaire)
        plan.addWidget(cadre)
        plan.addWidget(cadre_sommaire)
        plan.addWidget(cadre_odt)
        plan.addWidget(boutons)

    def nommer_marges(self, miroir):
        self.etiquettes["gauche"].setText("Marge intérieure" if miroir else "Marge gauche")
        self.etiquettes["droite"].setText("Marge extérieure" if miroir else "Marge droite")

    def valeur(self):
        return MiseEnPage(
            format=self.choix_format.currentText(),
            paysage=self.paysage.isChecked(),
            entete=self.entete.text(),
            pied=self.pied.text(),
            numero=self.choix_numero.currentData(),
            style_numero=self.choix_style.currentData(),
            rien_premiere_page=self.rien_premiere.isChecked(),
            miroir=self.miroir.isChecked(),
            sommaire=self.choix_sommaire.currentData(),
            sommaire_titres_seuls=self.titres_seuls.isChecked(),
            colonnes=self.colonnes.value(),
            cesure=self.cesure.isChecked(),
            eviter_lignes_seules=self.lignes_seules.isChecked(),
            **{cle: champ.value() for cle, champ in self.marges.items()},
        )

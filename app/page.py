"""PAGE : groupe 4 — format, orientation, marges, aperçu.

Les réglages de page valent pour tout le document.
Le saut de page (« Nouvelle page ») est un réglage de paragraphe : voir `app/forme.py`.
"""

from dataclasses import dataclass

from PySide6.QtCore import QMarginsF, QSizeF
from PySide6.QtGui import QGuiApplication, QPageLayout, QPageSize
from PySide6.QtPrintSupport import QPrinter, QPrintPreviewDialog
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QRadioButton,
    QVBoxLayout,
)

from app.champs import ChampDecimal

# nom affiché : (largeur, hauteur) en cm, en portrait
FORMATS = {
    "A4": (21.0, 29.7),
    "A5": (14.8, 21.0),
    "Lettre US": (21.59, 27.94),
    "Livre (13 × 20 cm)": (13.0, 20.0),
}
MARGE_MAX = 10.0  # cm


@dataclass
class MiseEnPage:
    format: str = "A4"
    paysage: bool = False
    haut: float = 2.5  # cm
    bas: float = 2.5
    gauche: float = 2.5
    droite: float = 2.5

    def resume(self):
        orientation = "paysage" if self.paysage else "portrait"
        marges = {self.haut, self.bas, self.gauche, self.droite}
        if len(marges) == 1:
            texte_marges = f"marges {self.haut:g} cm"
        else:
            texte_marges = f"marges {self.haut:g} / {self.bas:g} / {self.gauche:g} / {self.droite:g} cm"
        return f"Page : {self.format}, {orientation}, {texte_marges}".replace(".", ",")


def mise_en_page_qt(mp):
    """QPageLayout de Qt à partir d'une MiseEnPage."""
    if mp.format not in FORMATS:
        raise ValueError(f"Format de page inconnu : {mp.format}")
    largeur, hauteur = FORMATS[mp.format]
    taille = QPageSize(QSizeF(largeur * 10, hauteur * 10), QPageSize.Unit.Millimeter, mp.format)
    orientation = QPageLayout.Orientation.Landscape if mp.paysage else QPageLayout.Orientation.Portrait
    marges = QMarginsF(mp.gauche * 10, mp.haut * 10, mp.droite * 10, mp.bas * 10)
    return QPageLayout(taille, orientation, marges, QPageLayout.Unit.Millimeter)


def imprimante(mp):
    """Imprimante virtuelle réglée sur la mise en page (pour l'aperçu)."""
    p = QPrinter(QPrinter.PrinterMode.HighResolution)
    if not p.setPageLayout(mise_en_page_qt(mp)):
        raise ValueError("Mise en page refusée : marges trop grandes pour ce format.")
    return p


def imprimer(document, imp):
    """Met le document en pages selon la mise en page de l'imprimante.

    Sans ce réglage, Qt ajouterait ses propres marges de 2 cm et des numéros de page.
    """
    copie = document.clone()
    copie.setDocumentMargin(0)
    ecran = QGuiApplication.primaryScreen()
    dpi = ecran.logicalDotsPerInch() if ecran else 96
    zone = imp.pageLayout().paintRect(QPageLayout.Unit.Inch)
    copie.setPageSize(QSizeF(zone.width() * dpi, zone.height() * dpi))
    copie.print_(imp)


def montrer_apercu(parent, document, mp):
    """Ouvre l'aperçu des vraies pages."""
    # Garder une référence à l'imprimante tant que l'aperçu est ouvert (sinon plantage).
    imp = imprimante(mp)
    dialogue = QPrintPreviewDialog(imp, parent)
    dialogue.setWindowTitle("Aperçu")
    dialogue.paintRequested.connect(lambda p: imprimer(document, p))
    dialogue.exec()


class DialogueMiseEnPage(QDialog):
    """Fenêtre « Mise en page » : format, orientation, marges."""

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
        formulaire = QFormLayout()
        formulaire.addRow("Format", self.choix_format)
        formulaire.addRow("Orientation", orientation)
        for cle, nom in (("haut", "Marge haut"), ("bas", "Marge bas"), ("gauche", "Marge gauche"), ("droite", "Marge droite")):
            champ = ChampDecimal(0, MARGE_MAX, 0.1, 2, " cm", nom)
            champ.setValue(getattr(mp, cle))
            self.marges[cle] = champ
            formulaire.addRow(nom, champ)

        boutons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        boutons.button(QDialogButtonBox.StandardButton.Cancel).setText("Annuler")
        boutons.accepted.connect(self.accept)
        boutons.rejected.connect(self.reject)

        plan = QVBoxLayout(self)
        plan.addLayout(formulaire)
        plan.addWidget(boutons)

    def valeur(self):
        return MiseEnPage(
            format=self.choix_format.currentText(),
            paysage=self.paysage.isChecked(),
            **{cle: champ.value() for cle, champ in self.marges.items()},
        )

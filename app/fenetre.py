"""FENETRE : interface.

Bouton Entrée : choisir le texte puis l'ordre.
Bouton Sortie : choisir le dossier (rien n'est écrit pour l'instant).
Bouton Annuler le travail : tout remettre à zéro, sans sauvegarder.
Barre Police : s'applique à la sélection, ou au paragraphe entier sans sélection.
Affichage : le texte dans l'ordre de lecture, ou la liste des erreurs.
"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QFont, QTextBlockFormat, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFontComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from app.forme import TAILLE_MAX, TAILLE_MIN, FormePolice, format_partiel, format_qt, lire_forme
from app.lecture import charger

# Retour à la ligne à l'intérieur d'un paragraphe (poème) :
# garde le paragraphe en un seul bloc d'affichage.
RETOUR_INTERNE = " "
ESPACE_ENTRE_PARAGRAPHES = 12


class Fenetre(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Finalisation Marie")
        self.resize(900, 700)
        self.dossier_sortie = None
        self.texte_charge = False
        self.police_defaut = ""

        self.bouton_entree = QPushButton("Entrée")
        self.bouton_sortie = QPushButton("Sortie")
        self.bouton_entree.clicked.connect(self.choisir_entree)
        self.bouton_sortie.clicked.connect(self.choisir_sortie)
        self.bouton_annuler = QPushButton("Annuler le travail")
        self.bouton_annuler.clicked.connect(self.annuler_travail)

        self.info_entree = QLabel("Entrée : aucun fichier choisi.")
        self.info_sortie = QLabel("Sortie : aucun dossier choisi.")
        self.info_entree.setWordWrap(True)
        self.info_sortie.setWordWrap(True)

        self.barre_police = self.creer_barre_police()

        self.zone = QTextEdit()
        self.zone.setReadOnly(True)
        self.zone.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        self.zone.cursorPositionChanged.connect(self.montrer_forme)
        self.zone.selectionChanged.connect(self.montrer_forme)

        boutons = QHBoxLayout()
        boutons.addWidget(self.bouton_entree)
        boutons.addWidget(self.bouton_sortie)
        boutons.addWidget(self.bouton_annuler)
        boutons.addStretch()

        plan = QVBoxLayout()
        plan.addLayout(boutons)
        plan.addWidget(self.info_entree)
        plan.addWidget(self.info_sortie)
        plan.addWidget(self.barre_police)
        plan.addWidget(self.zone)

        centre = QWidget()
        centre.setLayout(plan)
        self.setCentralWidget(centre)
        self.barre_police.setEnabled(False)

    # ---------- Barre Police ----------

    def creer_barre_police(self):
        barre = QToolBar("Police")

        self.choix_police = QFontComboBox()
        self.choix_police.currentFontChanged.connect(lambda f: self.changer("police", f.family()))
        barre.addWidget(self.choix_police)

        self.choix_taille = QSpinBox()
        self.choix_taille.setRange(TAILLE_MIN, TAILLE_MAX)
        self.choix_taille.setSuffix(" pt")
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

    def montrer_forme(self):
        """Met la barre à jour selon le texte sous le curseur."""
        if not self.texte_charge:
            return
        forme = lire_forme(self.zone.currentCharFormat(), self.police_defaut)
        widgets = [self.choix_police, self.choix_taille, *self.actions_style.values()]
        for w in widgets:
            w.blockSignals(True)
        self.choix_police.setCurrentFont(QFont(forme.police))
        self.choix_taille.setValue(forme.taille)
        for champ, action in self.actions_style.items():
            action.setChecked(getattr(forme, champ))
        for w in widgets:
            w.blockSignals(False)

    def changer(self, champ, valeur):
        """Applique un outil à la sélection, ou au paragraphe entier sans sélection."""
        if not self.texte_charge:
            return
        curseur = self.zone.textCursor()
        if not curseur.hasSelection():
            curseur.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            curseur.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        curseur.mergeCharFormat(format_partiel(champ, valeur))
        self.zone.setFocus()

    # ---------- Entrée / affichage ----------

    def choisir_entree(self):
        texte, _ = QFileDialog.getOpenFileName(
            self, "Choisir le texte (texte.txt ou <nom>_FINAL.txt)", "", "Texte (*.txt)"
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
        paragraphes, erreurs = charger(texte, ordre)
        self.texte_charge = False
        self.barre_police.setEnabled(False)
        if erreurs:
            self.zone.setPlainText(
                "ERREURS — le texte n'est pas affiché :\n\n" + "\n".join(f"• {e}" for e in erreurs)
            )
            return

        self.zone.clear()
        self.police_defaut = self.zone.document().defaultFont().family()
        depart = format_qt(FormePolice(police=self.police_defaut))
        espace = QTextBlockFormat()
        espace.setBottomMargin(ESPACE_ENTRE_PARAGRAPHES)
        curseur = QTextCursor(self.zone.document())
        for i, p in enumerate(paragraphes):
            if i > 0:
                curseur.insertBlock()
            curseur.setBlockFormat(espace)
            curseur.insertText(p.replace("\n", RETOUR_INTERNE), depart)

        self.texte_charge = True
        self.barre_police.setEnabled(True)
        self.zone.moveCursor(QTextCursor.MoveOperation.Start)
        self.montrer_forme()

    def choisir_sortie(self):
        dossier = QFileDialog.getExistingDirectory(self, "Choisir le dossier de sortie")
        if dossier:
            self.dossier_sortie = dossier
            self.info_sortie.setText(f"Sortie : {dossier}")

    def annuler_travail(self):
        self.dossier_sortie = None
        self.texte_charge = False
        self.barre_police.setEnabled(False)
        self.info_entree.setText("Entrée : aucun fichier choisi.")
        self.info_sortie.setText("Sortie : aucun dossier choisi.")
        self.zone.clear()


def main():
    app = QApplication(sys.argv)
    fenetre = Fenetre()
    fenetre.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

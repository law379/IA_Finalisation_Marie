"""FENETRE : interface.

Bouton Entrée : choisir le texte puis l'ordre.
Bouton Sortie : choisir le dossier (rien n'est écrit pour l'instant).
Bouton Annuler le travail : tout remettre à zéro, sans sauvegarder.
Barre Police : s'applique au paragraphe où se trouve le curseur.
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

from app.forme import TAILLE_MAX, TAILLE_MIN, FormePolice, format_qt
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
        self.formes = []  # une FormePolice par paragraphe, dans l'ordre de lecture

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

    def paragraphe_courant(self):
        """Numéro du paragraphe où est le curseur, ou None."""
        if not self.formes:
            return None
        n = self.zone.textCursor().blockNumber()
        if 0 <= n < len(self.formes):
            return n
        return None

    def montrer_forme(self):
        """Met la barre à jour selon le paragraphe sous le curseur."""
        n = self.paragraphe_courant()
        if n is None:
            return
        forme = self.formes[n]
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
        """Applique un outil au paragraphe entier sous le curseur."""
        n = self.paragraphe_courant()
        if n is None:
            return
        setattr(self.formes[n], champ, valeur)
        self.appliquer(n)

    def appliquer(self, n):
        bloc = self.zone.document().findBlockByNumber(n)
        curseur = QTextCursor(bloc)
        curseur.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        curseur.setCharFormat(format_qt(self.formes[n]))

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
        self.formes = []
        self.barre_police.setEnabled(False)
        if erreurs:
            self.zone.setPlainText(
                "ERREURS — le texte n'est pas affiché :\n\n" + "\n".join(f"• {e}" for e in erreurs)
            )
            return

        self.zone.clear()
        police = self.zone.document().defaultFont().family()
        espace = QTextBlockFormat()
        espace.setBottomMargin(ESPACE_ENTRE_PARAGRAPHES)
        curseur = QTextCursor(self.zone.document())
        for i, p in enumerate(paragraphes):
            if i > 0:
                curseur.insertBlock()
            curseur.setBlockFormat(espace)
            curseur.insertText(p.replace("\n", RETOUR_INTERNE))
            self.formes.append(FormePolice(police=police))
        for n in range(len(self.formes)):
            self.appliquer(n)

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
        self.formes = []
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

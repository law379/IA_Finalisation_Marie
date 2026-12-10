"""FENETRE : interface de l'étape 1.

Bouton Entrée : choisir le texte puis l'ordre.
Bouton Sortie : choisir le dossier (rien n'est écrit pour l'instant).
Affichage : le texte dans l'ordre de lecture, ou la liste des erreurs.
"""

import sys

from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.lecture import charger


class Fenetre(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Finalisation Marie")
        self.resize(900, 700)
        self.dossier_sortie = None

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

        self.zone = QPlainTextEdit()
        self.zone.setReadOnly(True)

        boutons = QHBoxLayout()
        boutons.addWidget(self.bouton_entree)
        boutons.addWidget(self.bouton_sortie)
        boutons.addWidget(self.bouton_annuler)
        boutons.addStretch()

        plan = QVBoxLayout()
        plan.addLayout(boutons)
        plan.addWidget(self.info_entree)
        plan.addWidget(self.info_sortie)
        plan.addWidget(self.zone)

        centre = QWidget()
        centre.setLayout(plan)
        self.setCentralWidget(centre)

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
        if erreurs:
            self.zone.setPlainText(
                "ERREURS — le texte n'est pas affiché :\n\n" + "\n".join(f"• {e}" for e in erreurs)
            )
        else:
            self.zone.setPlainText("\n\n".join(paragraphes))

    def choisir_sortie(self):
        dossier = QFileDialog.getExistingDirectory(self, "Choisir le dossier de sortie")
        if dossier:
            self.dossier_sortie = dossier
            self.info_sortie.setText(f"Sortie : {dossier}")

    def annuler_travail(self):
        self.dossier_sortie = None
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

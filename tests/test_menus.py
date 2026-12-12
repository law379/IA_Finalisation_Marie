"""Tests des menus et de la barre d'icônes (sans écran), avec un exemple inventé."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton

from app import fenetre as module_fenetre
from app.fenetre import Fenetre
from app.modeles import MODELES
from test_projet import ORDRE, TEXTE

appli = QApplication.instance() or QApplication(sys.argv)


def noms(menu):
    return [a.text() for a in menu.actions() if not a.isSeparator()]


class TestMenus(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.t = os.path.join(self.dossier.name, "t.txt")
        self.o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((self.t, TEXTE), (self.o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f = Fenetre()

    def tearDown(self):
        self.f.close()
        self.dossier.cleanup()

    def menus(self):
        return {a.text().replace("&", ""): a.menu() for a in self.f.menuBar().actions()}

    def test_ordre_des_menus(self):
        self.assertEqual(list(self.menus()), ["Fichier", "Édition", "Format", "Affichage", "Aide"])

    def test_contenu_des_menus(self):
        m = self.menus()
        self.assertEqual(
            noms(m["Fichier"]),
            ["Entrée…", "Ouvrir…", "Enregistrer…", "Dossier de sortie…", "Écrire en PDF…", "Écrire en ODT…",
             "Écrire (sortie préférée)…", "Profils…", "Profil actif", "Annuler le travail", "Quitter"],
        )
        self.assertEqual(noms(m["Édition"]), ["↶ Annuler", "↷ Rétablir"])
        self.assertEqual(noms(m["Format"]), ["Mise en page…", "Modèle", "Position sur la page", "Cascade…", "Appliquer le profil actif"])
        self.assertEqual(noms(m["Affichage"]), ["Aperçu", "Mode CSS"])
        self.assertEqual(noms(m["Aide"]), ["À propos…"])
        self.assertEqual(list(self.f.actions_modele), list(MODELES))

    def test_barre_icones(self):
        self.assertEqual(
            noms(self.f.barre_icones),
            ["Entrée…", "Ouvrir…", "Enregistrer…", "↶ Annuler", "↷ Rétablir", "Aperçu", "Écrire en PDF…",
             "Écrire en ODT…"],
        )

    def test_plus_de_gros_boutons(self):
        self.assertEqual(self.f.findChildren(QPushButton), [])

    def test_raccourcis(self):
        r = {a.text(): [s.toString() for s in a.shortcuts()] for a in self.f.actions()}
        self.assertEqual(r["Ouvrir…"], ["Ctrl+O"])
        self.assertEqual(r["Enregistrer…"], ["Ctrl+S"])
        self.assertEqual(r["Quitter"], ["Ctrl+Q"])
        self.assertEqual(r["Écrire (sortie préférée)…"], ["Ctrl+E"])
        self.assertEqual(r["↶ Annuler"], ["Ctrl+Z"])
        self.assertEqual(r["↷ Rétablir"], ["Ctrl+Y", "Ctrl+Shift+Z"])

    def test_aucun_raccourci_en_double(self):
        tous = [s.toString() for a in self.f.findChildren(QAction) for s in a.shortcuts()]
        self.assertEqual(len(tous), len(set(tous)))

    def test_ctrl_c_v_x_a_libres(self):
        """Aucune action de la fenêtre ne prend Ctrl+C, V, X ou A."""
        pris = {s.toString() for a in self.f.findChildren(QAction) for s in a.shortcuts()}
        for touche in ("Ctrl+C", "Ctrl+V", "Ctrl+X", "Ctrl+A"):
            self.assertNotIn(touche, pris)

    def test_ctrl_a_puis_ctrl_c_dans_le_texte(self):
        self.f.afficher(self.t, self.o)
        self.f.show()
        self.f.zone.setFocus()
        appli.processEvents()
        presse = appli.clipboard()
        presse.clear()
        QTest.keyClick(self.f.zone, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        texte = self.f.zone.document().toPlainText()
        choisi = self.f.zone.textCursor().selectedText()
        self.assertEqual(choisi.replace("\u2029", "\n").replace("\u2028", "\n"), texte)
        QTest.keyClick(self.f.zone, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(presse.text(), texte)
        # Le texte de Marie reste intact (Ctrl+X et Ctrl+V ne le changent pas).
        QTest.keyClick(self.f.zone, Qt.Key.Key_X, Qt.KeyboardModifier.ControlModifier)
        QTest.keyClick(self.f.zone, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(self.f.zone.document().toPlainText(), texte)

    def test_actif_seulement_avec_texte(self):
        sans = [self.f.action_apercu, self.f.action_pdf, self.f.action_odt, self.f.action_enregistrer,
                self.f.action_cascade, self.f.menu_modele]
        for objet in sans:
            self.assertFalse(objet.isEnabled())
        for action in (self.f.action_entree, self.f.action_ouvrir, self.f.action_sortie, self.f.action_page,
                       self.f.action_quitter, self.f.action_a_propos, self.f.action_annuler_travail):
            self.assertTrue(action.isEnabled())
        self.f.afficher(self.t, self.o)
        for objet in sans:
            self.assertTrue(objet.isEnabled())

    def test_a_propos(self):
        vu = []
        ancien = QMessageBox.about
        QMessageBox.about = staticmethod(lambda parent, titre, texte: vu.append((titre, texte)))
        try:
            self.f.action_a_propos.trigger()
        finally:
            QMessageBox.about = ancien
        self.assertEqual(vu[0][0], "À propos")
        self.assertIn("jamais modifié", vu[0][1])
        self.assertIn("law379", vu[0][1])
        self.assertIn("PolyForm Noncommercial", vu[0][1])
        self.assertIs(module_fenetre.A_PROPOS, vu[0][1])

    def test_infos_sur_une_seule_ligne(self):
        self.assertEqual(
            self.f.ligne_infos.text(),
            "Entrée : aucun fichier choisi.   |   Sortie : aucun dossier choisi.   |   Page : A4, portrait, marges 2,5 cm"
            "   |   Profil : aucun.",
        )
        self.assertTrue(self.f.ligne_infos.wordWrap())  # passe à la ligne sur un petit écran
        self.f.info_sortie.setText("Sortie : dossier")
        self.assertEqual(self.f.info_sortie.text(), "Sortie : dossier")
        self.assertIn("|   Sortie : dossier   |", self.f.ligne_infos.text())

    def test_infos_passent_a_la_ligne(self):
        self.f.show()
        self.f.resize(1400, 600)
        appli.processEvents()
        large = self.f.ligne_infos.height()
        self.f.resize(420, 600)
        appli.processEvents()
        self.assertGreater(self.f.ligne_infos.height(), large)

    def test_quitter_ferme(self):
        self.f.show()
        self.f.action_quitter.trigger()
        self.assertFalse(self.f.isVisible())


if __name__ == "__main__":
    unittest.main()

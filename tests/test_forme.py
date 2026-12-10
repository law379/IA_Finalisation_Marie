"""Tests du groupe Police avec un exemple inventé (sans écran)."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import QApplication

from app.fenetre import RETOUR_INTERNE, Fenetre

TEXTE = "contenue\n[S0001]\nChapitre un\n\n[S0002]\nIl pleuvait\ndepuis l'aube.\n\n[S0003]\nFin.\n"
ORDRE = (
    'order\n{"next_sn": "S0004", "blocks": ['
    '{"id": "S0001", "position": 1, "status": "active"},'
    '{"id": "S0003", "position": 3, "status": "active"},'
    '{"id": "S0002", "position": 2, "status": "active"}]}\n'
)

appli = QApplication.instance() or QApplication(sys.argv)


class TestPolice(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        t = os.path.join(self.dossier.name, "t.txt")
        o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((t, TEXTE), (o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f = Fenetre()
        self.f.afficher(t, o)

    def tearDown(self):
        self.dossier.cleanup()

    def aller(self, n):
        bloc = self.f.zone.document().findBlockByNumber(n)
        self.f.zone.setTextCursor(QTextCursor(bloc))

    def format_de(self, n):
        bloc = self.f.zone.document().findBlockByNumber(n)
        return next(iter(bloc)).fragment().charFormat()

    def test_un_bloc_par_paragraphe_texte_intact(self):
        doc = self.f.zone.document()
        self.assertEqual(doc.blockCount(), 3)
        self.assertEqual(doc.findBlockByNumber(1).text(), "Il pleuvait" + RETOUR_INTERNE + "depuis l'aube.")
        self.assertEqual(doc.findBlockByNumber(2).text(), "Fin.")

    def test_gras_sur_un_seul_paragraphe(self):
        self.aller(1)
        self.f.actions_style["gras"].setChecked(True)
        self.assertTrue(self.f.formes[1].gras)
        self.assertFalse(self.f.formes[0].gras)
        self.assertEqual(self.format_de(1).fontWeight(), QFont.Weight.Bold)
        self.assertNotEqual(self.format_de(0).fontWeight(), QFont.Weight.Bold)

    def test_taille_italique_souligne_barre(self):
        self.aller(2)
        self.f.choix_taille.setValue(20)
        for champ in ("italique", "souligne", "barre"):
            self.f.actions_style[champ].setChecked(True)
        fmt = self.format_de(2)
        self.assertEqual(fmt.fontPointSize(), 20)
        self.assertTrue(fmt.fontItalic())
        self.assertTrue(fmt.fontUnderline())
        self.assertTrue(fmt.fontStrikeOut())

    def test_barre_suit_le_curseur(self):
        self.aller(1)
        self.f.actions_style["italique"].setChecked(True)
        self.aller(0)
        self.assertFalse(self.f.actions_style["italique"].isChecked())
        self.aller(1)
        self.assertTrue(self.f.actions_style["italique"].isChecked())

    def test_annuler_efface_la_forme(self):
        self.f.annuler_travail()
        self.assertEqual(self.f.formes, [])
        self.assertFalse(self.f.barre_police.isEnabled())


if __name__ == "__main__":
    unittest.main()

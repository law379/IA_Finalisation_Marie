"""Tests Annuler / Rétablir (mise en forme seulement), avec un exemple inventé (sans écran)."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.historique import Historique
from app.page import MiseEnPage
from app.projet import enregistrer
from test_projet import ORDRE, TEXTE, morceaux

appli = QApplication.instance() or QApplication(sys.argv)


class TestPiles(unittest.TestCase):
    def test_rien_change_rien_retenu(self):
        h = Historique()
        self.assertFalse(h.noter("a", "a"))
        self.assertFalse(h.peut_annuler())

    def test_annuler_retablir(self):
        h = Historique()
        h.noter("a", "b")
        h.noter("b", "c")
        self.assertEqual(h.annuler("c"), "b")
        self.assertEqual(h.annuler("b"), "a")
        self.assertIsNone(h.annuler("a"))
        self.assertEqual(h.retablir("a"), "b")
        self.assertEqual(h.retablir("b"), "c")
        self.assertIsNone(h.retablir("c"))

    def test_nouveau_choix_efface_retablir(self):
        h = Historique()
        h.noter("a", "b")
        h.annuler("b")
        h.noter("a", "x")
        self.assertFalse(h.peut_retablir())

    def test_limite(self):
        h = Historique(limite=3)
        for i in range(5):
            h.noter(i, i + 1)
        self.assertEqual(h.passe, [2, 3, 4])


class TestFenetre(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.t = os.path.join(self.dossier.name, "t.txt")
        self.o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((self.t, TEXTE), (self.o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f = Fenetre()
        self.f.afficher(self.t, self.o)
        self.doc = self.f.zone.document()
        self.texte = self.doc.toPlainText()

    def tearDown(self):
        self.f.close()
        self.dossier.cleanup()

    def aller(self, n):
        self.f.zone.setTextCursor(QTextCursor(self.doc.findBlockByNumber(n)))

    def test_depart_rien_a_annuler(self):
        self.assertFalse(self.f.action_annuler.isEnabled())
        self.assertFalse(self.f.action_retablir.isEnabled())

    def test_chaque_outil_annule_et_retabli(self):
        etapes = []
        etapes.append(morceaux(self.doc))
        self.aller(0)
        self.f.appliquer_role("titre")
        etapes.append(morceaux(self.doc))
        self.aller(1)
        self.f.changer("gras", True)
        etapes.append(morceaux(self.doc))
        self.f.changer_paragraphe("alignement", "justifie")
        etapes.append(morceaux(self.doc))
        c = QTextCursor(self.doc.findBlockByNumber(2))
        c.setPosition(self.doc.findBlockByNumber(3).position() + 1, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(c)
        self.f.changer_liste("puces", True)
        etapes.append(morceaux(self.doc))
        self.aller(4)
        self.f.changer_paragraphe("nouvelle_page", True)
        etapes.append(morceaux(self.doc))
        self.f.appliquer_modele("roman")
        etapes.append(morceaux(self.doc))
        page_modele = self.f.mise_en_page

        # Tout annuler, pas à pas
        for attendu in reversed(etapes[:-1]):
            self.f.annuler()
            self.assertEqual(morceaux(self.doc), attendu)
            self.assertEqual(self.doc.toPlainText(), self.texte)
        self.assertFalse(self.f.action_annuler.isEnabled())
        self.assertEqual(self.f.mise_en_page, MiseEnPage())

        # Tout rétablir
        for attendu in etapes[1:]:
            self.f.retablir()
            self.assertEqual(morceaux(self.doc), attendu)
            self.assertEqual(self.doc.toPlainText(), self.texte)
        self.assertFalse(self.f.action_retablir.isEnabled())
        self.assertEqual(self.f.mise_en_page, page_modele)

    def test_liste_annulee_puis_retablie_reste_une_seule_liste(self):
        c = QTextCursor(self.doc.findBlockByNumber(2))
        c.setPosition(self.doc.findBlockByNumber(3).position() + 1, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(c)
        self.f.changer_liste("numeros", True)
        self.f.annuler()
        self.assertIsNone(self.doc.findBlockByNumber(2).textList())
        self.assertIsNone(self.doc.findBlockByNumber(3).textList())
        self.f.retablir()
        self.assertIsNotNone(self.doc.findBlockByNumber(2).textList())
        self.assertEqual(self.doc.findBlockByNumber(2).textList().objectIndex(),
                         self.doc.findBlockByNumber(3).textList().objectIndex())

    def test_raccourcis(self):
        self.assertEqual(self.f.action_annuler.shortcut().toString(), "Ctrl+Z")
        self.assertEqual([s.toString() for s in self.f.action_retablir.shortcuts()], ["Ctrl+Y", "Ctrl+Shift+Z"])

    def test_choix_sans_effet_pas_retenu(self):
        self.aller(1)
        self.f.changer_paragraphe("alignement", "gauche")  # déjà à gauche
        self.assertFalse(self.f.historique.peut_annuler())

    def test_annuler_le_travail_vide(self):
        self.aller(1)
        self.f.changer("gras", True)
        self.f.annuler_travail()
        self.assertFalse(self.f.historique.peut_annuler())
        self.assertFalse(self.f.action_annuler.isEnabled())

    def test_nouveau_texte_vide(self):
        self.aller(1)
        self.f.changer("gras", True)
        self.f.afficher(self.t, self.o)
        self.assertFalse(self.f.historique.peut_annuler())

    def test_ouvrir_msb_vide(self):
        self.aller(1)
        self.f.changer("gras", True)
        msb = os.path.join(self.dossier.name, "travail.msb")
        enregistrer(msb, self.f.octets_texte, self.f.octets_ordre, self.doc, self.f.mise_en_page)
        self.f.changer("italique", True)
        self.f.charger_projet(msb)
        self.assertFalse(self.f.historique.peut_annuler())
        self.assertFalse(self.f.historique.peut_retablir())


if __name__ == "__main__":
    unittest.main()

"""Tests du groupe 7 — Modèles, avec un exemple inventé (sans écran)."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.forme import lire_paragraphe, style_liste
from app.modeles import MODELES, appliquer_modele
from app.page import MiseEnPage

TEXTE = (
    "contenue\n[S0001]\nChapitre un\n\n[S0002]\nIl pleuvait\ndepuis l'aube.\n\n"
    "[S0003]\nChapitre deux\n\n[S0004]\nFin.\n"
)
ORDRE = (
    'order\n{"next_sn": "S0005", "blocks": ['
    '{"id": "S0001", "position": 1, "status": "active"},'
    '{"id": "S0002", "position": 2, "status": "active"},'
    '{"id": "S0003", "position": 3, "status": "active"},'
    '{"id": "S0004", "position": 4, "status": "active"}]}\n'
)

appli = QApplication.instance() or QApplication(sys.argv)


class TestModeles(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        t = os.path.join(self.dossier.name, "t.txt")
        o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((t, TEXTE), (o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f = Fenetre()
        self.f.afficher(t, o)
        self.doc = self.f.zone.document()

    def tearDown(self):
        self.f.close()
        self.dossier.cleanup()

    def aller(self, n):
        self.f.zone.setTextCursor(QTextCursor(self.doc.findBlockByNumber(n)))

    def role(self, n, cle):
        self.aller(n)
        self.f.appliquer_role(cle)

    def para(self, n):
        return lire_paragraphe(self.doc.findBlockByNumber(n).blockFormat())

    def choisir(self, cle):
        self.f.choix_modele.setCurrentIndex(self.f.choix_modele.findData(cle))
        self.f.appliquer_modele(cle)

    def test_texte_jamais_modifie(self):
        avant = self.doc.toPlainText()
        for cle in MODELES:
            self.choisir(cle)
            self.assertEqual(self.doc.toPlainText(), avant)

    def test_roman(self):
        self.role(0, "titre")
        self.role(2, "titre")
        self.choisir("roman")
        mp = self.f.mise_en_page
        self.assertEqual(mp.format, "A5")
        self.assertTrue(mp.miroir)
        self.assertEqual(mp.numero, "bas_centre")
        self.assertEqual(mp.sommaire, "apres_premiere")
        p = self.para(1)
        self.assertEqual(p.alignement, "justifie")
        self.assertAlmostEqual(p.retrait, 0.7)
        self.assertEqual((p.espace_avant, p.espace_apres), (0, 0))
        # Chaque titre sur une nouvelle page, sauf le 1er paragraphe (pas de page vide)
        self.assertFalse(self.para(0).nouvelle_page)
        self.assertTrue(self.para(2).nouvelle_page)
        # Le titre garde son alignement centré
        self.assertEqual(self.para(2).alignement, "centre")
        self.assertIn("A5", self.f.info_page.text())

    def test_journal_dates_nouvelle_page(self):
        self.role(2, "date")
        self.choisir("journal")
        self.assertTrue(self.para(2).nouvelle_page)
        self.assertEqual(self.para(2).alignement, "droite")
        self.assertEqual(self.para(1).alignement, "justifie")

    def test_changer_de_modele_enleve_les_sauts(self):
        self.role(2, "titre")
        self.choisir("roman")
        self.choisir("cv")
        self.assertFalse(self.para(2).nouvelle_page)
        self.assertFalse(self.f.mise_en_page.miroir)
        self.assertEqual(self.f.mise_en_page.sommaire, "aucun")

    def test_poeme_jamais_justifie(self):
        self.choisir("roman")
        self.choisir("poeme")
        for n in range(4):
            self.assertNotEqual(self.para(n).alignement, "justifie")
        self.assertEqual(self.para(1).espace_apres, 12)

    def test_saut_manuel_garde_sur_paragraphe(self):
        self.aller(3)
        self.f.changer_paragraphe("nouvelle_page", True)
        self.choisir("lettre")
        self.assertTrue(self.para(3).nouvelle_page)

    def test_liste_gardee(self):
        self.aller(1)
        self.f.changer_liste("puces", True)
        self.choisir("cv")
        self.assertEqual(style_liste(self.doc.findBlockByNumber(1)), "puces")

    def test_entete_et_pied_gardes(self):
        self.f.mise_en_page = MiseEnPage(entete="Mon en-tête", pied="Mon pied")
        self.choisir("roman")
        self.assertEqual(self.f.mise_en_page.entete, "Mon en-tête")
        self.assertEqual(self.f.mise_en_page.pied, "Mon pied")

    def test_modele_inconnu(self):
        with self.assertRaises(ValueError):
            appliquer_modele(self.doc, MiseEnPage(), "inconnu")

    def test_liste_modele_desactivee_sans_texte(self):
        self.f.annuler_travail()
        self.assertFalse(self.f.choix_modele.isEnabled())
        self.assertEqual(self.f.choix_modele.currentIndex(), 0)


if __name__ == "__main__":
    unittest.main()

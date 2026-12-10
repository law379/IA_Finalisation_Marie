"""Tests de la table des matières avec un exemple inventé (sans écran)."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.page import DialogueMiseEnPage, MiseEnPage, imprimante, imprimer
from app.sommaire import entrees

TEXTE = (
    "contenue\n[S0001]\nMon roman\n\n[S0002]\nChapitre un\n\n[S0003]\nIl pleuvait.\n\n"
    "[S0004]\nUne scène\n\n[S0005]\nChapitre deux\n\n[S0006]\nFin.\n"
)
ORDRE = (
    'order\n{"next_sn": "S0007", "blocks": ['
    + ",".join(f'{{"id": "S000{i}", "position": {i}, "status": "active"}}' for i in range(1, 7))
    + "]}\n"
)

appli = QApplication.instance() or QApplication(sys.argv)


class TestSommaire(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        t = os.path.join(self.dossier.name, "t.txt")
        o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((t, TEXTE), (o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f = Fenetre()
        self.f.afficher(t, o)
        # Chapitre un (1) et Chapitre deux (4) : Titre + nouvelle page ; « Une scène » (3) : Sous-titre
        for n, role in ((1, "titre"), (4, "titre"), (3, "sous_titre")):
            self.aller(n)
            self.f.appliquer_role(role)
        for n in (1, 4):
            self.aller(n)
            self.f.action_nouvelle_page.trigger()

    def tearDown(self):
        self.dossier.cleanup()

    def aller(self, n):
        self.f.zone.setTextCursor(QTextCursor(self.f.zone.document().findBlockByNumber(n)))

    def pages(self, mp, lire=True):
        """Imprime en PDF. Avec lire=True, extrait le texte de chaque page (pdftotext)."""
        with tempfile.TemporaryDirectory() as d:
            imp = imprimante(mp)
            imp.setOutputFormat(imp.OutputFormat.PdfFormat)
            imp.setOutputFileName(os.path.join(d, "a.pdf"))
            total = imprimer(self.f.zone.document(), imp, mp)
            pages = [
                subprocess.run(
                    ["pdftotext", "-layout", "-f", str(n), "-l", str(n), os.path.join(d, "a.pdf"), "-"],
                    capture_output=True,
                    text=True,
                ).stdout
                for n in range(1, total + 1)
            ] if lire else []
        return total, pages

    def test_entrees(self):
        doc = self.f.zone.document()
        self.assertEqual([(n, t) for n, t, _ in entrees(doc)], [(1, "Chapitre un"), (2, "Une scène"), (1, "Chapitre deux")])
        self.assertEqual([t for _, t, _ in entrees(doc, titres_seuls=True)], ["Chapitre un", "Chapitre deux"])

    def test_le_document_de_travail_ne_change_pas(self):
        avant = self.f.zone.document().toPlainText()
        self.pages(MiseEnPage(sommaire="debut"), lire=False)
        self.assertEqual(self.f.zone.document().toPlainText(), avant)

    def test_sans_table(self):
        total, _ = self.pages(MiseEnPage(), lire=False)
        self.assertEqual(total, 3)

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext absent")
    def test_table_au_debut(self):
        total, pages = self.pages(MiseEnPage(sommaire="debut"))
        self.assertEqual(total, 4)
        self.assertIn("Table des matières", pages[0])
        self.assertNotIn("Mon roman", pages[0])
        self.assertIn("Mon roman", pages[1])
        # Chapitre un en page 3, Une scène en page 3, Chapitre deux en page 4
        lignes = [l.strip() for l in pages[0].splitlines() if "...." in l]
        self.assertEqual(len(lignes), 3)
        self.assertTrue(lignes[0].startswith("Chapitre un") and lignes[0].endswith(" 3"), lignes[0])
        self.assertTrue(lignes[1].startswith("Une scène") and lignes[1].endswith(" 3"), lignes[1])
        self.assertTrue(lignes[2].startswith("Chapitre deux") and lignes[2].endswith(" 4"), lignes[2])

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext absent")
    def test_table_apres_la_premiere_page(self):
        total, pages = self.pages(MiseEnPage(sommaire="apres_premiere", sommaire_titres_seuls=True))
        self.assertEqual(total, 4)
        self.assertIn("Mon roman", pages[0])
        self.assertIn("Table des matières", pages[1])
        self.assertIn("Chapitre un", pages[2])
        lignes = [l.strip() for l in pages[1].splitlines() if "...." in l]
        self.assertEqual(len(lignes), 2)
        self.assertTrue(lignes[0].endswith(" 3") and lignes[1].endswith(" 4"), lignes)

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext absent")
    def test_couverture_puis_table(self):
        self.aller(0)
        self.f.action_nouvelle_page.trigger()  # page 1 vide (couverture)
        total, pages = self.pages(MiseEnPage(sommaire="apres_premiere"))
        self.assertEqual(pages[0].strip(), "")
        self.assertIn("Table des matières", pages[1])
        self.assertIn("Mon roman", pages[2])

    def test_dialogue(self):
        d = DialogueMiseEnPage(self.f, MiseEnPage())
        d.choix_sommaire.setCurrentIndex(d.choix_sommaire.findData("apres_premiere"))
        d.titres_seuls.setChecked(True)
        mp = d.valeur()
        self.assertEqual((mp.sommaire, mp.sommaire_titres_seuls), ("apres_premiere", True))
        self.assertIn("table des matières après la première page", mp.resume())


if __name__ == "__main__":
    unittest.main()

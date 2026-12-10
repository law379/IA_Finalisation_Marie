"""Tests du groupe Page avec un exemple inventé (sans écran)."""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QPageLayout, QTextCursor, QTextFormat
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.page import DialogueMiseEnPage, MiseEnPage, elements_de_page, imprimante, imprimer, mise_en_page_qt

TEXTE = "contenue\n[S0001]\nChapitre un\n\n[S0002]\nIl pleuvait.\n\n[S0003]\nChapitre deux\n"
ORDRE = (
    'order\n{"next_sn": "S0004", "blocks": ['
    '{"id": "S0001", "position": 1, "status": "active"},'
    '{"id": "S0002", "position": 2, "status": "active"},'
    '{"id": "S0003", "position": 3, "status": "active"}]}\n'
)

appli = QApplication.instance() or QApplication(sys.argv)


class TestPage(unittest.TestCase):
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
        self.f.zone.setTextCursor(QTextCursor(self.f.zone.document().findBlockByNumber(n)))

    def saut(self, n):
        politique = self.f.zone.document().findBlockByNumber(n).blockFormat().pageBreakPolicy()
        return bool(politique & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)

    def test_reglages_de_depart(self):
        mp = self.f.mise_en_page
        self.assertEqual((mp.format, mp.paysage, mp.haut, mp.gauche), ("A4", False, 2.5, 2.5))
        self.assertEqual(self.f.info_page.text(), "Page : A4, portrait, marges 2,5 cm")

    def test_format_et_marges_qt(self):
        mise = mise_en_page_qt(MiseEnPage(format="A5", paysage=True, haut=1, bas=2, gauche=3, droite=4))
        taille = mise.fullRect(QPageLayout.Unit.Millimeter)
        self.assertAlmostEqual(taille.width(), 210, places=0)
        self.assertAlmostEqual(taille.height(), 148, places=0)
        m = mise.margins(QPageLayout.Unit.Millimeter)
        self.assertEqual((m.top(), m.bottom(), m.left(), m.right()), (10, 20, 30, 40))

    def test_dialogue(self):
        d = DialogueMiseEnPage(self.f, MiseEnPage())
        d.choix_format.setCurrentText("Livre (13 × 20 cm)")
        d.marges["gauche"].setValue(1.8)
        mp = d.valeur()
        self.assertEqual(mp.format, "Livre (13 × 20 cm)")
        self.assertAlmostEqual(mp.gauche, 1.8)
        self.assertFalse(mp.paysage)

    def test_nouvelle_page_bascule(self):
        self.aller(2)
        self.f.action_nouvelle_page.trigger()
        self.assertTrue(self.saut(2))
        self.assertFalse(self.saut(1))
        self.aller(0)
        self.assertFalse(self.f.action_nouvelle_page.isChecked())
        self.aller(2)
        self.assertTrue(self.f.action_nouvelle_page.isChecked())
        self.f.action_nouvelle_page.trigger()
        self.assertFalse(self.saut(2))

    def test_role_garde_le_saut(self):
        self.aller(2)
        self.f.action_nouvelle_page.trigger()
        self.f.appliquer_role("titre")
        self.assertTrue(self.saut(2))

    def test_saut_donne_deux_pages(self):
        self.aller(2)
        self.f.action_nouvelle_page.trigger()
        with tempfile.TemporaryDirectory() as d:
            imp = QPrinter(QPrinter.PrinterMode.HighResolution)
            imp.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
            imp.setOutputFileName(os.path.join(d, "apercu.pdf"))
            imp.setPageLayout(mise_en_page_qt(self.f.mise_en_page))
            imprimer(self.f.zone.document(), imp, self.f.mise_en_page)
            with open(os.path.join(d, "apercu.pdf"), "rb") as f:
                contenu = f.read()
        self.assertEqual(len(re.findall(rb"/Type\s*/Page[^s]", contenu)), 2)

    def test_annuler_remet_la_page(self):
        self.f.mise_en_page = MiseEnPage(format="A5")
        self.f.annuler_travail()
        self.assertEqual(self.f.mise_en_page, MiseEnPage())
        self.assertFalse(self.f.bouton_apercu.isEnabled())

    # ---------- En-tête et pied de page ----------

    def test_rien_par_defaut(self):
        self.assertEqual(elements_de_page(MiseEnPage(), 1, 3), {})

    def test_elements(self):
        mp = MiseEnPage(entete="Mon livre", pied="Brouillon", numero="bas_droite", style_numero="total")
        self.assertEqual(
            elements_de_page(mp, 2, 5),
            {("haut", "centre"): "Mon livre", ("bas", "centre"): "Brouillon", ("bas", "droite"): "2 / 5"},
        )

    def test_numero_et_pied_au_meme_endroit(self):
        mp = MiseEnPage(pied="Brouillon", numero="bas_centre", style_numero="page")
        self.assertEqual(elements_de_page(mp, 3, 5), {("bas", "centre"): "Brouillon   —   Page 3"})

    def test_rien_sur_la_premiere_page(self):
        mp = MiseEnPage(entete="Mon livre", numero="bas_centre", rien_premiere_page=True)
        self.assertEqual(elements_de_page(mp, 1, 2), {})
        self.assertEqual(elements_de_page(mp, 2, 2), {("haut", "centre"): "Mon livre", ("bas", "centre"): "2"})

    def test_dialogue_entete(self):
        d = DialogueMiseEnPage(self.f, MiseEnPage())
        d.entete.setText("Mon livre")
        d.choix_numero.setCurrentIndex(d.choix_numero.findData("haut_droite"))
        d.choix_style.setCurrentIndex(d.choix_style.findData("page"))
        d.rien_premiere.setChecked(True)
        mp = d.valeur()
        self.assertEqual((mp.entete, mp.numero, mp.style_numero, mp.rien_premiere_page), ("Mon livre", "haut_droite", "page", True))

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext absent")
    def test_pdf_contient_entete_et_numeros(self):
        self.aller(2)
        self.f.action_nouvelle_page.trigger()
        mp = MiseEnPage(entete="Mon livre", numero="bas_centre", style_numero="page", rien_premiere_page=True)
        with tempfile.TemporaryDirectory() as d:
            imp = imprimante(mp)
            imp.setOutputFormat(imp.OutputFormat.PdfFormat)
            imp.setOutputFileName(os.path.join(d, "a.pdf"))
            self.assertEqual(imprimer(self.f.zone.document(), imp, mp), 2)
            texte = subprocess.run(["pdftotext", os.path.join(d, "a.pdf"), "-"], capture_output=True, text=True).stdout
        page1, page2 = texte.split("\f")[:2]
        self.assertNotIn("Mon livre", page1)
        self.assertIn("Chapitre un", page1)
        self.assertIn("Mon livre", page2)
        self.assertIn("Page 2", page2)
        self.assertNotIn("Page 1", texte)


if __name__ == "__main__":
    unittest.main()

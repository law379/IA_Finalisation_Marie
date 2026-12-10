"""Tests du groupe Page avec un exemple inventé (sans écran)."""

import os
import re
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QPageLayout, QTextCursor, QTextFormat
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.page import DialogueMiseEnPage, MiseEnPage, imprimer, mise_en_page_qt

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
            imprimer(self.f.zone.document(), imp)
            with open(os.path.join(d, "apercu.pdf"), "rb") as f:
                contenu = f.read()
        self.assertEqual(len(re.findall(rb"/Type\s*/Page[^s]", contenu)), 2)

    def test_annuler_remet_la_page(self):
        self.f.mise_en_page = MiseEnPage(format="A5")
        self.f.annuler_travail()
        self.assertEqual(self.f.mise_en_page, MiseEnPage())
        self.assertFalse(self.f.bouton_apercu.isEnabled())


if __name__ == "__main__":
    unittest.main()

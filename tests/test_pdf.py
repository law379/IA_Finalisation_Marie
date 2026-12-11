"""Tests de la sortie PDF avec un exemple inventé (sans écran)."""

import os
import re
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.page import MiseEnPage
from app.pdf import ErreurPdf, exporter_pdf, nom_pdf

TEXTE = "contenue\n[S0001]\nChapitre un\n\n[S0002]\nIl pleuvait.\n\n[S0003]\nChapitre deux\n"
ORDRE = (
    'order\n{"next_sn": "S0004", "blocks": ['
    '{"id": "S0001", "position": 1, "status": "active"},'
    '{"id": "S0003", "position": 3, "status": "active"},'
    '{"id": "S0002", "position": 2, "status": "active"}]}\n'
)

appli = QApplication.instance() or QApplication(sys.argv)


def pages_du_pdf(chemin):
    with open(chemin, "rb") as f:
        return len(re.findall(rb"/Type\s*/Page[^s]", f.read()))


def texte_du_pdf(chemin):
    """Texte lu dans le PDF (QtPdf), page par page."""
    from PySide6.QtPdf import QPdfDocument

    doc = QPdfDocument()
    doc.load(chemin)
    textes = [doc.getAllText(i).text() for i in range(doc.pageCount())]
    doc.close()
    return textes


class TestPdf(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        t = os.path.join(self.dossier.name, "t.txt")
        o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((t, TEXTE), (o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f = Fenetre()
        self.f.afficher(t, o)
        self.sortie = os.path.join(self.dossier.name, "sortie.pdf")

    def tearDown(self):
        self.dossier.cleanup()

    def test_nom_propose(self):
        self.assertEqual(nom_pdf(os.path.join("d", "roman.msb")), os.path.join("d", "roman.pdf"))
        self.assertEqual(nom_pdf(os.path.join("d", "roman.msb"), "s"), os.path.join("s", "roman.pdf"))
        self.assertEqual(nom_pdf(""), "document.pdf")

    def test_pdf_ecrit(self):
        chemin, total = exporter_pdf(self.f.zone.document(), self.f.mise_en_page, self.sortie)
        self.assertEqual(chemin, self.sortie)
        self.assertEqual(total, 1)
        with open(chemin, "rb") as f:
            self.assertEqual(f.read(5), b"%PDF-")
        self.assertEqual(pages_du_pdf(chemin), 1)
        self.assertFalse(os.path.exists(chemin + ".tmp"))

    def test_extension_ajoutee(self):
        chemin, _ = exporter_pdf(self.f.zone.document(), self.f.mise_en_page, self.sortie[:-4])
        self.assertTrue(chemin.endswith(".pdf"))
        self.assertTrue(os.path.exists(chemin))

    def test_texte_dans_l_ordre_et_intact(self):
        chemin, _ = exporter_pdf(self.f.zone.document(), self.f.mise_en_page, self.sortie)
        texte = " ".join(texte_du_pdf(chemin)).split()
        self.assertEqual(texte, "Chapitre un Il pleuvait. Chapitre deux".split())

    def test_meme_nombre_de_pages_que_l_apercu(self):
        # Saut de page sur le 3e paragraphe : 2 pages, comme à l'aperçu.
        self.f.zone.setTextCursor(QTextCursor(self.f.zone.document().findBlockByNumber(2)))
        self.f.action_nouvelle_page.trigger()
        _, total = exporter_pdf(self.f.zone.document(), self.f.mise_en_page, self.sortie)
        self.assertEqual(total, 2)
        self.assertEqual(pages_du_pdf(self.sortie), 2)

    def test_entete_et_numeros(self):
        self.f.mise_en_page = MiseEnPage(entete="Mon livre", numero="bas_centre", style_numero="page")
        _, total = exporter_pdf(self.f.zone.document(), self.f.mise_en_page, self.sortie)
        texte = texte_du_pdf(self.sortie)[0]
        self.assertIn("Mon livre", texte)
        self.assertIn("Page 1", texte)

    def test_document_non_modifie(self):
        avant = self.f.zone.document().toHtml()
        exporter_pdf(self.f.zone.document(), self.f.mise_en_page, self.sortie)
        self.assertEqual(self.f.zone.document().toHtml(), avant)

    def test_dossier_introuvable(self):
        with self.assertRaises(ErreurPdf):
            exporter_pdf(self.f.zone.document(), self.f.mise_en_page, os.path.join(self.dossier.name, "non", "x.pdf"))

    def test_marges_trop_grandes(self):
        mp = MiseEnPage(gauche=15, droite=15)
        with self.assertRaises(ErreurPdf):
            exporter_pdf(self.f.zone.document(), mp, self.sortie)
        self.assertFalse(os.path.exists(self.sortie))

    def test_bouton_actif_seulement_avec_texte(self):
        self.assertTrue(self.f.bouton_pdf.isEnabled())
        self.f.annuler_travail()
        self.assertFalse(self.f.bouton_pdf.isEnabled())


if __name__ == "__main__":
    unittest.main()

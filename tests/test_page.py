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
from PySide6.QtCore import Qt
from PySide6.QtPrintSupport import QPrinter, QPrintPreviewWidget
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.page import DialogueMiseEnPage, MiseEnPage, decalage_miroir_cm, elements_de_page, imprimante, imprimer, mise_en_page_qt, preparer_apercu, taille_page_doc, zone_texte_cm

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
        self.assertFalse(self.f.action_apercu.isEnabled())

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

    # ---------- Marges en miroir ----------

    def test_decalage_miroir(self):
        mp = MiseEnPage(gauche=3, droite=2, miroir=True)
        self.assertEqual(decalage_miroir_cm(mp, 1), 0)
        self.assertEqual(decalage_miroir_cm(mp, 2), -1)
        self.assertEqual(decalage_miroir_cm(mp, 3), 0)
        self.assertEqual(decalage_miroir_cm(MiseEnPage(gauche=3, droite=2), 2), 0)

    def test_miroir_texte_jamais_dans_la_marge_de_qt(self):
        # Pages paires : le texte glisse vers la gauche. Qt reçoit la plus petite marge des deux côtés,
        # sinon l'aperçu grise les premières lettres (texte dessiné dans sa marge).
        mp = MiseEnPage(format="A5", gauche=4, droite=1, miroir=True)
        marges = mise_en_page_qt(mp).margins(QPageLayout.Unit.Millimeter)
        self.assertAlmostEqual(marges.left(), 10, places=3)
        self.assertAlmostEqual(marges.right(), 10, places=3)
        largeur, _ = zone_texte_cm(mp)
        self.assertAlmostEqual(largeur, 14.8 - 5, places=6)  # zone de texte : vraies marges
        self.assertAlmostEqual(taille_page_doc(mp, 96).width(), 9.8 / 2.54 * 96, places=3)
        sans = mise_en_page_qt(MiseEnPage(gauche=4, droite=1)).margins(QPageLayout.Unit.Millimeter)
        self.assertAlmostEqual(sans.left(), 40, places=3)  # sans miroir : inchangé

    def test_marges_vraies_trop_grandes_en_miroir(self):
        with self.assertRaises(ValueError):
            imprimante(MiseEnPage(format="A5", gauche=10, droite=5, miroir=True))

    def test_dialogue_miroir(self):
        d = DialogueMiseEnPage(self.f, MiseEnPage())
        self.assertEqual(d.etiquettes["gauche"].text(), "Marge gauche")
        d.miroir.setChecked(True)
        self.assertEqual(d.etiquettes["gauche"].text(), "Marge intérieure")
        self.assertEqual(d.etiquettes["droite"].text(), "Marge extérieure")
        self.assertTrue(d.valeur().miroir)
        self.assertIn("(miroir)", d.valeur().resume())

    def test_dialogue_reglages_odt(self):
        d = DialogueMiseEnPage(self.f, MiseEnPage())
        v = d.valeur()
        self.assertEqual((v.colonnes, v.cesure, v.eviter_lignes_seules), (1, False, True))
        d.colonnes.setValue(2)
        d.cesure.setChecked(True)
        d.lignes_seules.setChecked(False)
        v = d.valeur()
        self.assertEqual((v.colonnes, v.cesure, v.eviter_lignes_seules), (2, True, False))
        self.assertIn("2 colonnes (ODT)", v.resume())
        self.assertIn("césure (ODT)", v.resume())
        d = DialogueMiseEnPage(self.f, v)
        self.assertEqual(d.valeur(), v)

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext absent")
    def test_pdf_miroir_inverse_les_marges(self):
        self.aller(2)
        self.f.action_nouvelle_page.trigger()
        mp = MiseEnPage(gauche=5, droite=1, miroir=True)
        with tempfile.TemporaryDirectory() as d:
            imp = imprimante(mp)
            imp.setOutputFormat(imp.OutputFormat.PdfFormat)
            imp.setOutputFileName(os.path.join(d, "a.pdf"))
            imprimer(self.f.zone.document(), imp, mp)
            sortie = subprocess.run(["pdftotext", "-bbox", os.path.join(d, "a.pdf"), "-"], capture_output=True, text=True).stdout
        pages = sortie.split("<page ")[1:]
        x1 = float(re.search(r'xMin="([0-9.]+)"', pages[0]).group(1))
        x2 = float(re.search(r'xMin="([0-9.]+)"', pages[1]).group(1))
        cm = 72 / 2.54
        self.assertAlmostEqual(x1 / cm, 5, delta=0.3)  # page 1 : intérieur (5 cm) à gauche
        self.assertAlmostEqual(x2 / cm, 1, delta=0.3)  # page 2 : extérieur (1 cm) à gauche

    def test_saut_sur_le_premier_paragraphe_donne_une_page_1_vide(self):
        # Voulu : page 1 vide pour une couverture.
        self.aller(0)
        self.f.action_nouvelle_page.trigger()
        with tempfile.TemporaryDirectory() as d:
            imp = imprimante(self.f.mise_en_page)
            imp.setOutputFormat(imp.OutputFormat.PdfFormat)
            imp.setOutputFileName(os.path.join(d, "a.pdf"))
            self.assertEqual(imprimer(self.f.zone.document(), imp, self.f.mise_en_page), 2)

    def test_apercu_agrandissable_et_vis_a_vis(self):
        dialogue, imp, vue = preparer_apercu(self.f, self.f.zone.document(), MiseEnPage(miroir=True))
        self.assertTrue(dialogue.windowFlags() & Qt.WindowType.WindowMaximizeButtonHint)
        dialogue.show()
        appli.processEvents()
        self.assertEqual(vue.viewMode(), QPrintPreviewWidget.ViewMode.FacingPagesView)
        dialogue.close()

    def test_apercu_sans_miroir_reste_simple(self):
        dialogue, imp, vue = preparer_apercu(self.f, self.f.zone.document(), MiseEnPage())
        dialogue.show()
        appli.processEvents()
        self.assertEqual(vue.viewMode(), QPrintPreviewWidget.ViewMode.SinglePageView)
        dialogue.close()


if __name__ == "__main__":
    unittest.main()

"""Tests du mode CSS (sans écran), avec un exemple inventé."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QFontDatabase, QTextCursor
from PySide6.QtWidgets import QApplication

from app.css import ErreurCss, appliquer, lire_css, page_depuis_css, vers_css
from app.fenetre import Fenetre
from app.forme import lire_forme, lire_paragraphe
from app.page import MiseEnPage
from app.roles import lire_role
from test_pdf import charger_une_police  # Windows sans écran : aucune police sinon
from test_projet import ORDRE, TEXTE

appli = QApplication.instance() or QApplication(sys.argv)
charger_une_police()


def bloc(doc, n):
    return doc.findBlockByNumber(n)


class TestCss(unittest.TestCase):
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
        self.texte = self.doc.toPlainText()
        # 1er paragraphe en Titre
        self.f.zone.setTextCursor(QTextCursor(bloc(self.doc, 0)))
        self.f.appliquer_role("titre")

    def tearDown(self):
        self.f.close()
        self.dossier.cleanup()

    def css(self):
        return vers_css(self.doc, self.f.mise_en_page, self.f.police_defaut)

    def appliquer(self, css):
        self.f.panneau_css.editeur.setPlainText(css)
        self.f.appliquer_css()

    # ---------- Document -> CSS ----------

    def test_css_des_reglages(self):
        css = self.css()
        self.assertIn("@page {\n  size: A4 portrait;\n  margin: 2.5cm 2.5cm 2.5cm 2.5cm;", css)
        self.assertIn("titre {  /* 1 paragraphe */", css)
        self.assertIn("  font-size: 20pt;", css)
        self.assertIn("  text-align: center;", css)
        self.assertIn("paragraphe {  /* 4 paragraphes */", css)
        self.assertIn("/* citation : aucun paragraphe n'a ce rôle. */", css)

    def test_valeur_qui_varie_en_commentaire(self):
        c = QTextCursor(bloc(self.doc, 1))
        self.f.zone.setTextCursor(c)
        self.f.changer_paragraphe("alignement", "droite")
        self.assertIn("/* text-align : varie (left, right) */", self.css())

    def test_le_css_relu_ne_change_rien(self):
        avant = self.f.etat_actuel()
        page, sans = appliquer(self.doc, self.f.mise_en_page, self.f.police_defaut, self.css())
        self.assertEqual(self.f.etat_actuel(), avant)
        self.assertEqual(page, self.f.mise_en_page)
        self.assertEqual(sans, [])

    # ---------- CSS -> réglages ----------

    def test_appliquer_un_role(self):
        self.appliquer("titre { font-size: 26pt; text-align: right; margin-bottom: 30pt; text-decoration: underline; }")
        b = bloc(self.doc, 0)
        forme = lire_forme(QTextCursor(b).charFormat(), self.f.police_defaut)
        self.assertEqual(forme.taille, 26)
        self.assertTrue(forme.souligne)
        self.assertTrue(forme.gras)  # pas écrit : ne change pas
        para = lire_paragraphe(b.blockFormat())
        self.assertEqual((para.alignement, para.espace_apres), ("droite", 30))
        self.assertEqual(lire_role(b.blockFormat()), "titre")
        # Les paragraphes ne bougent pas
        self.assertEqual(lire_forme(QTextCursor(bloc(self.doc, 1)).charFormat(), "").taille, 12)
        self.assertEqual(self.doc.toPlainText(), self.texte)

    def test_police_du_titre(self):
        polices = [p for p in QFontDatabase.families() if p != self.f.police_defaut]
        if not polices:
            self.skipTest("Une seule police sur cet ordinateur.")
        self.appliquer(f'titre {{ font-family: "{polices[0]}"; }}')
        self.assertEqual(lire_forme(QTextCursor(bloc(self.doc, 0)).charFormat(), "").police, polices[0])

    def test_plusieurs_roles_et_marges(self):
        self.appliquer("titre, paragraphe { line-height: 1.5; } paragraphe { text-indent: 0,8cm; margin-left: 1cm; }")
        for n in range(5):
            self.assertEqual(lire_paragraphe(bloc(self.doc, n).blockFormat()).interligne, 1.5)
        self.assertEqual(lire_paragraphe(bloc(self.doc, 2).blockFormat()).retrait, 0.8)
        self.assertIn("  margin-left: 1cm;", self.css())

    def test_page(self):
        self.appliquer("@page { size: A5 landscape; margin: 1cm 2cm; }")
        mp = self.f.mise_en_page
        self.assertEqual((mp.format, mp.paysage, mp.haut, mp.droite, mp.bas, mp.gauche), ("A5", True, 1, 2, 1, 2))
        self.assertIn("A5", self.f.info_page.text())
        mp2 = page_depuis_css(lire_css("@page { size: 13cm 20cm; margin-left: 3cm }", set())[1], MiseEnPage())
        self.assertEqual((mp2.format, mp2.gauche, mp2.haut), ("Livre (13 × 20 cm)", 3.0, 2.5))

    def test_un_seul_pas_d_annuler(self):
        avant = self.f.etat_actuel()
        self.appliquer("titre { font-size: 30pt; } paragraphe { font-style: italic; } @page { size: A5; }")
        self.f.annuler()
        self.assertEqual(self.f.etat_actuel(), avant)
        self.f.retablir()
        self.assertEqual(self.f.mise_en_page.format, "A5")

    def test_role_sans_paragraphe_signale(self):
        self.appliquer("citation { font-style: normal; }")
        self.assertIn("Sans effet (aucun paragraphe) : citation", self.f.panneau_css.etat.text())

    # ---------- Erreurs : rien n'est appliqué ----------

    def test_erreurs_claires(self):
        cas = {
            "titre { colour: red; }": "Ligne 1 : propriété inconnue « colour »",
            "chapitre { font-size: 12pt; }": "rôle inconnu « chapitre »",
            "titre {\n  font-size: 12px;\n}": "Ligne 2 : « font-size » s'écrit en pt",
            "titre { font-size: 500pt; }": "doit être entre 6 et 96pt",
            "titre { text-align: middle; }": "« text-align » vaut",
            "titre { font-size 12pt; }": "il faut « propriété: valeur; »",
            "titre { font-size: 12pt;": "règle non fermée",
            "/* pas fermé": "commentaire « /* » jamais fermé",
            'titre { font-family: "Police Qui N Existe Pas"; }': "police introuvable",
            "@page { size: A3; }": "format inconnu « A3 »",
            "@page { color: red; }": "propriété inconnue dans @page",
        }
        for css, attendu in cas.items():
            with self.subTest(css=css):
                with self.assertRaises(ErreurCss) as e:
                    lire = lire_css(css, {self.f.police_defaut})
                    page_depuis_css(lire[1], MiseEnPage())
                self.assertIn(attendu, str(e.exception))

    def test_erreur_rien_ne_change(self):
        avant = self.f.etat_actuel()
        self.appliquer("titre { font-size: 30pt; }\nparagraphe { font-size: 300pt; }")
        self.assertEqual(self.f.etat_actuel(), avant)
        self.assertIn("Rien n'est appliqué. Ligne 2", self.f.panneau_css.etat.text())
        self.assertEqual(self.f.panneau_css.editeur.textCursor().blockNumber(), 1)  # curseur sur la ligne fautive
        self.assertFalse(self.f.historique.peut_retablir())

    # ---------- Panneau et synchronisation ----------

    def test_panneau_suit_les_menus(self):
        self.f.action_css.trigger()
        self.assertTrue(self.f.panneau_css.isVisibleTo(self.f))
        self.f.show()
        appli.processEvents()
        self.f.zone.setTextCursor(QTextCursor(bloc(self.doc, 0)))
        self.f.changer("taille", 33)
        self.assertIn("font-size: 33pt;", self.f.panneau_css.editeur.toPlainText())
        # CSS modifié sans être appliqué : il n'est pas écrasé, un message le dit
        self.f.panneau_css.editeur.insertPlainText("/* essai */")
        self.f.changer("taille", 34)
        self.assertIn("/* essai */", self.f.panneau_css.editeur.toPlainText())
        self.assertIn("pas appliqué", self.f.panneau_css.etat.text())
        self.f.relire_css()
        self.assertIn("font-size: 34pt;", self.f.panneau_css.editeur.toPlainText())

    def test_annuler_le_travail_ferme_le_panneau(self):
        self.f.action_css.trigger()
        self.f.annuler_travail()
        self.assertFalse(self.f.panneau_css.isVisibleTo(self.f))
        self.assertFalse(self.f.action_css.isEnabled())


if __name__ == "__main__":
    unittest.main()

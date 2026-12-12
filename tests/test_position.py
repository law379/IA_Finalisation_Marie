"""Tests des lignes vides et de la position sur la page (exemple inventé, sans écran)."""

import json
import os
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QSizeF
from PySide6.QtGui import QTextCursor, QTextDocument
from PySide6.QtWidgets import QApplication

from app.css import ErreurCss, appliquer, vers_css
from app.fenetre import Fenetre
from app.forme import LIGNES_MAX, format_paragraphe_partiel, lire_paragraphe
from app.odt import exporter_odt
from app.page import MiseEnPage
from app.pdf import exporter_pdf
from app.position import groupes, hauteur_ligne, lire_retraits, marques, preparer
from app.projet import enregistrer

appli = QApplication.instance() or QApplication(sys.argv)

PARAGRAPHES = ["Avant", "Mon titre", "Mon sous-titre", "Après", "Fin"]
HAUTEUR = 600.0

S = "{urn:oasis:names:tc:opendocument:xmlns:style:1.0}"
T = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
FO = "{urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0}"


def document_simple(textes=PARAGRAPHES):
    doc = QTextDocument()
    doc.setDocumentMargin(0)
    doc.setPlainText("\n".join(textes))
    doc.setPageSize(QSizeF(400, HAUTEUR))
    return doc


def regler(doc, numero, champ, valeur):
    QTextCursor(doc.findBlockByNumber(numero)).mergeBlockFormat(format_paragraphe_partiel(champ, valeur))


def rect(doc, numero):
    return doc.documentLayout().blockBoundingRect(doc.findBlockByNumber(numero))


class TestPreparer(unittest.TestCase):
    def test_lignes_vides_avant_et_apres(self):
        doc = document_simple()
        regler(doc, 1, "lignes_avant", 3)
        regler(doc, 1, "lignes_apres", 2)
        ligne = hauteur_ligne(doc, doc.findBlockByNumber(1))
        haut_avant = doc.findBlockByNumber(1).blockFormat().topMargin()
        preparer(doc, HAUTEUR)
        fmt = doc.findBlockByNumber(1).blockFormat()
        self.assertAlmostEqual(fmt.topMargin(), haut_avant + 3 * ligne, places=3)
        self.assertAlmostEqual(fmt.bottomMargin(), 2 * ligne, places=3)
        self.assertEqual(doc.toPlainText(), "\n".join(PARAGRAPHES))  # aucun caractère ajouté

    def test_ligne_plus_haute_avec_interligne(self):
        doc = document_simple()
        simple = hauteur_ligne(doc, doc.findBlockByNumber(1))
        regler(doc, 1, "interligne", 2.0)
        self.assertAlmostEqual(hauteur_ligne(doc, doc.findBlockByNumber(1)), 2 * simple, places=3)

    def test_groupe_au_centre_seul_sur_sa_page(self):
        doc = document_simple()
        for n in (1, 2):
            regler(doc, n, "position", "centre")
        self.assertEqual(groupes(doc), [("centre", [1, 2])])
        preparer(doc, HAUTEUR)
        self.assertEqual(doc.pageCount(), 3)
        haut, bas = rect(doc, 1).top(), rect(doc, 2).bottom()
        self.assertEqual(int(haut // HAUTEUR), 1)  # page 2
        self.assertEqual(int(bas // HAUTEUR), 1)  # titre et sous-titre restent ensemble
        dessus = haut - HAUTEUR
        dessous = 2 * HAUTEUR - bas
        self.assertAlmostEqual(dessus, dessous, delta=3)
        self.assertGreaterEqual(rect(doc, 3).top(), 2 * HAUTEUR)  # la suite : page suivante

    def test_en_bas(self):
        doc = document_simple()
        regler(doc, 4, "position", "bas")
        preparer(doc, HAUTEUR)
        self.assertEqual(doc.pageCount(), 2)
        bas = rect(doc, 4).bottom()
        self.assertLess(bas, 2 * HAUTEUR)
        self.assertGreater(bas, 2 * HAUTEUR - 5)

    def test_en_haut(self):
        doc = document_simple()
        regler(doc, 2, "position", "haut")
        preparer(doc, HAUTEUR)
        self.assertEqual(doc.pageCount(), 3)
        self.assertAlmostEqual(rect(doc, 2).top(), HAUTEUR, delta=1)

    def test_premier_paragraphe_sans_page_vide(self):
        doc = document_simple()
        regler(doc, 0, "position", "centre")
        preparer(doc, HAUTEUR)
        self.assertEqual(doc.pageCount(), 2)
        # Un paragraphe vide (sans texte, copie seulement) porte l'espace : Qt ignore l'espace avant du 1er.
        self.assertEqual(doc.findBlockByNumber(0).text(), "")
        self.assertEqual(doc.toPlainText(), "\n" + "\n".join(PARAGRAPHES))
        haut, bas = rect(doc, 1).top(), rect(doc, 1).bottom()
        self.assertAlmostEqual(haut, HAUTEUR - bas, delta=3)

    def test_premier_paragraphe_lignes_vides(self):
        doc = document_simple()
        regler(doc, 0, "lignes_avant", 5)
        ligne = hauteur_ligne(doc, doc.findBlockByNumber(0))
        preparer(doc, HAUTEUR)
        self.assertAlmostEqual(rect(doc, 1).top(), 5 * ligne, delta=1)

    def test_premier_paragraphe_odt_sans_espaceur(self):
        doc = document_simple()
        regler(doc, 0, "lignes_avant", 5)
        preparer(doc, HAUTEUR, espaceur=False)
        self.assertEqual(doc.toPlainText(), "\n".join(PARAGRAPHES))
        self.assertGreater(doc.findBlockByNumber(0).blockFormat().topMargin(), 0)

    def test_positions_differentes_pas_groupees(self):
        doc = document_simple()
        regler(doc, 1, "position", "haut")
        regler(doc, 2, "position", "bas")
        self.assertEqual(groupes(doc), [("haut", [1]), ("bas", [2])])
        preparer(doc, HAUTEUR)
        self.assertEqual(doc.pageCount(), 4)

    def test_trop_haut_commence_en_haut(self):
        doc = document_simple(["Début"] + ["Ligne longue " * 3] * 80)
        for n in range(1, 81):
            regler(doc, n, "position", "centre")
        preparer(doc, HAUTEUR)
        self.assertAlmostEqual(rect(doc, 1).top(), HAUTEUR, delta=1)

    def test_valeurs_refusees(self):
        with self.assertRaises(ValueError):
            format_paragraphe_partiel("lignes_avant", LIGNES_MAX + 1)
        with self.assertRaises(ValueError):
            format_paragraphe_partiel("lignes_apres", -1)
        with self.assertRaises(ValueError):
            format_paragraphe_partiel("position", "milieu")
        with self.assertRaises(ValueError):
            preparer(document_simple(), 0)

    def test_marques(self):
        doc = document_simple()
        regler(doc, 1, "lignes_avant", 1)
        regler(doc, 1, "lignes_apres", 4)
        regler(doc, 1, "position", "centre")
        self.assertEqual(
            marques(doc.findBlockByNumber(1).blockFormat()),
            ["Au centre de la page", "1 ligne vide avant", "4 lignes vides après"],
        )
        self.assertEqual(marques(doc.findBlockByNumber(0).blockFormat()), [])


class TestDansLaFenetre(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        t = os.path.join(self.dossier.name, "t.txt")
        o = os.path.join(self.dossier.name, "o.json")
        ids = [f"S{i + 1:04d}" for i in range(len(PARAGRAPHES))]
        texte = "contenue\n" + "\n\n".join(f"[{i}]\n{p}" for i, p in zip(ids, PARAGRAPHES)) + "\n"
        blocs = [{"id": i, "position": n + 1, "status": "active"} for n, i in enumerate(ids)]
        ordre = "order\n" + json.dumps({"next_sn": f"S{len(ids) + 1:04d}", "blocks": blocs}) + "\n"
        for chemin, contenu in ((t, texte), (o, ordre)):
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
        self.f.montrer_forme()

    def para(self, n, doc=None):
        return lire_paragraphe((doc or self.doc).findBlockByNumber(n).blockFormat())

    def centrer_titre(self):
        for n in (1, 2):
            self.aller(n)
            self.f.actions_position["centre"].trigger()

    def test_barre_lignes_vides(self):
        self.aller(1)
        self.f.choix_lignes_avant.setValue(4)
        self.f.choix_lignes_apres.setValue(2)
        self.assertEqual((self.para(1).lignes_avant, self.para(1).lignes_apres), (4, 2))
        self.assertEqual(self.para(0).lignes_avant, 0)
        self.aller(0)
        self.assertEqual(self.f.choix_lignes_avant.value(), 0)
        self.aller(1)
        self.assertEqual(self.f.choix_lignes_avant.value(), 4)

    def test_menu_position_et_annuler(self):
        self.aller(1)
        self.f.actions_position["bas"].trigger()
        self.assertEqual(self.para(1).position, "bas")
        self.aller(1)
        self.assertTrue(self.f.actions_position["bas"].isChecked())
        self.f.annuler()
        self.assertEqual(self.para(1).position, "aucune")
        self.f.retablir()
        self.assertEqual(self.para(1).position, "bas")

    def test_liste_position_de_la_barre(self):
        self.aller(2)
        self.f.choix_position.setCurrentIndex(self.f.choix_position.findData("haut"))
        self.f.choix_position.activated.emit(self.f.choix_position.currentIndex())
        self.assertEqual(self.para(2).position, "haut")
        self.aller(0)
        self.assertEqual(self.f.choix_position.currentData(), "aucune")
        self.aller(2)
        self.assertEqual(self.f.choix_position.currentData(), "haut")
        self.assertTrue(self.f.actions_position["haut"].isChecked())

    def test_retraits_gauche_droite(self):
        self.aller(3)
        self.f.choix_retrait_gauche.setValue(6.5)
        self.f.choix_retrait_droite.setValue(2)
        self.assertEqual(lire_retraits(self.doc.findBlockByNumber(3).blockFormat()), (6.5, 2.0))
        self.assertEqual(lire_retraits(self.doc.findBlockByNumber(2).blockFormat()), (0.0, 0.0))

    def test_role_garde_le_placement(self):
        self.aller(1)
        self.f.choix_lignes_avant.setValue(3)
        self.f.actions_position["centre"].trigger()
        self.f.appliquer_role("titre")
        self.assertEqual((self.para(1).lignes_avant, self.para(1).position), (3, "centre"))

    def test_msb_garde_tout(self):
        self.centrer_titre()
        self.aller(3)
        self.f.choix_lignes_apres.setValue(5)
        msb = os.path.join(self.dossier.name, "p.msb")
        enregistrer(msb, self.f.octets_texte, self.f.octets_ordre, self.doc, self.f.mise_en_page)
        g = Fenetre()
        try:
            g.charger_projet(msb)
            d = g.zone.document()
            self.assertEqual(self.para(1, d).position, "centre")
            self.assertEqual(self.para(2, d).position, "centre")
            self.assertEqual(self.para(3, d).lignes_apres, 5)
            self.assertEqual(d.toPlainText(), self.doc.toPlainText())
        finally:
            g.close()

    def test_pdf(self):
        self.centrer_titre()
        avant = self.doc.toHtml()
        _, total = exporter_pdf(self.doc, MiseEnPage(entete="En-tête", numero="bas_centre"),
                                os.path.join(self.dossier.name, "s.pdf"))
        self.assertEqual(total, 3)
        self.assertEqual(self.doc.toHtml(), avant)  # le travail n'est pas modifié

    def test_odt(self):
        self.centrer_titre()
        self.aller(4)
        self.f.choix_lignes_avant.setValue(2)
        chemin = exporter_odt(self.doc, MiseEnPage(), os.path.join(self.dossier.name, "s.odt"))
        with zipfile.ZipFile(chemin) as z:
            racine = ET.fromstring(z.read("content.xml"))
        styles = {e.get(S + "name"): e.find(S + "paragraph-properties") for e in racine.iter(S + "style")}
        paras = [e for e in racine.iter() if e.tag in (T + "p", T + "h")]
        self.assertEqual(len(paras), len(PARAGRAPHES))
        props = [styles[p.get(T + "style-name")] for p in paras]
        sauts = [p.get(FO + "break-before") == "page" for p in props]
        self.assertEqual(sauts, [False, True, False, True, False])
        haut_titre = float(props[1].get(FO + "margin-top")[:-2])
        self.assertGreater(haut_titre, 200)  # placé au centre de la page (A4)
        self.assertGreater(float(props[4].get(FO + "margin-top")[:-2]), 20)  # 2 lignes vides

    def test_css_aller_retour(self):
        self.aller(1)
        self.f.appliquer_role("titre")
        self.f.actions_position["centre"].trigger()
        self.f.choix_lignes_avant.setValue(2)
        css = vers_css(self.doc, self.f.mise_en_page, self.f.police_defaut)
        self.assertIn("--position: center;", css)
        self.assertIn("--lignes-avant: 2;", css)
        appliquer(self.doc, self.f.mise_en_page, self.f.police_defaut,
                  "titre { --position: bottom; --lignes-avant: 0; --lignes-apres: 3; margin-left: 8cm; }")
        p = self.para(1)
        self.assertEqual((p.position, p.lignes_avant, p.lignes_apres), ("bas", 0, 3))
        self.assertEqual(lire_retraits(self.doc.findBlockByNumber(1).blockFormat())[0], 8.0)
        for faux in ("titre { --position: milieu; }", "titre { --lignes-avant: 2.5; }",
                     f"titre {{ --lignes-apres: {LIGNES_MAX + 1}; }}"):
            with self.assertRaises(ErreurCss):
                appliquer(self.doc, self.f.mise_en_page, self.f.police_defaut, faux)


if __name__ == "__main__":
    unittest.main()

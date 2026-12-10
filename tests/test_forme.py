"""Tests des groupes Police, Paragraphe et Rôle avec un exemple inventé (sans écran)."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.fenetre import RETOUR_INTERNE, Fenetre
from app.forme import style_liste
from app.roles import lire_role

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

    def test_un_bloc_par_paragraphe_texte_intact(self):
        doc = self.f.zone.document()
        self.assertEqual(doc.blockCount(), 3)
        self.assertEqual(doc.findBlockByNumber(1).text(), "Il pleuvait" + RETOUR_INTERNE + "depuis l'aube.")
        self.assertEqual(doc.findBlockByNumber(2).text(), "Fin.")

    def selectionner(self, n, debut, fin):
        bloc = self.f.zone.document().findBlockByNumber(n)
        c = QTextCursor(bloc)
        c.setPosition(bloc.position() + debut)
        c.setPosition(bloc.position() + fin, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(c)

    def format_a(self, n, i):
        """Format du caractère n° i du paragraphe n."""
        bloc = self.f.zone.document().findBlockByNumber(n)
        c = QTextCursor(bloc)
        c.setPosition(bloc.position() + i + 1)
        return c.charFormat()

    def test_gras_sur_un_seul_paragraphe(self):
        self.aller(1)
        self.f.actions_style["gras"].setChecked(True)
        self.assertEqual(self.format_a(1, 0).fontWeight(), QFont.Weight.Bold)
        self.assertEqual(self.format_a(1, 15).fontWeight(), QFont.Weight.Bold)
        self.assertNotEqual(self.format_a(0, 0).fontWeight(), QFont.Weight.Bold)

    def test_gras_sur_un_mot(self):
        # « Chapitre un » : seulement « un » (caractères 9 à 11)
        self.selectionner(0, 9, 11)
        self.f.actions_style["gras"].setChecked(True)
        self.assertEqual(self.format_a(0, 9).fontWeight(), QFont.Weight.Bold)
        self.assertEqual(self.format_a(0, 10).fontWeight(), QFont.Weight.Bold)
        self.assertNotEqual(self.format_a(0, 0).fontWeight(), QFont.Weight.Bold)
        self.assertEqual(self.f.zone.document().findBlockByNumber(0).text(), "Chapitre un")

    def test_un_reglage_ne_touche_pas_les_autres(self):
        self.selectionner(0, 0, 8)
        self.f.actions_style["italique"].setChecked(True)
        self.selectionner(0, 0, 11)
        self.f.choix_taille.setValue(20)
        self.assertTrue(self.format_a(0, 0).fontItalic())
        self.assertFalse(self.format_a(0, 10).fontItalic())
        self.assertEqual(self.format_a(0, 10).fontPointSize(), 20)

    def test_taille_italique_souligne_barre(self):
        self.aller(2)
        self.f.choix_taille.setValue(20)
        for champ in ("italique", "souligne", "barre"):
            self.f.actions_style[champ].setChecked(True)
        fmt = self.format_a(2, 0)
        self.assertEqual(fmt.fontPointSize(), 20)
        self.assertTrue(fmt.fontItalic())
        self.assertTrue(fmt.fontUnderline())
        self.assertTrue(fmt.fontStrikeOut())

    def test_barre_suit_le_curseur(self):
        self.aller(1)
        self.f.actions_style["italique"].setChecked(True)
        self.aller(0)
        self.assertFalse(self.f.actions_style["italique"].isChecked())
        self.selectionner(1, 0, 3)
        self.assertTrue(self.f.actions_style["italique"].isChecked())

    def test_annuler_efface_la_forme(self):
        self.f.annuler_travail()
        self.assertFalse(self.f.texte_charge)
        self.assertFalse(self.f.barre_police.isEnabled())
        self.assertTrue(self.f.zone.document().isEmpty())

    # ---------- Paragraphe ----------

    def bloc(self, n):
        return self.f.zone.document().findBlockByNumber(n).blockFormat()

    def test_centre_un_paragraphe(self):
        self.aller(1)
        self.f.actions_alignement["centre"].trigger()
        self.assertEqual(self.bloc(1).alignment() & Qt.AlignmentFlag.AlignHCenter, Qt.AlignmentFlag.AlignHCenter)
        self.assertNotEqual(self.bloc(0).alignment() & Qt.AlignmentFlag.AlignHCenter, Qt.AlignmentFlag.AlignHCenter)

    def test_un_seul_alignement_coche(self):
        self.aller(1)
        self.f.actions_alignement["droite"].trigger()
        self.aller(0)
        coches = [k for k, a in self.f.actions_alignement.items() if a.isChecked()]
        self.assertEqual(coches, ["gauche"])

    def test_selection_sur_deux_paragraphes(self):
        doc = self.f.zone.document()
        c = QTextCursor(doc)
        c.setPosition(doc.findBlockByNumber(0).position() + 3)
        c.setPosition(doc.findBlockByNumber(1).position() + 3, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(c)
        self.f.choix_retrait.setValue(1.25)
        self.assertGreater(self.bloc(0).textIndent(), 0)
        self.assertGreater(self.bloc(1).textIndent(), 0)
        self.assertEqual(self.bloc(2).textIndent(), 0)

    def test_interligne_et_espaces(self):
        self.aller(2)
        self.f.choix_interligne.setValue(1.5)
        self.f.choix_avant.setValue(12)
        self.f.choix_apres.setValue(0)
        self.aller(0)
        self.assertEqual(self.f.choix_avant.value(), 0)
        self.aller(2)
        self.assertEqual(self.f.choix_interligne.value(), 1.5)
        self.assertEqual(self.f.choix_avant.value(), 12)
        self.assertEqual(self.f.choix_apres.value(), 0)

    def test_paragraphe_ne_touche_pas_police_ni_texte(self):
        self.selectionner(0, 9, 11)
        self.f.actions_style["gras"].setChecked(True)
        self.aller(0)
        self.f.actions_alignement["justifie"].trigger()
        self.assertEqual(self.format_a(0, 9).fontWeight(), QFont.Weight.Bold)
        self.assertEqual(self.f.zone.document().findBlockByNumber(0).text(), "Chapitre un")

    # ---------- Champs numériques ----------

    def test_retrait_libre_avec_point_ou_virgule(self):
        self.aller(1)
        champ = self.f.choix_retrait
        for saisie, attendu in (("1.3", 1.3), ("0,7", 0.7)):
            champ.lineEdit().selectAll()
            QTest.keyClicks(champ, saisie)
            QTest.keyClick(champ, Qt.Key.Key_Return)
            self.assertAlmostEqual(champ.value(), attendu)
            self.assertAlmostEqual(self.bloc(1).textIndent(), attendu * 96 / 2.54, places=3)

    def test_interligne_libre(self):
        self.aller(0)
        champ = self.f.choix_interligne
        champ.lineEdit().selectAll()
        QTest.keyClicks(champ, "1,8")
        QTest.keyClick(champ, Qt.Key.Key_Return)
        self.aller(1)
        self.aller(0)
        self.assertAlmostEqual(champ.value(), 1.8)

    def test_fleches_du_clavier(self):
        self.aller(2)
        for champ, attendu in (
            (self.f.choix_taille, 13),
            (self.f.choix_apres, 9),
            (self.f.choix_retrait, 0.1),
            (self.f.choix_interligne, 1.05),
        ):
            QTest.keyClick(champ, Qt.Key.Key_Up)
            self.assertAlmostEqual(champ.value(), attendu)
            QTest.keyClick(champ, Qt.Key.Key_Down)
            QTest.keyClick(champ, Qt.Key.Key_Up)
            self.assertAlmostEqual(champ.value(), attendu)
        self.aller(0)
        self.aller(2)
        self.assertEqual(self.f.choix_taille.value(), 13)
        self.assertAlmostEqual(self.f.choix_retrait.value(), 0.1)

    # ---------- Rôle du bloc ----------

    def choisir_role(self, cle):
        i = self.f.choix_role.findData(cle)
        self.f.choix_role.setCurrentIndex(i)
        self.f.choix_role.activated.emit(i)

    def test_role_par_defaut(self):
        for n in range(3):
            self.assertEqual(lire_role(self.bloc(n)), "paragraphe")

    def test_titre(self):
        self.aller(0)
        self.choisir_role("titre")
        self.assertEqual(lire_role(self.bloc(0)), "titre")
        self.assertEqual(self.format_a(0, 0).fontPointSize(), 20)
        self.assertEqual(self.format_a(0, 0).fontWeight(), QFont.Weight.Bold)
        self.assertEqual(self.f.actions_alignement["centre"].isChecked(), True)
        self.assertEqual(lire_role(self.bloc(1)), "paragraphe")
        self.assertEqual(self.f.zone.document().findBlockByNumber(0).text(), "Chapitre un")

    def test_role_sur_plusieurs_paragraphes(self):
        doc = self.f.zone.document()
        c = QTextCursor(doc)
        c.setPosition(doc.findBlockByNumber(1).position() + 2)
        c.setPosition(doc.findBlockByNumber(2).position() + 1, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(c)
        self.choisir_role("citation")
        self.assertEqual(lire_role(self.bloc(0)), "paragraphe")
        self.assertEqual(lire_role(self.bloc(1)), "citation")
        self.assertEqual(lire_role(self.bloc(2)), "citation")
        self.assertTrue(self.format_a(1, 14).fontItalic())
        self.assertGreater(self.bloc(1).leftMargin(), 0)

    def test_role_puis_reglage_garde_le_role(self):
        self.aller(2)
        self.choisir_role("signature")
        self.f.actions_alignement["gauche"].trigger()
        self.aller(0)
        self.aller(2)
        self.assertEqual(self.f.choix_role.currentData(), "signature")
        self.assertTrue(self.f.actions_alignement["gauche"].isChecked())

    # ---------- Listes ----------

    def style(self, n):
        return style_liste(self.f.zone.document().findBlockByNumber(n))

    def selectionner_blocs(self, a, b):
        doc = self.f.zone.document()
        c = QTextCursor(doc)
        c.setPosition(doc.findBlockByNumber(a).position())
        c.setPosition(doc.findBlockByNumber(b).position() + 1, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(c)

    def test_puces_bascule(self):
        self.aller(1)
        self.f.actions_liste["puces"].trigger()
        self.assertEqual(self.style(1), "puces")
        self.assertIsNone(self.style(0))
        self.f.actions_liste["puces"].trigger()
        self.assertIsNone(self.style(1))
        self.assertEqual(self.f.zone.document().findBlockByNumber(1).text(), "Il pleuvait" + RETOUR_INTERNE + "depuis l'aube.")

    def test_numeros_sur_plusieurs_paragraphes(self):
        self.selectionner_blocs(0, 2)
        self.f.actions_liste["numeros"].trigger()
        doc = self.f.zone.document()
        self.assertEqual([self.style(n) for n in range(3)], ["numeros"] * 3)
        liste = doc.findBlockByNumber(0).textList()
        self.assertIs(liste, doc.findBlockByNumber(2).textList())
        self.assertEqual(liste.itemText(doc.findBlockByNumber(2)), "3.")
        self.assertEqual(doc.findBlockByNumber(0).text(), "Chapitre un")

    def test_passer_des_puces_aux_numeros(self):
        self.aller(0)
        self.f.actions_liste["puces"].trigger()
        self.f.actions_liste["numeros"].trigger()
        self.assertEqual(self.style(0), "numeros")
        self.assertFalse(self.f.actions_liste["puces"].isChecked())
        self.assertTrue(self.f.actions_liste["numeros"].isChecked())

    def test_barre_suit_la_liste(self):
        self.aller(2)
        self.f.actions_liste["puces"].trigger()
        self.aller(0)
        self.assertFalse(self.f.actions_liste["puces"].isChecked())
        self.aller(2)
        self.assertTrue(self.f.actions_liste["puces"].isChecked())

    def test_role_garde_la_liste(self):
        self.aller(1)
        self.f.actions_liste["numeros"].trigger()
        self.choisir_role("citation")
        self.assertEqual(self.style(1), "numeros")


if __name__ == "__main__":
    unittest.main()

"""Tests multisélection avec Ctrl, avec un exemple inventé (sans écran)."""

import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.forme import lire_forme, lire_paragraphe
from app.multiselection import Morceaux
from app.roles import lire_role
from test_projet import ORDRE, TEXTE, morceaux

appli = QApplication.instance() or QApplication(sys.argv)


class TestMorceaux(unittest.TestCase):
    def test_ajouter_trie(self):
        m = Morceaux()
        m.ajouter(10, 20)
        m.ajouter(1, 3)
        self.assertEqual(m.liste, [(1, 3), (10, 20)])

    def test_sens_inverse(self):
        m = Morceaux()
        m.ajouter(8, 2)
        self.assertEqual(m.liste, [(2, 8)])

    def test_chevauchement_reunit(self):
        m = Morceaux()
        m.ajouter(1, 5)
        m.ajouter(10, 12)
        m.ajouter(4, 11)
        self.assertEqual(m.liste, [(1, 12)])

    def test_vide_refuse(self):
        with self.assertRaises(ValueError):
            Morceaux().ajouter(3, 3)

    def test_retirer(self):
        m = Morceaux()
        m.ajouter(1, 5)
        m.ajouter(10, 12)
        self.assertFalse(m.retirer_a(7))
        self.assertTrue(m.retirer_a(10))
        self.assertEqual(m.liste, [(1, 5)])
        m.vider()
        self.assertFalse(m)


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

    def bloc(self, n):
        return self.doc.findBlockByNumber(n)

    def choisir_blocs(self, *numeros):
        for n in numeros:
            b = self.bloc(n)
            self.f.zone.morceaux.ajouter(b.position(), b.position() + b.length() - 1)
        self.f.zone.maj_surlignage()
        self.f.zone.setTextCursor(QTextCursor(self.bloc(numeros[-1])))

    def gras(self, n):
        c = QTextCursor(self.bloc(n))
        c.movePosition(QTextCursor.MoveOperation.Right)
        return lire_forme(c.charFormat(), self.f.police_defaut).gras

    def test_police_sur_tous_les_morceaux_un_seul_pas(self):
        avant = morceaux(self.doc)
        self.choisir_blocs(0, 4)
        self.f.changer("gras", True)
        self.assertEqual([self.gras(n) for n in range(5)], [True, False, False, False, True])
        self.assertEqual(self.doc.toPlainText(), self.texte)
        self.f.annuler()
        self.assertEqual(morceaux(self.doc), avant)
        self.assertFalse(self.f.action_annuler.isEnabled())

    def test_morceau_partiel(self):
        b = self.bloc(0)  # « Chapitre un » : seulement « Chapitre »
        self.f.zone.morceaux.ajouter(b.position(), b.position() + 8)
        b4 = self.bloc(4)
        self.f.zone.morceaux.ajouter(b4.position(), b4.position() + 3)
        self.f.changer("italique", True)
        c = QTextCursor(b)
        c.setPosition(b.position() + 3)
        self.assertTrue(c.charFormat().fontItalic())
        c.setPosition(b.position() + 11)
        self.assertFalse(c.charFormat().fontItalic())

    def test_role_et_paragraphe(self):
        self.choisir_blocs(0, 2)
        self.f.appliquer_role("titre")
        self.f.changer_paragraphe("alignement", "centre")
        self.assertEqual([lire_role(self.bloc(n).blockFormat()) for n in (0, 2)], ["titre", "titre"])
        self.assertNotEqual(lire_role(self.bloc(1).blockFormat()), "titre")
        self.assertEqual(lire_paragraphe(self.bloc(2).blockFormat()).alignement, "centre")
        self.assertNotEqual(lire_paragraphe(self.bloc(1).blockFormat()).alignement, "centre")
        self.f.annuler()
        self.f.annuler()
        self.assertFalse(self.f.action_annuler.isEnabled())
        self.assertEqual(self.doc.toPlainText(), self.texte)

    def test_liste_sur_blocs_separes(self):
        self.choisir_blocs(1, 3)
        self.f.changer_liste("numeros", True)
        liste = self.bloc(1).textList()
        self.assertIsNotNone(liste)
        self.assertIs(self.bloc(3).textList(), liste)
        self.assertIsNone(self.bloc(2).textList())
        self.f.changer_liste("numeros", False)
        self.assertIsNone(self.bloc(1).textList())
        self.assertIsNone(self.bloc(3).textList())

    def test_sans_morceau_comme_avant(self):
        self.f.zone.setTextCursor(QTextCursor(self.bloc(1)))
        self.f.changer("gras", True)
        self.assertEqual([self.gras(n) for n in range(5)], [False, True, False, False, False])

    # ----- Souris et clavier -----

    def montrer(self):
        self.f.resize(900, 700)
        self.f.show()
        QApplication.processEvents()
        return self.f.zone

    def souris(self, type_, position, bouton, boutons, touches):
        zone = self.f.zone
        p = self.point(position)
        e = QMouseEvent(type_, QPointF(p), QPointF(zone.viewport().mapToGlobal(p)), bouton, boutons, touches)
        QApplication.sendEvent(zone.viewport(), e)

    def test_ctrl_glisser_ajoute_un_morceau(self):
        zone = self.montrer()
        gauche, ctrl, rien = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier, Qt.MouseButton.NoButton
        for n in (0, 2):
            b = self.bloc(n)
            debut, fin = b.position(), b.position() + b.length() - 1
            self.souris(QEvent.Type.MouseButtonPress, debut, gauche, gauche, ctrl)
            self.souris(QEvent.Type.MouseMove, fin, rien, gauche, ctrl)
            self.souris(QEvent.Type.MouseButtonRelease, fin, gauche, rien, ctrl)
        b0, b2 = self.bloc(0), self.bloc(2)
        self.assertEqual(zone.morceaux.liste, [
            (b0.position(), b0.position() + b0.length() - 1),
            (b2.position(), b2.position() + b2.length() - 1),
        ])
        self.assertFalse(zone.textCursor().hasSelection())
        self.f.changer("gras", True)
        self.assertEqual([self.gras(n) for n in range(5)], [True, False, True, False, False])

    def point(self, position):
        c = QTextCursor(self.doc)
        c.setPosition(position)
        return self.f.zone.cursorRect(c).center()

    def test_ctrl_clic_garde_puis_enleve(self):
        zone = self.montrer()
        b0, b2 = self.bloc(0), self.bloc(2)
        c = QTextCursor(b0)
        c.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        zone.setTextCursor(c)
        # Ctrl + clic ailleurs : la sélection en cours devient un morceau
        QTest.mouseClick(zone.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier,
                         self.point(b2.position() + 2))
        self.assertEqual(zone.morceaux.liste, [(b0.position(), b0.position() + b0.length() - 1)])
        self.assertEqual(len(zone.extraSelections()), 1)
        # Ctrl + clic sur le morceau : il est enlevé
        QTest.mouseClick(zone.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.ControlModifier,
                         self.point(b0.position() + 2))
        self.assertFalse(zone.morceaux)
        self.assertEqual(zone.extraSelections(), [])

    def test_clic_simple_et_echap_vident(self):
        zone = self.montrer()
        self.choisir_blocs(0, 4)
        QTest.mouseClick(zone.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                         self.point(self.bloc(2).position() + 1))
        self.assertFalse(zone.morceaux)
        self.choisir_blocs(0, 4)
        QTest.keyClick(zone, Qt.Key.Key_Escape)
        self.assertFalse(zone.morceaux)
        self.assertEqual(zone.extraSelections(), [])

    def test_nouveau_texte_vide_les_morceaux(self):
        self.choisir_blocs(0)
        self.f.afficher(self.t, self.o)
        self.assertFalse(self.f.zone.morceaux)
        self.choisir_blocs(0)
        self.f.annuler_travail()
        self.assertFalse(self.f.zone.morceaux)


if __name__ == "__main__":
    unittest.main()

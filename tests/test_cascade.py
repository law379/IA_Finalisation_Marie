"""Tests des styles en cascade, avec un exemple inventé (sans écran)."""

import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication

from app.cascade import ErreurCascade, cascader, enlever, lire_cascade, regler, titres
from app.fenetre import Fenetre
from app.forme import TAILLE_DEFAUT, lire_forme
from app.projet import enregistrer
from test_projet import ORDRE, TEXTE, morceaux

appli = QApplication.instance() or QApplication(sys.argv)

# Blocs de l'exemple : 0 Chapitre un, 1 Il pleuvait…, 2 Premier point, 3 Second point, 4 Fin.


class FauxDialogue:
    """Remplace la fenêtre de réglage : répond tout de suite."""

    reponse = ("appliquer", ("Serif", 14))

    def __init__(self, parent, police, taille, portee):
        self.portee = portee
        FauxDialogue.derniere_portee = portee

    def exec(self):
        return True

    @property
    def choix(self):
        return FauxDialogue.reponse[0]

    def valeur(self):
        return FauxDialogue.reponse[1]


class TestCascade(unittest.TestCase):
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
        FauxDialogue.reponse = ("appliquer", ("Serif", 14))
        patch = mock.patch("app.fenetre.DialogueCascade", FauxDialogue)
        patch.start()
        self.addCleanup(patch.stop)

    def tearDown(self):
        self.f.close()
        self.dossier.cleanup()

    def bloc(self, n):
        return self.doc.findBlockByNumber(n)

    def role(self, n, cle):
        self.f.zone.vider_morceaux()
        self.f.zone.setTextCursor(QTextCursor(self.bloc(n)))
        self.f.appliquer_role(cle)

    def forme(self, n, decalage=1):
        c = QTextCursor(self.bloc(n))
        c.setPosition(self.bloc(n).position() + decalage)
        return lire_forme(c.charFormat(), self.f.police_defaut)

    def police_taille(self, n):
        f = self.forme(n)
        return f.police, f.taille

    def test_texte_sous_titre(self):
        self.role(0, "titre")
        self.f.regler_cascade()
        self.assertEqual(lire_cascade(self.bloc(0)), ("Serif", 14))
        for n in (1, 2, 3, 4):
            self.assertEqual(self.police_taille(n), ("Serif", 14))
        self.assertEqual(self.forme(0).taille, 20)  # le Titre garde sa taille
        self.assertEqual(self.doc.toPlainText(), self.texte)

    def test_avant_premier_titre_inchange(self):
        self.role(2, "titre")
        self.f.regler_cascade()
        for n in (0, 1):
            self.assertEqual(self.police_taille(n), (self.f.police_defaut, TAILLE_DEFAUT))
        for n in (3, 4):
            self.assertEqual(self.police_taille(n), ("Serif", 14))

    def test_gras_garde(self):
        self.f.zone.setTextCursor(QTextCursor(self.bloc(1)))
        self.f.changer("gras", True)
        self.role(0, "titre")
        self.f.regler_cascade()
        self.assertTrue(self.forme(1).gras)
        self.assertEqual(self.police_taille(1), ("Serif", 14))

    def test_autres_roles_pas_touches(self):
        self.role(0, "titre")
        self.role(2, "citation")
        self.role(3, "sous_titre")
        self.f.regler_cascade()
        self.assertNotEqual(self.forme(2).taille, 14)
        self.assertEqual(self.forme(3).taille, 15)
        self.assertEqual(self.police_taille(4), ("Serif", 14))  # le Sous-titre ne coupe pas la cascade

    def test_nouveau_titre_automatique(self):
        self.role(0, "titre")
        self.f.regler_cascade()
        self.role(3, "titre")  # hérite de la cascade du Titre au-dessus
        self.assertEqual(lire_cascade(self.bloc(3)), ("Serif", 14))
        self.assertEqual(self.police_taille(4), ("Serif", 14))

    def test_paragraphe_ajoute_dans_la_cascade(self):
        self.role(0, "titre")
        self.role(2, "citation")
        self.f.regler_cascade()
        self.role(2, "paragraphe")  # redevient Paragraphe : suit la cascade
        self.assertEqual(self.police_taille(2), ("Serif", 14))

    def test_titre_enleve_texte_revient(self):
        self.role(0, "titre")
        self.f.regler_cascade()
        self.role(0, "paragraphe")
        for n in (1, 2, 3, 4):
            self.assertEqual(self.police_taille(n), (self.f.police_defaut, TAILLE_DEFAUT))

    def test_reglage_a_la_main_garde(self):
        self.role(0, "titre")
        self.f.regler_cascade()
        self.f.zone.setTextCursor(QTextCursor(self.bloc(1)))
        self.f.changer("taille", 18)
        self.role(3, "citation")  # une autre action ne défait pas le réglage à la main
        self.assertEqual(self.forme(1).taille, 18)

    def test_changer_la_cascade(self):
        self.role(0, "titre")
        self.f.regler_cascade()
        FauxDialogue.reponse = ("appliquer", ("Sans", 11))
        self.f.regler_cascade()
        self.assertEqual(self.police_taille(4), ("Sans", 11))

    def test_enlever(self):
        self.role(0, "titre")
        self.f.regler_cascade()
        FauxDialogue.reponse = ("enlever", None)
        self.f.regler_cascade()
        self.assertIsNone(lire_cascade(self.bloc(0)))
        self.assertEqual(self.police_taille(2), (self.f.police_defaut, TAILLE_DEFAUT))

    def test_multiselection_seulement_titres_choisis(self):
        self.role(0, "titre")
        self.role(2, "titre")
        b = self.bloc(2)
        self.f.zone.morceaux.ajouter(b.position(), b.position() + 3)
        self.f.regler_cascade()
        self.assertIn("Ctrl (1)", FauxDialogue.derniere_portee)
        self.assertIsNone(lire_cascade(self.bloc(0)))
        self.assertEqual(self.police_taille(1), (self.f.police_defaut, TAILLE_DEFAUT))
        self.assertEqual(self.police_taille(3), ("Serif", 14))

    def test_multiselection_sans_titre_refusee(self):
        self.role(0, "titre")
        b = self.bloc(1)
        self.f.zone.morceaux.ajouter(b.position(), b.position() + 3)
        with mock.patch("app.fenetre.QMessageBox.warning") as alerte:
            self.f.regler_cascade()
        alerte.assert_called_once()
        self.assertIsNone(lire_cascade(self.bloc(0)))

    def test_sans_titre_refuse(self):
        with mock.patch("app.fenetre.QMessageBox.warning") as alerte:
            self.f.regler_cascade()
        alerte.assert_called_once()
        self.assertIn("Aucun Titre", alerte.call_args[0][2])

    def test_un_seul_pas_annuler_retablir(self):
        self.role(0, "titre")
        avant = morceaux(self.doc)
        self.f.regler_cascade()
        apres = morceaux(self.doc)
        self.f.annuler()
        self.assertEqual(morceaux(self.doc), avant)
        self.f.retablir()
        self.assertEqual(morceaux(self.doc), apres)
        self.assertEqual(self.doc.toPlainText(), self.texte)

    def test_msb_garde_la_cascade(self):
        self.role(0, "titre")
        self.f.regler_cascade()
        attendu = morceaux(self.doc)
        chemin = os.path.join(self.dossier.name, "p.msb")
        enregistrer(chemin, self.f.octets_texte, self.f.octets_ordre, self.doc, self.f.mise_en_page)
        autre = Fenetre()
        try:
            autre.charger_projet(chemin)
            self.assertEqual(morceaux(autre.zone.document()), attendu)
            self.assertEqual(lire_cascade(autre.zone.document().findBlockByNumber(0)), ("Serif", 14))
        finally:
            autre.close()


class TestFonctions(unittest.TestCase):
    def setUp(self):
        self.f = Fenetre()
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        t = os.path.join(dossier.name, "t.txt")
        o = os.path.join(dossier.name, "o.json")
        for chemin, contenu in ((t, TEXTE), (o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f.afficher(t, o)
        self.doc = self.f.zone.document()

    def tearDown(self):
        self.f.close()

    def test_valeurs_invalides(self):
        self.f.zone.setTextCursor(QTextCursor(self.doc.begin()))
        self.f.appliquer_role("titre")
        for police, taille in (("", 12), ("Serif", 0), ("Serif", 500), ("Serif", True)):
            with self.assertRaises(ErreurCascade):
                regler(titres(self.doc), police, taille)

    def test_refus_hors_titre(self):
        with self.assertRaises(ErreurCascade):
            regler([self.doc.begin()], "Serif", 12)
        with self.assertRaises(ErreurCascade):
            regler([], "Serif", 12)
        with self.assertRaises(ErreurCascade):
            enlever([])

    def test_rien_a_faire(self):
        self.assertEqual(cascader(self.doc, self.f.police_defaut), 0)


if __name__ == "__main__":
    unittest.main()

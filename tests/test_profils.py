"""Tests des profils utilisateur, avec un exemple inventé (sans écran)."""

import json
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication, QMessageBox

from app.cascade import lire_cascade
from app.fenetre import Fenetre, RETOUR_INTERNE
from app.forme import lire_forme, lire_paragraphe
from app.modeles import MODELES
from app.page import MiseEnPage
from app.profils import (
    MODELE_AUCUN,
    DialogueProfil,
    DialogueProfils,
    ErreurProfil,
    Profil,
    dict_en_profil,
    ecrire_profils,
    lire_profils,
    profil_en_dict,
    remplir_avec_modele,
    roles_depart,
    verifier_nom,
)
from app.roles import ROLES, lire_role

TEXTE = (
    "contenue\n[S0001]\nChapitre un\n\n[S0002]\nIl pleuvait\ndepuis l'aube.\n\n"
    "[S0003]\nChapitre deux\n\n[S0004]\nFin.\n"
)
ORDRE = (
    'order\n{"next_sn": "S0005", "blocks": ['
    '{"id": "S0001", "position": 1, "status": "active"},'
    '{"id": "S0002", "position": 2, "status": "active"},'
    '{"id": "S0003", "position": 3, "status": "active"},'
    '{"id": "S0004", "position": 4, "status": "active"}]}\n'
)
LU = f"Chapitre un\u2029Il pleuvait{RETOUR_INTERNE}depuis l'aube.\u2029Chapitre deux\u2029Fin."

appli = QApplication.instance() or QApplication(sys.argv)


def profil_essai(nom="Mon roman"):
    p = Profil(nom=nom)
    p.roles["paragraphe"]["police"].update({"police": "Police Essai", "taille": 13})
    p.roles["paragraphe"]["paragraphe"].update({"alignement": "justifie", "retrait": 0.7, "espace_apres": 0})
    p.roles["titre"]["police"].update({"police": "Police Titre", "taille": 24, "italique": True})
    p.roles["titre"]["paragraphe"].update({"espace_avant": 36})
    p.page = replace(p.page, format="A5", haut=2.0, numero="bas_centre")
    return p


class Base(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.t = os.path.join(self.dossier.name, "t.txt")
        self.o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((self.t, TEXTE), (self.o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.chemin = os.path.join(self.dossier.name, "app", "profils.json")
        self.fenetres = []

    def tearDown(self):
        for f in self.fenetres:
            f.close()
        self.dossier.cleanup()

    def fenetre(self, chemin=None):
        f = Fenetre(chemin)
        self.fenetres.append(f)
        return f

    def charger(self, f):
        f.afficher(self.t, self.o)
        return f.zone.document()

    @staticmethod
    def forme(doc, n, police_app="App"):
        bloc = doc.findBlockByNumber(n)
        return lire_forme(bloc.begin().fragment().charFormat(), police_app)

    @staticmethod
    def para(doc, n):
        return lire_paragraphe(doc.findBlockByNumber(n).blockFormat())

    @staticmethod
    def role(f, n, cle):
        f.zone.setTextCursor(QTextCursor(f.zone.document().findBlockByNumber(n)))
        f.appliquer_role(cle)


class TestDonnees(Base):
    def test_depart_egal_aux_roles(self):
        roles = roles_depart()
        self.assertEqual(list(roles), list(ROLES))
        self.assertEqual(roles["titre"]["police"]["taille"], 20)
        self.assertTrue(roles["titre"]["police"]["gras"])
        self.assertEqual(roles["titre"]["paragraphe"]["alignement"], "centre")
        self.assertEqual(roles["citation"]["marge"], 1.0)
        self.assertEqual(roles["paragraphe"]["police"]["police"], "")  # police de l'app

    def test_aller_retour(self):
        p = profil_essai()
        p.cascade = ("Police Cascade", 14)
        p.modele = "roman"
        p.sortie = "odt"
        p.mode_css = True
        p.dossier_entree = "entree"
        self.assertEqual(dict_en_profil(json.loads(json.dumps(profil_en_dict(p)))), p)

    def test_fichier_aller_retour(self):
        ecrire_profils(self.chemin, [profil_essai(), Profil(nom="Lettres")], "Lettres")
        profils, actif = lire_profils(self.chemin)
        self.assertEqual([p.nom for p in profils], ["Mon roman", "Lettres"])
        self.assertEqual(actif, "Lettres")
        self.assertEqual(profils[0], profil_essai())

    def test_pas_de_fichier(self):
        self.assertEqual(lire_profils(self.chemin), ([], None))

    def test_fichiers_abimes_refuses(self):
        bon = {"format_profils": 1, "actif": None, "profils": [profil_en_dict(profil_essai())]}
        mauvais = []
        d = json.loads(json.dumps(bon)); d["profils"][0]["roles"]["titre"]["police"]["taille"] = 500; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["profils"][0]["roles"]["titre"]["paragraphe"]["alignement"] = "x"; mauvais.append(d)
        d = json.loads(json.dumps(bon)); del d["profils"][0]["roles"]["date"]; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["profils"][0]["modele"] = "inconnu"; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["profils"][0]["sortie"] = "docx"; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["profils"][0]["page"]["format"] = 3; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["profils"][0]["en_trop"] = 1; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["actif"] = "Personne"; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["profils"].append(d["profils"][0]); mauvais.append(d)  # même nom
        d = json.loads(json.dumps(bon)); d["format_profils"] = 2; mauvais.append(d)
        d = json.loads(json.dumps(bon)); d["profils"][0]["roles"]["titre"]["police"]["gras"] = 1; mauvais.append(d)
        os.makedirs(os.path.dirname(self.chemin))
        for i, d in enumerate(mauvais):
            with self.subTest(i=i):
                with open(self.chemin, "w", encoding="utf-8") as f:
                    json.dump(d, f)
                with self.assertRaises(ErreurProfil) as e:
                    lire_profils(self.chemin)
                self.assertIn(self.chemin, str(e.exception))  # dit quel fichier
        with open(self.chemin, "w", encoding="utf-8") as f:
            f.write("{pas du json")
        with self.assertRaises(ErreurProfil):
            lire_profils(self.chemin)

    def test_noms(self):
        profils = [Profil(nom="Roman")]
        self.assertEqual(verifier_nom("  Lettres ", profils), "Lettres")
        for nom in ("", "   ", "roman", "x" * 61):
            with self.subTest(nom=nom), self.assertRaises(ErreurProfil):
                verifier_nom(nom, profils)
        self.assertEqual(verifier_nom("Roman", profils, ancien="Roman"), "Roman")  # garder son nom

    def test_remplir_avec_modele(self):
        p = Profil(nom="P")
        titre_avant = dict(p.roles["titre"]["paragraphe"])
        remplir_avec_modele(p, "roman")
        self.assertEqual(p.modele, "roman")
        self.assertEqual(p.page.format, "A5")
        self.assertTrue(p.page.miroir)
        self.assertEqual(p.roles["paragraphe"]["paragraphe"]["alignement"], "justifie")
        self.assertEqual(p.roles["titre"]["paragraphe"], titre_avant)  # le reste ne change pas
        remplir_avec_modele(p, MODELE_AUCUN)
        self.assertEqual(p.modele, MODELE_AUCUN)
        self.assertEqual(p.page.format, "A5")  # les réglages restent
        with self.assertRaises(ErreurProfil):
            remplir_avec_modele(p, "inconnu")


class TestFenetre(Base):
    def test_sans_profil_comme_avant(self):
        f = self.fenetre()
        doc = self.charger(f)
        self.assertEqual(f.mise_en_page, MiseEnPage())
        self.assertEqual(f.info_profil.text(), "Profil : aucun.")
        self.assertFalse(f.action_appliquer_profil.isEnabled())
        self.assertEqual(self.para(doc, 0).alignement, "gauche")

    def test_nouveau_texte_prend_le_profil_actif(self):
        ecrire_profils(self.chemin, [profil_essai()], "Mon roman")
        f = self.fenetre(self.chemin)
        self.assertEqual(f.info_profil.text(), "Profil : Mon roman.")
        doc = self.charger(f)
        self.assertEqual(doc.toRawText(), LU)  # texte jamais touché
        self.assertEqual(self.forme(doc, 1).police, "Police Essai")
        self.assertEqual(self.forme(doc, 1).taille, 13)
        self.assertEqual(self.para(doc, 1).alignement, "justifie")
        self.assertAlmostEqual(self.para(doc, 1).retrait, 0.7)
        self.assertEqual(f.mise_en_page.format, "A5")
        self.assertEqual(f.mise_en_page.numero, "bas_centre")
        self.assertFalse(f.historique.peut_annuler())  # point de départ du travail
        self.assertTrue(f.action_appliquer_profil.isEnabled())

    def test_role_donne_plus_tard_prend_le_profil(self):
        ecrire_profils(self.chemin, [profil_essai()], "Mon roman")
        f = self.fenetre(self.chemin)
        doc = self.charger(f)
        self.role(f, 0, "titre")
        forme = self.forme(doc, 0)
        self.assertEqual((forme.police, forme.taille, forme.italique), ("Police Titre", 24, True))
        self.assertEqual(self.para(doc, 0).espace_avant, 36)
        self.role(f, 0, "paragraphe")  # retour : réglage du texte du profil
        self.assertEqual(self.forme(doc, 0).police, "Police Essai")
        self.assertEqual(self.para(doc, 0).alignement, "justifie")

    def test_appliquer_au_travail_en_cours(self):
        f = self.fenetre(self.chemin)
        doc = self.charger(f)
        self.role(f, 0, "titre")
        f.garder_profils([profil_essai()], "Mon roman")
        f.appliquer_profil_actif()
        self.assertEqual(self.forme(doc, 0).police, "Police Titre")
        self.assertEqual(self.forme(doc, 1).police, "Police Essai")
        self.assertEqual(lire_role(doc.findBlockByNumber(0).blockFormat()), "titre")  # les rôles restent
        self.assertEqual(f.mise_en_page.format, "A5")
        f.annuler()  # un seul pas d'Annuler
        self.assertEqual(f.mise_en_page.format, "A4")
        self.assertNotEqual(self.forme(doc, 1).police, "Police Essai")
        self.assertEqual(doc.toRawText(), LU)

    def test_modele_et_cascade_du_profil(self):
        p = profil_essai()
        remplir_avec_modele(p, "roman")
        p.cascade = ("Police Cascade", 15)
        f = self.fenetre(self.chemin)
        doc = self.charger(f)
        self.role(f, 0, "titre")
        self.role(f, 2, "titre")
        f.garder_profils([p], p.nom)
        f.appliquer_profil_actif()
        self.assertFalse(self.para(doc, 0).nouvelle_page)  # jamais sur le 1er paragraphe
        self.assertTrue(self.para(doc, 2).nouvelle_page)  # roman : chapitre sur nouvelle page
        self.assertEqual(lire_cascade(doc.findBlockByNumber(0)), ("Police Cascade", 15))
        self.assertEqual(self.forme(doc, 1).police, "Police Cascade")
        self.assertEqual(self.forme(doc, 1).taille, 15)
        self.assertEqual(f.mise_en_page.format, MODELES["roman"][1]["format"])

    def test_depuis_le_travail_en_cours(self):
        f = self.fenetre(self.chemin)
        doc = self.charger(f)
        self.role(f, 0, "titre")
        f.zone.setTextCursor(QTextCursor(doc.findBlockByNumber(1)))
        f.changer_paragraphe("alignement", "droite")
        f.changer("taille", 17)
        f.mise_en_page = replace(f.mise_en_page, format="A5")
        from app.profils import profil_du_travail

        p = profil_du_travail("Copie", doc, f.mise_en_page, f.police_defaut)
        self.assertEqual(p.roles["paragraphe"]["paragraphe"]["alignement"], "droite")
        self.assertEqual(p.roles["paragraphe"]["police"]["taille"], 17)
        self.assertEqual(p.roles["titre"]["police"]["taille"], 20)
        self.assertEqual(p.page.format, "A5")
        self.assertEqual(p.roles["citation"], roles_depart()["citation"])  # absent du texte : départ

    def test_habitudes(self):
        sortie = os.path.join(self.dossier.name, "sortie")
        os.mkdir(sortie)
        p = profil_essai()
        p.dossier_sortie = sortie
        p.dossier_entree = self.dossier.name
        p.mode_css = True
        p.sortie = "odt"
        ecrire_profils(self.chemin, [p], p.nom)
        f = self.fenetre(self.chemin)
        self.assertEqual(f.dossier_sortie, sortie)
        self.assertIn("(profil)", f.info_sortie.text())
        self.assertEqual(f.dossier_entree(), self.dossier.name)
        f.show()
        self.charger(f)
        self.assertTrue(f.panneau_css.isVisible())
        with mock.patch.object(f, "sortie_odt") as odt, mock.patch.object(f, "sortie_pdf") as pdf:
            f.sortie_preferee()
        odt.assert_called_once()
        pdf.assert_not_called()
        f.choisir_profil_actif(None)  # le dossier venait du profil : il part avec lui
        self.assertIsNone(f.dossier_sortie)
        self.assertEqual(f.info_sortie.text(), "Sortie : aucun dossier choisi.")
        self.assertEqual(lire_profils(self.chemin), ([p], None))

    def test_dossier_du_profil_introuvable(self):
        p = profil_essai()
        p.dossier_sortie = os.path.join(self.dossier.name, "absent")
        ecrire_profils(self.chemin, [p], p.nom)
        f = self.fenetre(self.chemin)
        self.assertIsNone(f.dossier_sortie)
        self.assertIn("introuvable", f.info_sortie.text())

    def test_fichier_abime_jamais_ecrase(self):
        os.makedirs(os.path.dirname(self.chemin))
        with open(self.chemin, "w", encoding="utf-8") as f:
            f.write("{abîmé")
        fen = self.fenetre(self.chemin)
        self.assertIsNotNone(fen.erreur_profils)
        self.assertEqual(fen.profils, [])
        with mock.patch.object(QMessageBox, "critical") as critique:
            self.assertFalse(fen.garder_profils([Profil(nom="Nouveau")], "Nouveau"))
        critique.assert_called_once()
        with open(self.chemin, encoding="utf-8") as f:
            self.assertEqual(f.read(), "{abîmé")

    def test_menu_profil_actif(self):
        f = self.fenetre(self.chemin)
        f.garder_profils([profil_essai(), Profil(nom="Lettres")], None)
        noms = [a.text() for a in f.menu_profil_actif.actions()]
        self.assertEqual(noms, ["Aucun", "Mon roman", "Lettres"])
        f.menu_profil_actif.actions()[2].trigger()
        self.assertEqual(f.nom_profil_actif, "Lettres")
        self.assertEqual(lire_profils(self.chemin)[1], "Lettres")
        self.assertEqual(f.info_profil.text(), "Profil : Lettres.")


class TestDialogues(Base):
    def test_modifier_un_profil(self):
        d = DialogueProfil(None, Profil(nom="P"), [Profil(nom="Autre")], "Police App")
        d.choix_role.setCurrentIndex(d.choix_role.findData("titre"))
        d.choix_taille.setValue(30)
        d.cases["italique"].setChecked(True)
        d.choix_role.setCurrentIndex(d.choix_role.findData("paragraphe"))
        d.choix_interligne.setValue(1.5)
        d.choisir_modele("journal")
        d.cadre_cascade.setChecked(True)
        d.cascade_taille.setValue(16)
        d.case_css.setChecked(True)
        d.choix_sortie.setCurrentIndex(d.choix_sortie.findData("odt"))
        d.champ_nom.setText("  Journal  ")
        p = d.valeur()
        self.assertEqual(p.nom, "Journal")
        self.assertEqual(p.roles["titre"]["police"]["taille"], 30)
        self.assertTrue(p.roles["titre"]["police"]["italique"])
        self.assertEqual(p.roles["paragraphe"]["paragraphe"]["interligne"], MODELES["journal"][2]["interligne"])
        self.assertEqual(p.modele, "journal")
        self.assertEqual(p.page.format, "A5")
        self.assertEqual(p.cascade[1], 16)
        self.assertTrue(p.mode_css)
        self.assertEqual(p.sortie, "odt")
        d.champ_nom.setText("autre")
        with self.assertRaises(ErreurProfil):
            d.valeur()

    def test_liste_des_profils(self):
        d = DialogueProfils(None, [Profil(nom="A"), Profil(nom="B")], "A", "Police App")
        self.assertFalse(d.boutons["travail"].isEnabled())  # aucun texte
        d.liste.setCurrentRow(1)
        d.rendre_actif()
        self.assertEqual(d.actif, "B")
        with mock.patch("app.profils.QInputDialog.getText", return_value=("C", True)):
            d.copier()
        self.assertEqual([p.nom for p in d.profils], ["A", "B", "C"])
        d.liste.setCurrentRow(1)
        with mock.patch("app.profils.QInputDialog.getText", return_value=("B2", True)):
            d.renommer()
        self.assertEqual(d.actif, "B2")  # le profil actif suit son nouveau nom
        d.liste.setCurrentRow(1)
        with mock.patch("app.profils.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
            d.supprimer()
        self.assertEqual([p.nom for p in d.profils], ["A", "C"])
        self.assertIsNone(d.actif)
        with mock.patch("app.profils.QInputDialog.getText", return_value=("a", True)), \
                mock.patch("app.profils.QMessageBox.warning") as avert:
            d.copier()  # nom déjà pris
        avert.assert_called_once()
        self.assertEqual(len(d.profils), 2)


if __name__ == "__main__":
    unittest.main()

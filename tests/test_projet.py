"""Tests du fichier de projet .msb, avec un exemple inventé (sans écran)."""

import json
import os
import sys
import tempfile
import unittest
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor, QTextFormat
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.forme import style_liste
from app.page import MiseEnPage
from app.projet import AJOUTS_ODT, dict_en_page, page_en_dict
from app.projet import NOM_ORDRE, NOM_REGLAGES, NOM_TEXTE, ErreurProjet, enregistrer, ouvrir

TEXTE = (
    "contenue\n[S0001]\nChapitre un\n\n[S0002]\nIl pleuvait\ndepuis l'aube.\n\n"
    "[S0003]\nPremier point\n\n[S0004]\nSecond point\n\n[S0005]\nFin.\n"
)
ORDRE = (
    'order\n{"next_sn": "S0006", "blocks": ['
    '{"id": "S0001", "position": 1, "status": "active"},'
    '{"id": "S0002", "position": 2, "status": "active"},'
    '{"id": "S0003", "position": 3, "status": "active"},'
    '{"id": "S0004", "position": 4, "status": "active"},'
    '{"id": "S0005", "position": 5, "status": "active"}]}\n'
)

appli = QApplication.instance() or QApplication(sys.argv)


def morceaux(doc):
    """Texte + mise en forme complète, morceau par morceau (sans le numéro interne des listes)."""
    resultat = []
    bloc = doc.begin()
    while bloc.isValid():
        fb = bloc.blockFormat()
        fb.clearProperty(QTextFormat.Property.ObjectIndex)
        parts = []
        it = bloc.begin()
        while not it.atEnd():
            m = it.fragment()
            parts.append((m.text(), m.charFormat().properties()))
            it += 1
        liste = bloc.textList()
        resultat.append((fb.properties(), parts, style_liste(bloc), liste.format().style() if liste else None))
        bloc = bloc.next()
    return resultat


class TestProjet(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        self.t = os.path.join(self.dossier.name, "t.txt")
        self.o = os.path.join(self.dossier.name, "o.json")
        for chemin, contenu in ((self.t, TEXTE), (self.o, ORDRE)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.msb = os.path.join(self.dossier.name, "travail.msb")
        self.f = Fenetre()
        self.f.afficher(self.t, self.o)
        self.doc = self.f.zone.document()

    def tearDown(self):
        self.f.close()
        self.dossier.cleanup()

    def aller(self, n):
        self.f.zone.setTextCursor(QTextCursor(self.doc.findBlockByNumber(n)))

    def travailler(self):
        """Quelques réglages variés : rôle, sélection partielle, paragraphe, liste, page."""
        self.aller(0)
        self.f.appliquer_role("titre")
        c = QTextCursor(self.doc.findBlockByNumber(1))
        c.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, 2)
        self.f.zone.setTextCursor(c)  # « Il » seulement
        self.f.changer("gras", True)
        self.f.changer("taille", 20)
        self.aller(1)
        self.f.changer_paragraphe("alignement", "justifie")
        c = QTextCursor(self.doc.findBlockByNumber(2))
        c.setPosition(self.doc.findBlockByNumber(3).position() + 1, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(c)
        self.f.changer_liste("numeros", True)
        self.aller(4)
        self.f.changer_paragraphe("nouvelle_page", True)
        self.f.mise_en_page = MiseEnPage(format="A5", miroir=True, entete="Mon en-tête",
                                         numero="bas_centre", sommaire="debut")

    def enregistrer(self):
        enregistrer(self.msb, self.f.octets_texte, self.f.octets_ordre, self.doc, self.f.mise_en_page)

    def test_aller_retour_identique(self):
        self.travailler()
        avant = morceaux(self.doc)
        self.enregistrer()
        g = Fenetre()
        try:
            g.charger_projet(self.msb)
            self.assertEqual(g.zone.document().toPlainText(), self.doc.toPlainText())
            self.assertEqual(morceaux(g.zone.document()), avant)
            self.assertEqual(g.mise_en_page, self.f.mise_en_page)
            self.assertTrue(g.texte_charge)
            self.assertTrue(g.bouton_enregistrer.isEnabled())
            # Les deux numéros de la liste suivent toujours (même liste)
            d = g.zone.document()
            self.assertEqual(d.findBlockByNumber(2).textList().objectIndex(),
                          d.findBlockByNumber(3).textList().objectIndex())
        finally:
            g.close()

    def test_fichiers_de_marie_intacts(self):
        self.enregistrer()
        with zipfile.ZipFile(self.msb) as a:
            self.assertEqual(a.read(NOM_TEXTE), TEXTE.encode("utf-8"))
            self.assertEqual(a.read(NOM_ORDRE), ORDRE.encode("utf-8"))

    def test_reenregistrer_apres_ouverture(self):
        self.travailler()
        self.enregistrer()
        g = Fenetre()
        try:
            g.charger_projet(self.msb)
            second = os.path.join(self.dossier.name, "second.msb")
            enregistrer(second, g.octets_texte, g.octets_ordre, g.zone.document(), g.mise_en_page)
            self.assertEqual(ouvrir(second)[:3], ouvrir(self.msb)[:3])
        finally:
            g.close()

    def test_nom_propose(self):
        self.assertEqual(self.f.chemin_projet, os.path.join(self.dossier.name, "t.msb"))
        self.enregistrer()
        g = Fenetre()
        try:
            g.charger_projet(self.msb)
            self.assertEqual(g.chemin_projet, self.msb)  # garde le nom du fichier ouvert
        finally:
            g.close()
        self.f.annuler_travail()
        self.assertEqual(self.f.chemin_projet, "")

    def test_enregistrer_desactive_sans_texte(self):
        self.assertTrue(self.f.bouton_enregistrer.isEnabled())
        self.f.annuler_travail()
        self.assertFalse(self.f.bouton_enregistrer.isEnabled())
        self.assertIsNone(self.f.octets_texte)

    # ---------- Fichiers abîmés : erreur claire, rien ne change ----------

    def refaire(self, remplacer):
        """Réécrit le .msb avec des membres modifiés."""
        with zipfile.ZipFile(self.msb) as a:
            contenu = {n: a.read(n) for n in a.namelist()}
        remplacer(contenu)
        with zipfile.ZipFile(self.msb, "w") as a:
            for n, octets in contenu.items():
                a.writestr(n, octets)

    def reglages(self, changer):
        def faire(contenu):
            r = json.loads(contenu[NOM_REGLAGES])
            changer(r)
            contenu[NOM_REGLAGES] = json.dumps(r).encode("utf-8")
        self.refaire(faire)

    def echec(self, morceau_du_message):
        avant = morceaux(self.doc)
        page = self.f.mise_en_page
        with self.assertRaises(ErreurProjet) as e:
            self.f.charger_projet(self.msb)
        self.assertIn(morceau_du_message, str(e.exception))
        self.assertEqual(morceaux(self.doc), avant)  # travail affiché inchangé
        self.assertEqual(self.f.mise_en_page, page)

    def test_pas_une_archive(self):
        with open(self.msb, "wb") as f:
            f.write(b"bonjour")
        self.echec("pas un projet")

    def test_membre_manquant(self):
        self.enregistrer()
        self.refaire(lambda c: c.pop(NOM_ORDRE))
        self.echec("manque")

    def test_reglages_illisibles(self):
        self.enregistrer()
        self.refaire(lambda c: c.__setitem__(NOM_REGLAGES, b"{pas du json"))
        self.echec("illisibles")

    def test_version_inconnue(self):
        self.enregistrer()
        self.reglages(lambda r: r.__setitem__("format_msb", 99))
        self.echec("Version")

    def test_page_abimee(self):
        self.enregistrer()
        self.reglages(lambda r: r["page"].pop("marge_inconnue", None) or r["page"].pop("haut"))
        self.echec("manque")

    def test_ancien_msb_sans_reglages_odt(self):
        # Un .msb écrit avant la sortie ODT : colonnes, césure, lignes seules prennent leur valeur de départ.
        ancien = page_en_dict(MiseEnPage(format="A5"))
        for cle in AJOUTS_ODT:
            del ancien[cle]
        self.assertEqual(dict_en_page(ancien), MiseEnPage(format="A5"))

    def test_reglages_odt_gardes(self):
        mp = MiseEnPage(colonnes=2, cesure=True, eviter_lignes_seules=False)
        self.assertEqual(dict_en_page(page_en_dict(mp)), mp)

    def test_colonnes_invalides(self):
        with self.assertRaises(ErreurProjet):
            dict_en_page(page_en_dict(MiseEnPage(colonnes=9)))

    def test_texte_change(self):
        self.travailler()
        self.enregistrer()
        self.refaire(lambda c: c.__setitem__(NOM_TEXTE, TEXTE.replace("Fin.", "Fin !").encode("utf-8")))
        self.echec("ne correspond pas")

    def test_texte_de_marie_invalide(self):
        self.enregistrer()
        self.refaire(lambda c: c.__setitem__(NOM_TEXTE, TEXTE.replace("contenue", "autre").encode("utf-8")))
        self.echec("Texte de Marie invalide")

    def test_format_abime(self):
        self.enregistrer()
        self.reglages(lambda r: r["document"]["formats"].__setitem__(0, "!!!"))
        self.echec("illisible")

    def test_morceaux_incomplets(self):
        self.enregistrer()
        self.reglages(lambda r: r["document"]["blocs"][1]["morceaux"].pop())
        self.echec("ne couvrent pas")


if __name__ == "__main__":
    unittest.main()

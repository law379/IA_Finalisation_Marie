"""Tests de la sortie ODT avec un exemple inventé (sans écran)."""

import json
import os
import sys
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QApplication

from app.fenetre import Fenetre
from app.forme import mettre_blocs_en_liste
from app.odt import MIME_ODT, ErreurOdt, exporter_odt, nom_odt, texte_odf
from app.page import MiseEnPage

# Espaces doubles, espace en tête, tabulation, retour à la ligne interne (poème), caractères spéciaux.
PARAGRAPHES = [
    "Chapitre un",
    "Il  pleuvait depuis l'aube. ",
    "  Vers un\n    vers deux\tfin",
    "Premier point",
    "Second point",
    "Une partie",
    "Chapitre deux",
    "Texte <&> \"x\" — fin.",
]

T = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
S = "{urn:oasis:names:tc:opendocument:xmlns:style:1.0}"
FO = "{urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0}"

appli = QApplication.instance() or QApplication(sys.argv)


def _texte(element):
    """Texte d'un paragraphe ODF, comme LibreOffice le lit (espaces ODF repliés, <text:s/> compris)."""
    morceaux = []

    def ajouter(t):
        if t:
            morceaux.append(("brut", t))

    def parcourir(e):
        ajouter(e.text)
        for enfant in e:
            if enfant.tag == T + "s":
                morceaux.append(("dur", " " * int(enfant.get(T + "c", "1"))))
            elif enfant.tag == T + "tab":
                morceaux.append(("dur", "\t"))
            elif enfant.tag == T + "line-break":
                morceaux.append(("dur", "\n"))
            elif enfant.tag in (T + "bookmark",):
                pass
            else:
                parcourir(enfant)
            ajouter(enfant.tail)

    parcourir(element)
    # Règle ODF : les espaces bruts répétés comptent pour un seul, ceux en tête de paragraphe pour rien.
    resultat = ""
    for genre, t in morceaux:
        if genre == "dur":
            resultat += t
            continue
        for c in t:
            if c in " \t\n\r":
                if resultat and resultat[-1] != " ":
                    resultat += " "
            else:
                resultat += c
    return resultat


def lire(chemin, nom="content.xml"):
    with zipfile.ZipFile(chemin) as z:
        return ET.fromstring(z.read(nom))


def paragraphes(chemin):
    corps = lire(chemin).find("{urn:oasis:names:tc:opendocument:xmlns:office:1.0}body")
    return [e for e in corps.iter() if e.tag in (T + "p", T + "h")]


def styles_auto(chemin):
    """{nom du style: élément} des styles automatiques de content.xml."""
    racine = lire(chemin)
    return {e.get(S + "name"): e for e in racine.iter(S + "style")}


class TestTexteOdf(unittest.TestCase):
    def test_espaces_gardes(self):
        self.assertEqual(texte_odf("a b"), "a b")
        self.assertEqual(texte_odf("a  b"), 'a<text:s text:c="2"/>b')
        self.assertEqual(texte_odf(" a "), '<text:s text:c="1"/>a<text:s text:c="1"/>')
        self.assertEqual(texte_odf("a b\tc"), "a<text:line-break/>b<text:tab/>c")
        self.assertEqual(texte_odf("<&>"), "&lt;&amp;&gt;")


class TestOdt(unittest.TestCase):
    def setUp(self):
        self.dossier = tempfile.TemporaryDirectory()
        t = os.path.join(self.dossier.name, "t.txt")
        o = os.path.join(self.dossier.name, "o.json")
        # Ordre du fichier différent de l'ordre de lecture : le 1er bloc du fichier est le dernier lu.
        ids = [f"S{i + 1:04d}" for i in range(len(PARAGRAPHES))]
        dans_le_fichier = [len(PARAGRAPHES) - 1] + list(range(len(PARAGRAPHES) - 1))
        texte = "contenue\n" + "\n\n".join(f"[{ids[i]}]\n{PARAGRAPHES[i]}" for i in dans_le_fichier) + "\n"
        blocs = [{"id": ids[i], "position": i + 1, "status": "active"} for i in range(len(PARAGRAPHES))]
        ordre = "order\n" + json.dumps({"next_sn": f"S{len(PARAGRAPHES) + 1:04d}", "blocks": blocs}) + "\n"
        for chemin, contenu in ((t, texte), (o, ordre)):
            with open(chemin, "w", encoding="utf-8", newline="") as f:
                f.write(contenu)
        self.f = Fenetre()
        self.f.afficher(t, o)
        self.doc = self.f.zone.document()
        self.sortie = os.path.join(self.dossier.name, "sortie.odt")

    def tearDown(self):
        self.dossier.cleanup()

    def exporter(self, **reglages):
        return exporter_odt(self.doc, MiseEnPage(**reglages), self.sortie)

    def role(self, numero, cle):
        self.f.zone.setTextCursor(QTextCursor(self.doc.findBlockByNumber(numero)))
        self.f.appliquer_role(cle)

    def test_nom_propose(self):
        self.assertEqual(nom_odt(os.path.join("d", "roman.msb")), os.path.join("d", "roman.odt"))
        self.assertEqual(nom_odt(os.path.join("d", "roman.msb"), "s"), os.path.join("s", "roman.odt"))
        self.assertEqual(nom_odt(""), "document.odt")

    def test_fichier_odt_valide(self):
        chemin = self.exporter()
        self.assertEqual(chemin, self.sortie)
        self.assertFalse(os.path.exists(chemin + ".tmp"))
        with zipfile.ZipFile(chemin) as z:
            premier = z.infolist()[0]
            self.assertEqual(premier.filename, "mimetype")
            self.assertEqual(premier.compress_type, zipfile.ZIP_STORED)
            self.assertEqual(z.read("mimetype").decode(), MIME_ODT)
            for nom in ("content.xml", "styles.xml", "meta.xml", "settings.xml", "META-INF/manifest.xml"):
                ET.fromstring(z.read(nom))  # XML bien formé

    def test_reglages_libreoffice(self):
        # Poème dans un paragraphe justifié : la ligne finie par un retour interne n'est pas étirée.
        self.exporter()
        reglages = {
            e.get("{urn:oasis:names:tc:opendocument:xmlns:config:1.0}name"): e.text
            for e in lire(self.sortie, "settings.xml").iter("{urn:oasis:names:tc:opendocument:xmlns:config:1.0}config-item")
        }
        self.assertEqual(reglages["DoNotJustifyLinesWithManualBreak"], "true")
        self.assertEqual(reglages["TabsRelativeToIndent"], "false")
        with zipfile.ZipFile(self.sortie) as z:
            self.assertIn('xmlns:ooo="http://openoffice.org/2004/office"', z.read("settings.xml").decode())

    def test_extension_ajoutee(self):
        chemin = exporter_odt(self.doc, MiseEnPage(), self.sortie[:-4])
        self.assertTrue(chemin.endswith(".odt"))
        self.assertTrue(os.path.exists(chemin))

    def test_texte_dans_l_ordre_et_intact(self):
        self.exporter()
        self.assertEqual([_texte(p) for p in paragraphes(self.sortie)], PARAGRAPHES)

    def test_titres_et_sous_titres(self):
        self.role(0, "titre")
        self.role(5, "sous_titre")
        self.exporter()
        niveaux = [(p.tag == T + "h", p.get(T + "outline-level")) for p in paragraphes(self.sortie)]
        self.assertEqual(niveaux[0], (True, "1"))
        self.assertEqual(niveaux[5], (True, "2"))
        self.assertEqual(niveaux[1], (False, None))
        self.assertEqual([_texte(p) for p in paragraphes(self.sortie)], PARAGRAPHES)

    def test_police(self):
        curseur = QTextCursor(self.doc.findBlockByNumber(1))
        curseur.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
        self.f.zone.setTextCursor(curseur)
        self.f.changer("gras", True)
        self.f.changer("taille", 18)
        self.exporter()
        styles = styles_auto(self.sortie)
        span = paragraphes(self.sortie)[1].find(T + "span")
        proprietes = styles[span.get(T + "style-name")].find(S + "text-properties")
        self.assertEqual(proprietes.get(FO + "font-weight"), "bold")
        self.assertEqual(proprietes.get(FO + "font-size"), "18.00pt")

    def test_saut_de_page(self):
        self.f.zone.setTextCursor(QTextCursor(self.doc.findBlockByNumber(6)))
        self.f.action_nouvelle_page.trigger()
        self.exporter()
        styles = styles_auto(self.sortie)
        sauts = [
            styles[p.get(T + "style-name")].find(S + "paragraph-properties").get(FO + "break-before")
            for p in paragraphes(self.sortie)
        ]
        self.assertEqual(sauts[6], "page")
        self.assertEqual(sauts.count("page"), 1)

    def test_page_1_vide_si_saut_sur_le_premier(self):
        self.f.zone.setTextCursor(QTextCursor(self.doc.findBlockByNumber(0)))
        self.f.action_nouvelle_page.trigger()
        self.exporter()
        textes = [_texte(p) for p in paragraphes(self.sortie)]
        self.assertEqual(textes, [""] + PARAGRAPHES)

    def test_liste(self):
        mettre_blocs_en_liste([self.doc.findBlockByNumber(3), self.doc.findBlockByNumber(4)], "numeros")
        self.exporter()
        listes = list(lire(self.sortie).iter(T + "list"))
        self.assertEqual(len(listes), 1)
        self.assertEqual([_texte(p) for p in listes[0].iter(T + "p")], PARAGRAPHES[3:5])
        self.assertEqual([_texte(p) for p in paragraphes(self.sortie)], PARAGRAPHES)

    def test_page_entete_et_numeros(self):
        self.exporter(format="A5", paysage=True, haut=3, entete="Mon livre", numero="bas_droite", style_numero="total")
        styles = lire(self.sortie, "styles.xml")
        page = next(styles.iter(S + "page-layout-properties"))
        self.assertEqual(page.get(FO + "page-width"), "21.000cm")
        self.assertEqual(page.get(FO + "page-height"), "14.800cm")
        maitre = next(e for e in styles.iter(S + "master-page") if e.get(S + "name") == "Standard")
        self.assertIn("Mon livre", "".join(maitre.find(S + "header").itertext()))
        self.assertIsNotNone(maitre.find(S + "footer").find(f".//{T}page-number"))
        self.assertIsNotNone(maitre.find(S + "footer").find(f".//{T}page-count"))

    def test_rien_sur_la_premiere_page(self):
        self.exporter(entete="Mon livre", rien_premiere_page=True)
        premier = paragraphes(self.sortie)[0]
        style = styles_auto(self.sortie)[premier.get(T + "style-name")]
        self.assertEqual(style.get(S + "master-page-name"), "Premiere")

    def test_miroir(self):
        self.exporter(miroir=True, gauche=3, droite=2)
        disposition = next(lire(self.sortie, "styles.xml").iter(S + "page-layout"))
        self.assertEqual(disposition.get(S + "page-usage"), "mirrored")

    def test_colonnes_cesure_lignes_seules(self):
        self.exporter(colonnes=2, cesure=True, eviter_lignes_seules=True)
        styles = lire(self.sortie, "styles.xml")
        self.assertEqual(next(styles.iter(S + "columns")).get(FO + "column-count"), "2")
        defaut = next(styles.iter(S + "default-style"))
        self.assertEqual(defaut.find(S + "text-properties").get(FO + "hyphenate"), "true")
        self.assertEqual(defaut.find(S + "paragraph-properties").get(FO + "widows"), "2")
        self.assertEqual(defaut.find(S + "paragraph-properties").get(FO + "orphans"), "2")

    def test_reglages_de_depart(self):
        self.exporter()
        styles = lire(self.sortie, "styles.xml")
        self.assertIsNone(next(styles.iter(S + "columns"), None))
        defaut = next(styles.iter(S + "default-style"))
        self.assertEqual(defaut.find(S + "text-properties").get(FO + "hyphenate"), "false")
        self.assertEqual(defaut.find(S + "paragraph-properties").get(FO + "widows"), "2")

    def test_lignes_seules_permises(self):
        self.exporter(eviter_lignes_seules=False)
        defaut = next(lire(self.sortie, "styles.xml").iter(S + "default-style"))
        self.assertEqual(defaut.find(S + "paragraph-properties").get(FO + "widows"), "0")

    def test_table_des_matieres(self):
        self.role(0, "titre")
        self.role(5, "sous_titre")
        self.role(6, "titre")
        self.exporter(sommaire="debut")
        textes = [_texte(p) for p in paragraphes(self.sortie)]
        self.assertEqual(textes[0], "Table des matières")
        self.assertEqual(textes[4:], PARAGRAPHES)
        renvois = [e.get(T + "ref-name") for e in lire(self.sortie).iter(T + "bookmark-ref")]
        signets = [e.get(T + "name") for e in lire(self.sortie).iter(T + "bookmark")]
        self.assertEqual(len(renvois), 3)
        self.assertEqual(renvois, signets)

    def test_titres_seuls_dans_la_table(self):
        self.role(0, "titre")
        self.role(5, "sous_titre")
        self.exporter(sommaire="debut", sommaire_titres_seuls=True)
        self.assertEqual(len(list(lire(self.sortie).iter(T + "bookmark-ref"))), 1)

    def test_document_non_modifie(self):
        self.role(0, "titre")
        avant = self.doc.toHtml()
        self.exporter(sommaire="debut", entete="x")
        self.assertEqual(self.doc.toHtml(), avant)

    def test_dossier_introuvable(self):
        with self.assertRaises(ErreurOdt):
            exporter_odt(self.doc, MiseEnPage(), os.path.join(self.dossier.name, "non", "x.odt"))

    def test_marges_trop_grandes(self):
        with self.assertRaises(ErreurOdt):
            self.exporter(gauche=15, droite=15)
        self.assertFalse(os.path.exists(self.sortie))

    def test_colonnes_impossibles(self):
        with self.assertRaises(ErreurOdt):
            self.exporter(colonnes=4)
        self.assertFalse(os.path.exists(self.sortie))

    def test_bouton_actif_seulement_avec_texte(self):
        self.assertTrue(self.f.bouton_odt.isEnabled())
        self.f.annuler_travail()
        self.assertFalse(self.f.bouton_odt.isEnabled())


if __name__ == "__main__":
    unittest.main()

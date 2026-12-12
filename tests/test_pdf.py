"""Tests de la sortie PDF avec un exemple inventé (sans écran)."""

import os
import re
import sys
import tempfile
import unittest
import zlib

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtGui import QFont, QFontDatabase, QTextCursor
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


def charger_une_police(windows=sys.platform == "win32"):
    """Sous Windows en mode sans écran (offscreen), Qt ne trouve aucune police :
    le PDF des tests n'aurait alors aucun texte. On charge une police de Windows pour les tests.
    L'application réelle n'est pas concernée (elle voit les polices du système)."""
    if not windows:
        return  # Linux, macOS : les polices du système sont vues
    dossier = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    for nom in ("arial.ttf", "segoeui.ttf", "calibri.ttf", "times.ttf"):
        numero = QFontDatabase.addApplicationFont(os.path.join(dossier, nom))
        if numero != -1:
            QApplication.setFont(QFont(QFontDatabase.applicationFontFamilies(numero)[0]))
            return
    raise RuntimeError(f"Aucune police trouvée pour les tests PDF (dossier cherché : {dossier}).")


charger_une_police()


def pages_du_pdf(chemin):
    with open(chemin, "rb") as f:
        return len(re.findall(rb"/Type\s*/Page[^s]", f.read()))


def _cmap(texte):
    """Table glyphe -> caractères d'une CMap ToUnicode (bfchar et bfrange)."""
    table = {}
    for bloc in re.findall(rb"beginbfchar(.*?)endbfchar", texte, re.S):
        for code, uni in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", bloc):
            table[int(code, 16)] = bytes.fromhex(uni.decode()).decode("utf-16-be")
    for bloc in re.findall(rb"beginbfrange(.*?)endbfrange", texte, re.S):
        for debut, fin, reste in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(\[[^\]]*\]|<[0-9A-Fa-f]+>)", bloc):
            debut, fin = int(debut, 16), int(fin, 16)
            if reste.startswith(b"["):
                valeurs = re.findall(rb"<([0-9A-Fa-f]+)>", reste)
                for i, uni in enumerate(valeurs):
                    table[debut + i] = bytes.fromhex(uni.decode()).decode("utf-16-be")
            else:
                base = int(reste[1:-1], 16)
                for i in range(fin - debut + 1):
                    table[debut + i] = chr(base + i)
    return table


def texte_du_pdf(chemin):
    """Texte lu dans le PDF, page par page, sans outil extérieur (même résultat sous Windows et Linux).

    Le PDF de Qt écrit chaque glyphe avec « /Fnn taille Tf » et « <code> Tj » ; la police /Fnn
    (objet nn) donne sa table ToUnicode. Les espaces ne sont pas toujours écrits : comparer sans espaces.
    """
    with open(chemin, "rb") as f:
        brut = f.read()
    objets = {int(n): corps for n, corps in re.findall(rb"(?m)^(\d+) 0 obj(.*?)endobj", brut, re.S)}

    def flux(corps):
        # Fin de ligne avant « endstream » gardée : des données compressées peuvent finir par \r ou \n.
        m = re.search(rb"stream\r?\n(.*?)endstream", corps, re.S)
        if not m:
            return b""
        donnees = m.group(1)
        if b"/FlateDecode" in corps.split(b"stream")[0]:
            return zlib.decompressobj().decompress(donnees)  # ignore la fin de ligne en trop
        return donnees.rstrip(b"\r\n")

    tables = {}
    for n, corps in objets.items():
        m = re.search(rb"/ToUnicode (\d+) 0 R", corps)
        if m:
            tables[n] = _cmap(flux(objets[int(m.group(1))]))
    pages = []
    for n, corps in sorted(objets.items()):
        if not re.search(rb"/Type\s*/Page[^s]", corps):
            continue
        texte = []
        for ref in re.findall(rb"/Contents (\d+) 0 R", corps):
            table = {}
            for police, code in re.findall(rb"/F(\d+) [0-9.]+ Tf|<([0-9A-Fa-f]+)> Tj", flux(objets[int(ref)])):
                if police:
                    table = tables.get(int(police), {})
                else:
                    for i in range(0, len(code), 4):
                        texte.append(table.get(int(code[i : i + 4], 16), "?"))
        pages.append("".join(texte))
    return pages


def sans_espaces(texte):
    return re.sub(r"\s+", "", texte)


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
        texte = sans_espaces("".join(texte_du_pdf(chemin)))
        self.assertEqual(texte, sans_espaces("Chapitre un Il pleuvait. Chapitre deux"))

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
        texte = sans_espaces(texte_du_pdf(self.sortie)[0])
        self.assertIn("Monlivre", texte)
        self.assertIn("Page1", texte)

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
        self.assertTrue(self.f.action_pdf.isEnabled())
        self.f.annuler_travail()
        self.assertFalse(self.f.action_pdf.isEnabled())


if __name__ == "__main__":
    unittest.main()

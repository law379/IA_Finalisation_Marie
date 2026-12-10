"""Tests de lecture.py avec des exemples inventés."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.lecture import charger

TEXTE = (
    "contenue\n[S0001]\nChapitre un\n\n[S0002]\ndeleted\n\n"
    "[S0003]\nFin.\n\n[S0004]\nIl pleuvait\ndepuis l'aube.\n"
)
ORDRE = (
    'order\n{"next_sn": "S0005", "blocks": [\n'
    ' {"id": "S0001", "position": 1, "status": "active"},\n'
    ' {"id": "S0004", "position": 2, "status": "active"},\n'
    ' {"id": "S0003", "position": 3, "status": "active"},\n'
    ' {"id": "S0002", "position": 4, "status": "deleted"}]}\n'
)


class TestLecture(unittest.TestCase):
    def lancer(self, texte, ordre):
        with tempfile.TemporaryDirectory() as d:
            t, o = os.path.join(d, "t.txt"), os.path.join(d, "o.json")
            with open(t, "w", encoding="utf-8", newline="") as f:
                f.write(texte)
            with open(o, "w", encoding="utf-8", newline="") as f:
                f.write(ordre)
            return charger(t, o)

    def test_ordre_de_lecture(self):
        p, e = self.lancer(TEXTE, ORDRE)
        self.assertEqual(e, [])
        self.assertEqual(p, ["Chapitre un", "Il pleuvait\ndepuis l'aube.", "Fin."])

    def test_vrai_paragraphe_deleted(self):
        texte = TEXTE.replace("Fin.", "deleted")
        p, e = self.lancer(texte, ORDRE)
        self.assertEqual(e, [])
        self.assertEqual(p[2], "deleted")

    def test_ligne_contenue_absente(self):
        _, e = self.lancer(TEXTE.replace("contenue\n", "", 1), ORDRE)
        self.assertIn("contenue", e[0])

    def test_ligne_order_absente(self):
        _, e = self.lancer(TEXTE, ORDRE.replace("order\n", "", 1))
        self.assertIn("order", e[0])

    def test_json_invalide(self):
        _, e = self.lancer(TEXTE, ORDRE.replace("]}", "]"))
        self.assertIn("JSON invalide", e[0])

    def test_bloc_manquant(self):
        _, e = self.lancer(TEXTE.replace("[S0003]\nFin.\n\n", ""), ORDRE)
        self.assertTrue(any("S0003" in x and "manque" in x for x in e))

    def test_bloc_en_trop(self):
        _, e = self.lancer(TEXTE + "\n[S0005]\nEn plus.\n", ORDRE)
        self.assertTrue(any("S0005" in x and "absent" in x for x in e))

    def test_doublon(self):
        _, e = self.lancer(TEXTE + "\n[S0001]\nEncore.\n", ORDRE)
        self.assertTrue(any("plusieurs fois" in x for x in e))

    def test_positions_avec_trou(self):
        _, e = self.lancer(TEXTE, ORDRE.replace('"position": 3', '"position": 5'))
        self.assertTrue(any("sans trou" in x for x in e))

    def test_fins_de_ligne_windows(self):
        _, e = self.lancer(TEXTE.replace("\n", "\r\n"), ORDRE)
        self.assertTrue(any("Windows" in x for x in e))


if __name__ == "__main__":
    unittest.main()

"""Point de départ de l'exécutable : lancer.py ouvre bien la fenêtre de l'app."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import lancer
from app import fenetre


class TestLancer(unittest.TestCase):
    def test_appelle_la_fenetre(self):
        self.assertIs(lancer.main, fenetre.main)


if __name__ == "__main__":
    unittest.main()

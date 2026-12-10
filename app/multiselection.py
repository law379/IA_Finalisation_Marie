"""FORME : multisélection avec Ctrl.

Ctrl + glisser la souris : ajoute un morceau (mot, phrase, bloc).
Ctrl + clic sur un morceau déjà choisi : l'enlève.
Clic simple ou Échap : tout désélectionner.

Un morceau = (début, fin) en positions dans le document.
Le texte de Marie ne change jamais : les positions restent donc valables
après chaque réglage de mise en forme.
"""

from PySide6.QtGui import QColor, QTextCursor
from PySide6.QtWidgets import QTextEdit

COULEUR = QColor(255, 220, 120)  # surlignage des morceaux choisis (affichage seulement)


class Morceaux:
    """Liste des morceaux choisis, triés, sans chevauchement."""

    def __init__(self):
        self.liste = []

    def __bool__(self):
        return bool(self.liste)

    def __len__(self):
        return len(self.liste)

    def vider(self):
        self.liste.clear()

    def ajouter(self, debut, fin):
        """Ajoute un morceau. Un morceau qui en touche d'autres les réunit."""
        if debut > fin:
            debut, fin = fin, debut
        if debut == fin:
            raise ValueError("Un morceau vide ne peut pas être choisi.")
        garde = []
        for d, f in self.liste:
            if f < debut or d > fin:
                garde.append((d, f))
            else:
                debut, fin = min(debut, d), max(fin, f)
        garde.append((debut, fin))
        garde.sort()
        self.liste = garde

    def retirer_a(self, position):
        """Enlève le morceau qui contient la position. Renvoie True si un morceau est enlevé."""
        for i, (d, f) in enumerate(self.liste):
            if d <= position < f:
                del self.liste[i]
                return True
        return False

    def curseurs(self, document):
        """Un curseur (avec sa sélection) par morceau."""
        resultat = []
        for d, f in self.liste:
            c = QTextCursor(document)
            c.setPosition(d)
            c.setPosition(f, QTextCursor.MoveMode.KeepAnchor)
            resultat.append(c)
        return resultat


def blocs_des_curseurs(curseurs):
    """Paragraphes entiers touchés par les curseurs, sans doublon, dans l'ordre du texte."""
    vus = {}
    for curseur in curseurs:
        doc = curseur.document()
        bloc = doc.findBlock(curseur.selectionStart())
        dernier = doc.findBlock(curseur.selectionEnd())
        while bloc.isValid():
            vus.setdefault(bloc.blockNumber(), bloc)
            if bloc == dernier:
                break
            bloc = bloc.next()
    return [vus[n] for n in sorted(vus)]


def surlignages(morceaux, document):
    """Surlignage des morceaux (affichage seulement, rien n'est écrit dans le document)."""
    resultat = []
    for c in morceaux.curseurs(document):
        s = QTextEdit.ExtraSelection()
        s.cursor = c
        s.format.setBackground(COULEUR)
        resultat.append(s)
    return resultat

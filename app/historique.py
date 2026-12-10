"""FORME : Annuler / Rétablir les choix de mise en forme.

Un « état » = la mise en forme de tout le document + la mise en page.
Le texte de Marie n'est jamais dans l'historique et n'est jamais modifié :
remettre un état ne change que les formats (contrôle par empreinte du texte).
"""

from app.projet import decrire_document, dict_en_page, page_en_dict, restaurer_document

LIMITE = 100  # nombre de pas gardés


def etat(document, mise_en_page):
    """Photo de la mise en forme actuelle (sans copie du texte)."""
    return {"document": decrire_document(document), "page": page_en_dict(mise_en_page)}


def remettre(document, etat_):
    """Remet un état sur le document. Renvoie la MiseEnPage de cet état."""
    restaurer_document(document, etat_["document"])
    return dict_en_page(etat_["page"])


class Historique:
    """Deux piles : ce qu'on peut annuler, ce qu'on peut rétablir."""

    def __init__(self, limite=LIMITE):
        if limite < 1:
            raise ValueError("La limite de l'historique doit être au moins 1.")
        self.limite = limite
        self.passe = []
        self.futur = []

    def vider(self):
        self.passe.clear()
        self.futur.clear()

    def noter(self, avant, apres):
        """Retient un pas (état avant le choix). Rien si le choix n'a rien changé.

        Renvoie True si un pas a été retenu.
        """
        if avant == apres:
            return False
        self.passe.append(avant)
        if len(self.passe) > self.limite:
            del self.passe[0]
        self.futur.clear()  # un nouveau choix efface les « Rétablir » en attente
        return True

    def peut_annuler(self):
        return bool(self.passe)

    def peut_retablir(self):
        return bool(self.futur)

    def annuler(self, actuel):
        """Renvoie l'état à remettre, ou None s'il n'y a rien à annuler."""
        if not self.passe:
            return None
        self.futur.append(actuel)
        return self.passe.pop()

    def retablir(self, actuel):
        """Renvoie l'état à remettre, ou None s'il n'y a rien à rétablir."""
        if not self.futur:
            return None
        self.passe.append(actuel)
        return self.futur.pop()

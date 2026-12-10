"""ENTREE / ORDRE / ECART : lecture des fichiers FINAL de Marie et contrôles.

Aucune réparation : chaque écart est signalé dans la liste d'erreurs.
Le texte n'est jamais modifié.
"""

import json
import re

ENTETE_BLOC = re.compile(r"^\[(S\d{4})\]$")
NUMERO = re.compile(r"^S\d{4}$")
STATUTS = ("active", "deleted")


def lire_fichier(chemin, erreurs, nom):
    """Lit un fichier en UTF-8 strict. Renvoie la liste des lignes ou None."""
    try:
        with open(chemin, "rb") as f:
            brut = f.read()
    except OSError as e:
        erreurs.append(f"{nom} : impossible d'ouvrir le fichier ({e.strerror}).")
        return None
    try:
        contenu = brut.decode("utf-8")
    except UnicodeDecodeError as e:
        erreurs.append(f"{nom} : le fichier n'est pas en UTF-8 (octet {e.start}).")
        return None
    if "\r" in contenu:
        erreurs.append(f"{nom} : fins de ligne Windows (\\r) trouvées. Attendu : fins de ligne Linux.")
        return None
    return contenu.split("\n")


def lire_texte(chemin, erreurs):
    """ENTREE : lit texte.txt. Renvoie {id: texte} ou None."""
    lignes = lire_fichier(chemin, erreurs, "Texte")
    if lignes is None:
        return None
    if lignes[0] != "contenue":
        erreurs.append(f"Texte : la 1re ligne doit être « contenue ». Trouvé : « {lignes[0]} ».")
        return None

    # Fin de fichier : le dernier "\n" donne une ligne vide finale.
    if lignes and lignes[-1] == "":
        lignes = lignes[:-1]

    blocs = {}
    ordre_fichier = []
    courant = None
    contenu = []

    def fermer(dernier):
        if courant is None:
            return
        texte = list(contenu)
        if not dernier:
            if not texte or texte[-1] != "":
                erreurs.append(f"Texte : ligne vide manquante après le bloc {courant}.")
            else:
                texte = texte[:-1]
        if courant in blocs:
            erreurs.append(f"Texte : le bloc {courant} apparaît plusieurs fois.")
        else:
            blocs[courant] = "\n".join(texte)
            ordre_fichier.append(courant)

    for num, ligne in enumerate(lignes[1:], start=2):
        m = ENTETE_BLOC.match(ligne)
        if m:
            fermer(dernier=False)
            courant = m.group(1)
            contenu = []
        elif courant is None:
            erreurs.append(f"Texte : ligne {num} hors d'un bloc : « {ligne} ».")
        else:
            contenu.append(ligne)
    fermer(dernier=True)

    if not blocs:
        erreurs.append("Texte : aucun bloc [S0001] trouvé.")
    return blocs


def lire_ordre(chemin, erreurs):
    """ENTREE : lit order.json. Renvoie la liste des blocs ou None."""
    lignes = lire_fichier(chemin, erreurs, "Ordre")
    if lignes is None:
        return None
    if lignes[0] != "order":
        erreurs.append(f"Ordre : la 1re ligne doit être « order ». Trouvé : « {lignes[0]} ».")
        return None
    try:
        donnees = json.loads("\n".join(lignes[1:]))
    except json.JSONDecodeError as e:
        erreurs.append(f"Ordre : JSON invalide (ligne {e.lineno + 1}, colonne {e.colno}) : {e.msg}.")
        return None

    if not isinstance(donnees, dict) or not isinstance(donnees.get("blocks"), list):
        erreurs.append("Ordre : la liste « blocks » est absente.")
        return None

    blocs = []
    for i, b in enumerate(donnees["blocks"], start=1):
        if not isinstance(b, dict):
            erreurs.append(f"Ordre : l'élément n° {i} de « blocks » n'est pas un bloc.")
            continue
        ident, pos, statut = b.get("id"), b.get("position"), b.get("status")
        ok = True
        if not isinstance(ident, str) or not NUMERO.match(ident):
            erreurs.append(f"Ordre : élément n° {i} : id invalide ({ident!r}).")
            ok = False
        if not isinstance(pos, int) or isinstance(pos, bool):
            erreurs.append(f"Ordre : bloc {ident} : position invalide ({pos!r}).")
            ok = False
        if statut not in STATUTS:
            erreurs.append(f"Ordre : bloc {ident} : status invalide ({statut!r}).")
            ok = False
        if ok:
            blocs.append(b)
    return blocs


def verifier_ordre(blocs, erreurs):
    """ORDRE : doublons, positions actives 1..N, supprimés après."""
    vus = set()
    for b in blocs:
        if b["id"] in vus:
            erreurs.append(f"Ordre : le bloc {b['id']} apparaît plusieurs fois.")
        vus.add(b["id"])

    actifs = [b for b in blocs if b["status"] == "active"]
    supprimes = [b for b in blocs if b["status"] == "deleted"]
    n = len(actifs)
    positions = sorted(b["position"] for b in actifs)
    if positions != list(range(1, n + 1)):
        erreurs.append(
            f"Ordre : les positions des blocs actifs doivent aller de 1 à {n} sans trou. "
            f"Trouvé : {positions}."
        )
    for b in supprimes:
        if b["position"] <= n:
            erreurs.append(f"Ordre : le bloc supprimé {b['id']} est en position {b['position']}, avant la fin des blocs actifs.")


def comparer(textes, blocs, erreurs):
    """ECART : mêmes numéros dans les deux fichiers."""
    ids_texte = set(textes)
    ids_ordre = {b["id"] for b in blocs}
    for ident in sorted(ids_ordre - ids_texte):
        erreurs.append(f"Écart : le bloc {ident} est dans l'ordre mais manque dans le texte.")
    for ident in sorted(ids_texte - ids_ordre):
        erreurs.append(f"Écart : le bloc {ident} est dans le texte mais absent de l'ordre.")


def charger(chemin_texte, chemin_ordre):
    """Renvoie (paragraphes dans l'ordre de lecture, erreurs).

    S'il y a la moindre erreur, aucun paragraphe n'est renvoyé.
    """
    erreurs = []
    textes = lire_texte(chemin_texte, erreurs)
    blocs = lire_ordre(chemin_ordre, erreurs)
    if textes is None or blocs is None:
        return [], erreurs
    verifier_ordre(blocs, erreurs)
    comparer(textes, blocs, erreurs)
    if erreurs:
        return [], erreurs

    actifs = sorted((b for b in blocs if b["status"] == "active"), key=lambda b: b["position"])
    return [textes[b["id"]] for b in actifs], []

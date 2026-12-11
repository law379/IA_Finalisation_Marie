"""SORTIE : fichier de projet .msb (sauvegarde du travail).

Un .msb est une archive (comme un .zip) qui contient :
- texte.txt et order.json : les deux fichiers de Marie, copiés octet par octet ;
- reglages.json : la mise en page et la mise en forme de chaque paragraphe
  et de chaque morceau de texte.

Le texte de Marie n'est jamais modifié.
À l'ouverture, tout est contrôlé. Au moindre problème : ErreurProjet, avec un
message clair. Aucun repli silencieux.
"""

import base64
import hashlib
import json
import os
import zipfile
from dataclasses import asdict, fields

from PySide6.QtCore import QByteArray, QDataStream, QIODevice
from PySide6.QtGui import QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFormat, QTextListFormat

from app.page import COLONNES_MAX, MiseEnPage

# Réglages ajoutés avec la sortie ODT (absents des anciens .msb).
AJOUTS_ODT = ("colonnes", "cesure", "eviter_lignes_seules")

EXTENSION = ".msb"
VERSION_MSB = 1
NOM_TEXTE = "texte.txt"
NOM_ORDRE = "order.json"
NOM_REGLAGES = "reglages.json"
# Format binaire des réglages Qt figé : un .msb reste lisible avec un Qt plus récent.
VERSION_FLUX = QDataStream.Version.Qt_6_5


class ErreurProjet(Exception):
    """Fichier .msb illisible, abîmé ou qui ne correspond pas au texte."""


# ---------- Formats Qt <-> texte ----------

def _format_en_texte(fmt):
    octets = QByteArray()
    flux = QDataStream(octets, QIODevice.OpenModeFlag.WriteOnly)
    flux.setVersion(VERSION_FLUX)
    flux.writeQVariant(fmt)
    return base64.b64encode(bytes(octets)).decode("ascii")


def _texte_en_format(texte, attendu):
    try:
        octets = QByteArray(base64.b64decode(texte.encode("ascii"), validate=True))
    except (ValueError, AttributeError) as e:
        raise ErreurProjet(f"Réglage de mise en forme illisible ({e}).") from e
    flux = QDataStream(octets, QIODevice.OpenModeFlag.ReadOnly)
    flux.setVersion(VERSION_FLUX)
    fmt = flux.readQVariant()
    if flux.status() != QDataStream.Status.Ok or not isinstance(fmt, QTextFormat):
        raise ErreurProjet("Réglage de mise en forme abîmé.")
    if not isinstance(fmt, attendu):
        converti = {"QTextBlockFormat": fmt.toBlockFormat, "QTextCharFormat": fmt.toCharFormat,
                    "QTextListFormat": fmt.toListFormat}.get(attendu.__name__)
        if converti is None or fmt.type() != attendu().type():
            raise ErreurProjet("Réglage de mise en forme d'un mauvais type.")
        fmt = converti()
    return fmt


def _sans_liste(fmt):
    """Le lien vers une liste est un numéro interne à Qt : il est refait à l'ouverture."""
    fmt.clearProperty(QTextFormat.Property.ObjectIndex)
    return fmt


def empreinte(document):
    return hashlib.sha256(document.toPlainText().encode("utf-8")).hexdigest()


# ---------- Document -> description ----------

def decrire_document(document):
    """Décrit la mise en forme du document, bloc par bloc et morceau par morceau."""
    formats = []
    index = {}

    def numero(fmt):
        cle = _format_en_texte(fmt)
        if cle not in index:
            index[cle] = len(formats)
            formats.append(cle)
        return index[cle]

    listes = []
    numero_liste = {}
    blocs = []
    bloc = document.begin()
    while bloc.isValid():
        morceaux = []
        it = bloc.begin()
        while not it.atEnd():
            morceau = it.fragment()
            if morceau.isValid():
                morceaux.append([morceau.length(), numero(morceau.charFormat())])
            it += 1
        liste = bloc.textList()
        n_liste = None
        if liste is not None:
            cle = id(liste)
            if cle not in numero_liste:
                numero_liste[cle] = len(listes)
                listes.append(numero(_sans_liste(QTextListFormat(liste.format()))))
            n_liste = numero_liste[cle]
        blocs.append({
            "longueur": bloc.length() - 1,
            "paragraphe": numero(_sans_liste(bloc.blockFormat())),
            "caracteres": numero(bloc.charFormat()),
            "liste": n_liste,
            "morceaux": morceaux,
        })
        bloc = bloc.next()
    return {"formats": formats, "listes": listes, "blocs": blocs, "empreinte": empreinte(document)}


# ---------- Description -> document ----------

def _champ(dico, cle, types, ou):
    if not isinstance(dico, dict) or cle not in dico:
        raise ErreurProjet(f"Réglages incomplets : « {cle} » manque ({ou}).")
    valeur = dico[cle]
    if not isinstance(valeur, types) or isinstance(valeur, bool) and bool not in types:
        raise ErreurProjet(f"Réglages abîmés : « {cle} » a une valeur invalide ({ou}).")
    return valeur


def restaurer_document(document, description):
    """Remet la mise en forme sur le document, qui contient déjà le texte seul.

    Le texte n'est jamais touché : seuls les formats changent.
    """
    attendu = _champ(description, "empreinte", (str,), "texte")
    if empreinte(document) != attendu:
        raise ErreurProjet("Le texte ne correspond pas aux réglages enregistrés.")
    textes = _champ(description, "formats", (list,), "formats")
    blocs = _champ(description, "blocs", (list,), "blocs")
    listes = _champ(description, "listes", (list,), "listes")
    if document.blockCount() != len(blocs):
        raise ErreurProjet(
            f"Nombre de paragraphes différent : {document.blockCount()} dans le texte, "
            f"{len(blocs)} dans les réglages."
        )
    cache = {}

    def fmt(n, attendu):
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n < len(textes):
            raise ErreurProjet("Réglages abîmés : numéro de format invalide.")
        cle = (n, attendu)
        if cle not in cache:
            cache[cle] = _texte_en_format(textes[n], attendu)
        return cache[cle]

    formats_listes = [fmt(n, QTextListFormat) for n in listes]

    # Contrôle complet avant de toucher au document.
    bloc = document.begin()
    for i, b in enumerate(blocs, start=1):
        ou = f"paragraphe {i}"
        longueur = _champ(b, "longueur", (int,), ou)
        if longueur != bloc.length() - 1:
            raise ErreurProjet(f"Le {ou} n'a pas la longueur enregistrée.")
        morceaux = _champ(b, "morceaux", (list,), ou)
        total = 0
        for m in morceaux:
            if (not isinstance(m, list) or len(m) != 2 or not isinstance(m[0], int)
                    or isinstance(m[0], bool) or m[0] <= 0):
                raise ErreurProjet(f"Réglages abîmés : morceau invalide ({ou}).")
            fmt(m[1], QTextCharFormat)
            total += m[0]
        if total != longueur:
            raise ErreurProjet(f"Les morceaux du {ou} ne couvrent pas tout le texte.")
        fmt(_champ(b, "paragraphe", (int,), ou), QTextBlockFormat)
        fmt(_champ(b, "caracteres", (int,), ou), QTextCharFormat)
        n_liste = b.get("liste") if isinstance(b, dict) else None
        if "liste" not in b or n_liste is not None and (
                not isinstance(n_liste, int) or isinstance(n_liste, bool)
                or not 0 <= n_liste < len(formats_listes)):
            raise ErreurProjet(f"Réglages abîmés : liste invalide ({ou}).")
        bloc = bloc.next()

    # Application.
    listes_faites = {}
    curseur = QTextCursor(document)
    curseur.beginEditBlock()
    bloc = document.begin()
    for b in blocs:
        curseur.setPosition(bloc.position())
        curseur.setBlockFormat(fmt(b["paragraphe"], QTextBlockFormat))
        curseur.setBlockCharFormat(fmt(b["caracteres"], QTextCharFormat))
        debut = bloc.position()
        for longueur, n in b["morceaux"]:
            curseur.setPosition(debut)
            curseur.setPosition(debut + longueur, QTextCursor.MoveMode.KeepAnchor)
            curseur.setCharFormat(fmt(n, QTextCharFormat))
            debut += longueur
        if b["liste"] is not None:
            if b["liste"] in listes_faites:
                listes_faites[b["liste"]].add(bloc)
            else:
                listes_faites[b["liste"]] = QTextCursor(bloc).createList(formats_listes[b["liste"]])
        bloc = bloc.next()
    curseur.endEditBlock()

    if empreinte(document) != attendu:
        raise ErreurProjet("Le texte a changé pendant l'ouverture : arrêt.")


# ---------- Mise en page ----------

def page_en_dict(mise_en_page):
    return asdict(mise_en_page)


def dict_en_page(dico):
    if not isinstance(dico, dict):
        raise ErreurProjet("Réglages de page abîmés.")
    attendus = {f.name for f in fields(MiseEnPage)}
    # Un .msb écrit avant la sortie ODT n'a pas ces réglages : ils prennent leur valeur de départ.
    defaut = MiseEnPage()
    dico = {**{c: getattr(defaut, c) for c in AJOUTS_ODT if c not in dico}, **dico}
    if set(dico) != attendus:
        manque = sorted(attendus - set(dico))
        trop = sorted(set(dico) - attendus)
        raise ErreurProjet(f"Réglages de page différents : manque {manque}, en trop {trop}.")
    valeurs = {}
    for f in fields(MiseEnPage):
        v = dico[f.name]
        modele = getattr(defaut, f.name)
        if isinstance(modele, bool):
            ok = isinstance(v, bool)
        elif isinstance(modele, float):
            ok = isinstance(v, (int, float)) and not isinstance(v, bool)
            v = float(v) if ok else v
        else:
            ok = isinstance(v, type(modele)) and not isinstance(v, bool)
        if not ok:
            raise ErreurProjet(f"Réglage de page invalide : « {f.name} ».")
        valeurs[f.name] = v
    if not 1 <= valeurs["colonnes"] <= COLONNES_MAX:
        raise ErreurProjet(f"Réglage de page invalide : « colonnes » ({valeurs['colonnes']}).")
    return MiseEnPage(**valeurs)


# ---------- Fichier .msb ----------

def enregistrer(chemin, texte_octets, ordre_octets, document, mise_en_page):
    """Écrit le fichier .msb. Le fichier n'est remplacé que si tout a réussi."""
    reglages = {
        "format_msb": VERSION_MSB,
        "page": page_en_dict(mise_en_page),
        "document": decrire_document(document),
    }
    contenu = json.dumps(reglages, ensure_ascii=False, indent=1).encode("utf-8")
    provisoire = str(chemin) + ".enregistrement"
    try:
        with zipfile.ZipFile(provisoire, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(NOM_TEXTE, texte_octets)
            archive.writestr(NOM_ORDRE, ordre_octets)
            archive.writestr(NOM_REGLAGES, contenu)
        os.replace(provisoire, chemin)
    finally:
        if os.path.exists(provisoire):
            os.remove(provisoire)


def ouvrir(chemin):
    """Renvoie (texte_octets, ordre_octets, mise_en_page, description du document)."""
    try:
        with zipfile.ZipFile(chemin) as archive:
            noms = set(archive.namelist())
            attendus = {NOM_TEXTE, NOM_ORDRE, NOM_REGLAGES}
            if noms != attendus:
                raise ErreurProjet(
                    f"Contenu inattendu : manque {sorted(attendus - noms)}, en trop {sorted(noms - attendus)}."
                )
            texte = archive.read(NOM_TEXTE)
            ordre = archive.read(NOM_ORDRE)
            brut = archive.read(NOM_REGLAGES)
    except zipfile.BadZipFile as e:
        raise ErreurProjet("Ce fichier n'est pas un projet .msb (archive illisible).") from e
    except OSError as e:
        raise ErreurProjet(f"Lecture impossible : {e}") from e
    try:
        reglages = json.loads(brut.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ErreurProjet(f"Réglages illisibles ({e}).") from e
    version = _champ(reglages, "format_msb", (int,), "version")
    if version != VERSION_MSB:
        raise ErreurProjet(f"Version de .msb inconnue : {version} (attendue : {VERSION_MSB}).")
    page = dict_en_page(_champ(reglages, "page", (dict,), "page"))
    description = _champ(reglages, "document", (dict,), "document")
    return texte, ordre, page, description

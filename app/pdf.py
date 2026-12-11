"""SORTIE : écriture du document mis en forme en PDF.

Le PDF est dessiné exactement comme l'« Aperçu » (`imprimer` de `app/page.py`) :
police, paragraphes, rôles, page, en-tête et pied, numéros, listes, miroir,
table des matières, modèles, cascade. Le texte de Marie n'est jamais modifié.
"""

import os

from PySide6.QtPrintSupport import QPrinter

from app.page import imprimante, imprimer

EXTENSION_PDF = ".pdf"


class ErreurPdf(Exception):
    """Le PDF n'a pas pu être écrit."""


def nom_pdf(chemin_base, dossier_sortie=None):
    """Nom proposé : nom du fichier de Marie (ou du .msb) en .pdf, dans le dossier de sortie s'il est choisi."""
    base = os.path.splitext(os.path.basename(chemin_base))[0] if chemin_base else "document"
    dossier = dossier_sortie or (os.path.dirname(chemin_base) if chemin_base else "")
    return os.path.join(dossier, base + EXTENSION_PDF) if dossier else base + EXTENSION_PDF


def exporter_pdf(document, mp, chemin):
    """Écrit le PDF. Renvoie (chemin écrit, nombre de pages). Lève ErreurPdf si l'écriture échoue.

    Écrit d'abord un fichier provisoire, le vérifie, puis le met à la place du fichier final :
    un ancien PDF n'est jamais laissé à moitié écrit, et Qt ne peut pas échouer en silence.
    """
    if not chemin.lower().endswith(EXTENSION_PDF):
        chemin += EXTENSION_PDF
    dossier = os.path.dirname(os.path.abspath(chemin))
    if not os.path.isdir(dossier):
        raise ErreurPdf(f"Dossier introuvable : {dossier}")
    provisoire = chemin + ".tmp"
    try:
        imp = imprimante(mp)
    except ValueError as e:
        raise ErreurPdf(str(e)) from e
    imp.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    imp.setOutputFileName(provisoire)
    imp.setDocName(os.path.splitext(os.path.basename(chemin))[0])
    imp.setCreator("Finalisation Marie")
    try:
        try:
            total = imprimer(document, imp, mp)
        except ValueError as e:
            raise ErreurPdf(f"Impossible d'écrire le PDF :\n{chemin}\n{e}") from e
        del imp  # ferme le fichier provisoire
        try:
            with open(provisoire, "rb") as f:
                debut = f.read(5)
        except OSError as e:
            raise ErreurPdf(f"Impossible d'écrire le PDF :\n{chemin}\n{e}") from e
        if debut != b"%PDF-":
            raise ErreurPdf(f"Le PDF écrit est vide ou abîmé :\n{chemin}")
        try:
            os.replace(provisoire, chemin)
        except OSError as e:
            raise ErreurPdf(
                f"Impossible de remplacer le fichier (est-il ouvert dans un autre logiciel ?) :\n{chemin}\n{e}"
            ) from e
    finally:
        if os.path.exists(provisoire):
            os.remove(provisoire)
    return chemin, total

"""FORME : lignes vides et position sur la page.

- Lignes vides avant / après un paragraphe : de l'espace réservé, en lignes de ce paragraphe.
  Aucun caractère n'est ajouté : le texte de Marie ne change jamais.
- Position sur la page (haut, centre, bas) : le paragraphe, ou plusieurs paragraphes qui se
  suivent avec la même position, vont seuls sur une page et y sont placés en haut, au centre
  ou en bas. Gauche / centre / droite : c'est l'alignement (barre Paragraphe).
- Retrait gauche et droite (cm) : décale tout le paragraphe (marges du paragraphe Qt).

Les réglages sont gardés dans chaque paragraphe (`app/forme.py`, champs `lignes_avant`,
`lignes_apres`, `position`). L'espace réel est calculé à la sortie, sur une copie :
`preparer` sert à l'aperçu, au PDF et à l'ODT. Tout reste dans la zone de texte :
les marges, l'en-tête, le pied de page et les numéros ne bougent pas.
Un groupe trop haut pour une page commence simplement en haut de sa page.
"""

import math

from PySide6.QtGui import QFontMetricsF, QTextBlockFormat, QTextCursor, QTextFormat

from app.forme import POSITIONS, format_paragraphe_partiel, lire_paragraphe

PX_PAR_CM = 96 / 2.54
MARGE_SECURITE = 2  # px : un groupe « en bas » ne doit pas déborder sur la page suivante


def format_retrait_cote(cote, cm):
    """Format de paragraphe qui ne change que le retrait gauche ou droite (cm)."""
    f = QTextBlockFormat()
    if cote == "gauche":
        f.setLeftMargin(cm * PX_PAR_CM)
    elif cote == "droite":
        f.setRightMargin(cm * PX_PAR_CM)
    else:
        raise ValueError(f"Côté de retrait inconnu : {cote}")
    return f


def lire_retraits(fmt):
    """(retrait gauche, retrait droite) en cm."""
    return round(fmt.leftMargin() / PX_PAR_CM, 2), round(fmt.rightMargin() / PX_PAR_CM, 2)


def hauteur_ligne(document, bloc):
    """Hauteur d'une ligne de ce paragraphe (px) : police du début du paragraphe × interligne."""
    curseur = QTextCursor(bloc)
    if bloc.length() > 1:
        curseur.movePosition(QTextCursor.MoveOperation.NextCharacter)
    police = curseur.charFormat().font().resolve(document.defaultFont())
    interligne = lire_paragraphe(bloc.blockFormat()).interligne
    return QFontMetricsF(police).lineSpacing() * interligne


def marques(fmt):
    """Petits textes montrés dans la zone de texte (l'espace réel se voit à l'aperçu)."""
    para = lire_paragraphe(fmt)
    vues = []
    if para.position != "aucune":
        vues.append(POSITIONS[para.position])
    if para.lignes_avant:
        vues.append(f"{para.lignes_avant} ligne{'s' if para.lignes_avant > 1 else ''} vide{'s' if para.lignes_avant > 1 else ''} avant")
    if para.lignes_apres:
        vues.append(f"{para.lignes_apres} ligne{'s' if para.lignes_apres > 1 else ''} vide{'s' if para.lignes_apres > 1 else ''} après")
    return vues


def groupes(document):
    """Paragraphes placés sur la page : liste de (position, [numéros de paragraphe qui se suivent])."""
    sortie = []
    bloc = document.begin()
    while bloc.isValid():
        position = lire_paragraphe(bloc.blockFormat()).position
        if position != "aucune":
            if sortie and sortie[-1][0] == position and sortie[-1][1][-1] == bloc.blockNumber() - 1:
                sortie[-1][1].append(bloc.blockNumber())
            else:
                sortie.append((position, [bloc.blockNumber()]))
        bloc = bloc.next()
    return sortie


def _saut_avant(bloc):
    c = QTextCursor(bloc)
    c.mergeBlockFormat(format_paragraphe_partiel("nouvelle_page", True))


def preparer(document, hauteur_page, espaceur=True):
    """Transforme lignes vides et positions en vrais espaces et sauts de page.

    `document` est une COPIE déjà réglée sur la page (setPageSize) : elle est modifiée.
    Le texte n'est pas touché.
    Qt ignore l'espace avant du tout premier paragraphe : pour l'aperçu et le PDF
    (`espaceur=True`), cet espace devient un paragraphe vide de même hauteur, sans texte,
    seulement dans la copie. L'ODT (`espaceur=False`) garde l'espace avant : LibreOffice le respecte.
    """
    if hauteur_page <= 0:
        raise ValueError("Hauteur de page impossible pour placer le texte.")
    # 1. Lignes vides : ajoutées aux espaces avant / après.
    bloc = document.begin()
    while bloc.isValid():
        para = lire_paragraphe(bloc.blockFormat())
        if para.lignes_avant or para.lignes_apres:
            ligne = hauteur_ligne(document, bloc)
            fmt = bloc.blockFormat()
            fmt.setTopMargin(fmt.topMargin() + para.lignes_avant * ligne)
            fmt.setBottomMargin(fmt.bottomMargin() + para.lignes_apres * ligne)
            QTextCursor(bloc).setBlockFormat(fmt)
        bloc = bloc.next()

    # 2. Groupes placés : seuls sur leur page.
    liste = groupes(document)
    for _, numeros in liste:
        premier = document.findBlockByNumber(numeros[0])
        if premier.blockNumber() > 0:  # sur le 1er paragraphe, un saut donnerait une page vide
            _saut_avant(premier)
        suivant = document.findBlockByNumber(numeros[-1]).next()
        if suivant.isValid():
            _saut_avant(suivant)

    # 3. Haut / centre / bas : décalage du 1er paragraphe du groupe, groupe par groupe
    #    (chaque groupe commence sa page : les suivants restent justes).
    mise_en_page = document.documentLayout()
    for position, numeros in liste:
        if position == "haut":
            continue
        premier = document.findBlockByNumber(numeros[0])
        dernier = document.findBlockByNumber(numeros[-1])
        haut_texte = mise_en_page.blockBoundingRect(premier).top()
        haut_page = math.floor((haut_texte + 0.5) / hauteur_page) * hauteur_page
        hauteur = mise_en_page.blockBoundingRect(dernier).bottom() - haut_page
        if premier.blockNumber() == 0:
            hauteur += premier.blockFormat().topMargin()  # ignoré par Qt, compté quand même
        libre = hauteur_page - hauteur - MARGE_SECURITE
        if libre <= 0:
            continue  # trop haut pour une page : commence en haut
        decalage = libre / 2 if position == "centre" else libre
        fmt = premier.blockFormat()
        fmt.setTopMargin(fmt.topMargin() + decalage)
        QTextCursor(premier).setBlockFormat(fmt)

    if espaceur:
        _espaceur_au_debut(document)
    return document


def _espaceur_au_debut(document):
    """Espace avant du 1er paragraphe -> paragraphe vide de même hauteur (copie seulement)."""
    premier = document.begin()
    para = lire_paragraphe(premier.blockFormat())
    hauteur = premier.blockFormat().topMargin()
    if hauteur <= 0 or not (para.lignes_avant or para.position != "aucune"):
        return
    fmt = premier.blockFormat()
    curseur = QTextCursor(premier)
    fmt_reel = QTextBlockFormat(fmt)
    fmt_reel.setTopMargin(0)
    fmt_reel.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_Auto)
    curseur.insertBlock(fmt_reel, curseur.charFormat())  # le texte passe dans le paragraphe suivant
    vide = QTextBlockFormat()
    vide.setPageBreakPolicy(fmt.pageBreakPolicy())  # page 1 vide (couverture) gardée si voulue
    vide.setLineHeight(hauteur, QTextBlockFormat.LineHeightTypes.FixedHeight.value)
    QTextCursor(document.begin()).setBlockFormat(vide)


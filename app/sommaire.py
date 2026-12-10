"""SOMMAIRE : groupe 6c — table des matières.

Fabriquée à partir des paragraphes de rôle Titre (et Sous-titre), avec leurs numéros de page.
Elle est ajoutée seulement dans une copie du document, pour l'aperçu et la sortie :
la zone de travail et le texte de Marie ne changent pas.
"""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontMetricsF, QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFormat

from app.roles import lire_role

# clé : nom affiché
PLACES_SOMMAIRE = {
    "aucun": "Aucune",
    "debut": "Au début",
    "apres_premiere": "Après la première page",
}
TITRE_SOMMAIRE = "Table des matières"
RETRAIT_SOUS_TITRE = 0.75  # cm
PX_PAR_CM = 96 / 2.54
_MARQUE = 1_000_000  # numéro interne des paragraphes d'origine (userState)


def entrees(document, titres_seuls=False):
    """[(niveau, texte, numéro du paragraphe)] pour les titres et sous-titres."""
    resultat = []
    bloc = document.begin()
    while bloc.isValid():
        role = lire_role(bloc.blockFormat())
        if role == "titre" or (role == "sous_titre" and not titres_seuls):
            texte = bloc.text().replace(" ", " ").strip()
            resultat.append((1 if role == "titre" else 2, texte, bloc.blockNumber()))
        bloc = bloc.next()
    return resultat


def page_du_bloc(document, bloc):
    """Numéro de page (à partir de 1) d'un paragraphe dans un document mis en pages."""
    haut = document.documentLayout().blockBoundingRect(bloc).top()
    # + 1 px : un paragraphe en haut de page est parfois placé une fraction de pixel trop tôt.
    return int((haut + 1) // document.pageSize().height()) + 1


def _saut_avant(bloc):
    return bool(bloc.blockFormat().pageBreakPolicy() & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)


def _mettre_saut(bloc):
    c = QTextCursor(bloc)
    fmt = c.blockFormat()
    fmt.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
    c.setBlockFormat(fmt)


def _ligne(entree_texte, numero, police, largeur):
    """Texte d'une ligne : « titre ........ 3 », les points remplissent la place."""
    mesure = QFontMetricsF(police)
    fin = f" {numero}"
    place = largeur - mesure.horizontalAdvance(entree_texte + " ") - mesure.horizontalAdvance(fin)
    points = max(3, int(place // mesure.horizontalAdvance(".")))
    return f"{entree_texte} {'.' * points}{fin}"


def ajouter_sommaire(copie, place, titres_seuls, police_famille):
    """Ajoute la table des matières dans `copie` (déjà mise en pages). Renvoie le nombre d'entrées.

    `copie` doit être une copie : le document de travail n'est jamais modifié.
    """
    if place == "aucun":
        return 0
    if place not in PLACES_SOMMAIRE:
        raise ValueError(f"Place de la table des matières inconnue : {place}")
    liste = entrees(copie, titres_seuls)

    # Marquer les paragraphes d'origine pour les retrouver après l'ajout.
    bloc = copie.begin()
    while bloc.isValid():
        bloc.setUserState(_MARQUE + bloc.blockNumber())
        bloc = bloc.next()

    # Où insérer : au début, ou avant le premier paragraphe qui tombe en page 2 ou plus.
    cible = copie.begin()
    if place == "apres_premiere":
        bloc = copie.begin()
        cible = None
        while bloc.isValid():
            if page_du_bloc(copie, bloc) >= 2:
                cible = bloc
                break
            bloc = bloc.next()
    a_la_fin = cible is None  # tout tient sur une page : la table va à la fin
    avec_saut = a_la_fin or cible.blockNumber() > 0 or _saut_avant(cible)
    etat_cible = None if a_la_fin else cible.userState()

    largeur = copie.pageSize().width()
    police_titre = QFont(police_famille)
    police_titre.setPointSize(16)
    police_titre.setBold(True)
    police_entree = QFont(police_famille)
    police_entree.setPointSize(12)

    # Paragraphes de la table, insérés juste avant `cible` (qui garde son texte et son format).
    fmt_titre = QTextBlockFormat()
    fmt_titre.setAlignment(Qt.AlignmentFlag.AlignHCenter)
    fmt_titre.setBottomMargin(24)
    if avec_saut:
        fmt_titre.setPageBreakPolicy(QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore)
    car_titre = QTextCharFormat()
    car_titre.setFont(police_titre)
    precedent = copie.lastBlock() if a_la_fin else cible.previous()
    if precedent.isValid():
        c = QTextCursor(precedent)
        c.movePosition(QTextCursor.MoveOperation.EndOfBlock)
        c.insertBlock(fmt_titre, car_titre)
    else:
        # `cible` est le premier paragraphe : on le pousse d'un cran.
        etat = cible.userState()
        c = QTextCursor(cible)
        c.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        c.insertBlock(cible.blockFormat(), cible.charFormat())
        copie.begin().next().setUserState(etat)
        c = QTextCursor(copie.begin())
        c.setBlockFormat(fmt_titre)
        c.setBlockCharFormat(car_titre)
    c.block().setUserState(-1)
    c.insertText(TITRE_SOMMAIRE, car_titre)
    lignes = []
    for niveau, texte, _ in liste:
        fmt = QTextBlockFormat()
        fmt.setBottomMargin(4)
        fmt.setLeftMargin(RETRAIT_SOUS_TITRE * PX_PAR_CM if niveau == 2 else 0)
        car = QTextCharFormat()
        car.setFont(police_entree)
        c.insertBlock(fmt, car)
        c.block().setUserState(-1)
        lignes.append((c.block(), niveau, texte))
    # La suite commence sur une nouvelle page.
    if etat_cible is not None:
        bloc = copie.begin()
        while bloc.isValid():
            if bloc.userState() == etat_cible:
                _mettre_saut(bloc)
                break
            bloc = bloc.next()

    # Numéros de page : deux passes (la table peut décaler les pages).
    for _ in range(2):
        pages = {}
        bloc = copie.begin()
        while bloc.isValid():
            if bloc.userState() >= _MARQUE:
                pages[bloc.userState() - _MARQUE] = page_du_bloc(copie, bloc)
            bloc = bloc.next()
        for (bloc_ligne, niveau, texte), (_, _, numero_bloc) in zip(lignes, liste):
            retrait = RETRAIT_SOUS_TITRE * PX_PAR_CM if niveau == 2 else 0
            contenu = _ligne(texte, pages[numero_bloc], police_entree, largeur - retrait - 2)
            lc = QTextCursor(bloc_ligne)
            lc.movePosition(QTextCursor.MoveOperation.EndOfBlock, QTextCursor.MoveMode.KeepAnchor)
            car = QTextCharFormat()
            car.setFont(police_entree)
            lc.insertText(contenu, car)
    return len(liste)

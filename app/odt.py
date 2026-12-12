"""SORTIE : écriture du document mis en forme en ODT (LibreOffice, format libre).

Reprend toute la mise en forme : police, paragraphes, rôles (Titre et Sous-titre deviennent
de vrais titres LibreOffice), listes, sauts de page, format, orientation, marges (et miroir),
en-tête, pied de page, numéros, table des matières, modèles, cascade.
Ajoute ce que Qt ne sait pas faire : colonnes, césure, pas de ligne seule en haut ou en bas de page.

Le texte de Marie n'est jamais modifié : chaque caractère est écrit tel quel
(espaces, tabulations et retours à la ligne internes compris).
"""

import os
import zipfile
from xml.sax.saxutils import escape, quoteattr

from PySide6.QtCore import QSizeF, Qt
from PySide6.QtGui import QFont, QGuiApplication, QPageLayout, QTextBlockFormat, QTextFormat, QTextListFormat

from app.page import COLONNES_MAX, FORMATS, POSITIONS_NUMERO, STYLES_NUMERO, TAILLE_ENTETE, imprimante
from app.position import preparer
from app.roles import lire_role
from app.sommaire import PLACES_SOMMAIRE, RETRAIT_SOUS_TITRE, TITRE_SOMMAIRE, entrees, page_du_bloc

EXTENSION_ODT = ".odt"
MIME_ODT = "application/vnd.oasis.opendocument.text"
ECART_COLONNES = 1.0  # cm entre deux colonnes
LANGUE, PAYS = "fr", "FR"  # pour la césure
RETOUR_INTERNE = " "  # retour à la ligne dans un bloc (poème)
PT_PAR_PX = 72 / 96
CM_PAR_PX = 2.54 / 96

NS = (
    'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
    'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
    'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
    'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
    'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
    'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" '
    'xmlns:dc="http://purl.org/dc/elements/1.1/" '
    'xmlns:xlink="http://www.w3.org/1999/xlink" '
    'xmlns:xml="http://www.w3.org/XML/1998/namespace" '
    'office:version="1.3"'
)

# Puces et numéros : style de liste Qt -> (puce, format de numéro)
_LISTES_QT = {
    QTextListFormat.Style.ListDisc: ("•", None),
    QTextListFormat.Style.ListCircle: ("◦", None),
    QTextListFormat.Style.ListSquare: ("▪", None),
    QTextListFormat.Style.ListDecimal: (None, "1"),
    QTextListFormat.Style.ListLowerAlpha: (None, "a"),
    QTextListFormat.Style.ListUpperAlpha: (None, "A"),
    QTextListFormat.Style.ListLowerRoman: (None, "i"),
    QTextListFormat.Style.ListUpperRoman: (None, "I"),
}
_NIVEAUX_TITRE = {"titre": 1, "sous_titre": 2}


class ErreurOdt(Exception):
    """L'ODT n'a pas pu être écrit."""


def nom_odt(chemin_base, dossier_sortie=None):
    """Nom proposé : nom du fichier de Marie (ou du .msb) en .odt, dans le dossier de sortie s'il est choisi."""
    base = os.path.splitext(os.path.basename(chemin_base))[0] if chemin_base else "document"
    dossier = dossier_sortie or (os.path.dirname(chemin_base) if chemin_base else "")
    return os.path.join(dossier, base + EXTENSION_ODT) if dossier else base + EXTENSION_ODT


# ---------- Petits outils ----------

def _cm(v):
    return f"{v:.3f}cm"


def _pt(v):
    return f"{v:.2f}pt"


def texte_odf(texte):
    """Texte -> XML ODF, sans perte : ODF réduit les espaces répétés, on les écrit donc un par un.

    Retour interne (poème) -> <text:line-break/>, tabulation -> <text:tab/>.
    """
    morceaux = []
    i = 0
    n = len(texte)
    while i < n:
        c = texte[i]
        if c == RETOUR_INTERNE or c == "\n":
            morceaux.append("<text:line-break/>")
            i += 1
        elif c == "\t":
            morceaux.append("<text:tab/>")
            i += 1
        elif c == " ":
            j = i
            while j < n and texte[j] == " ":
                j += 1
            nombre = j - i
            # Un espace seul entre deux lettres reste tel quel. Tous les autres (répétés, en début
            # ou en fin de morceau) sont écrits <text:s/> : sinon ODF les supprimerait.
            if nombre == 1 and 0 < i and j < n and texte[i - 1] not in "\u2028\n\t" and texte[j] not in "\u2028\n\t":
                morceaux.append(" ")
            else:
                morceaux.append(f'<text:s text:c="{nombre}"/>')
            i = j
        else:
            j = i
            while j < n and texte[j] not in (RETOUR_INTERNE, "\n", "\t", " "):
                j += 1
            morceaux.append(escape(texte[i:j]))
            i = j
    return "".join(morceaux)


class _Styles:
    """Styles automatiques : un nom par jeu de propriétés identique."""

    def __init__(self):
        self.textes = {}
        self.paragraphes = {}
        self.polices = set()

    def texte(self, proprietes):
        cle = tuple(sorted(proprietes.items()))
        if cle not in self.textes:
            self.textes[cle] = f"T{len(self.textes) + 1}"
        if "style:font-name" in proprietes:
            self.polices.add(proprietes["style:font-name"])
        return self.textes[cle]

    def paragraphe(self, para, texte=None, maitre=None, tabulations=()):
        cle = (tuple(sorted(para.items())), tuple(sorted((texte or {}).items())), maitre, tuple(tabulations))
        if cle not in self.paragraphes:
            self.paragraphes[cle] = f"P{len(self.paragraphes) + 1}"
        if texte and "style:font-name" in texte:
            self.polices.add(texte["style:font-name"])
        return self.paragraphes[cle]

    def xml(self):
        lignes = []
        for cle, nom in self.paragraphes.items():
            para, texte, maitre, tabs = cle
            attr_maitre = f" style:master-page-name={quoteattr(maitre)}" if maitre else ""
            lignes.append(f'<style:style style:name="{nom}" style:family="paragraph"{attr_maitre}>')
            attributs = "".join(f" {k}={quoteattr(v)}" for k, v in para)
            if tabs:
                lignes.append(f"<style:paragraph-properties{attributs}><style:tab-stops>")
                for position, genre, points in tabs:
                    meneur = ' style:leader-style="dotted" style:leader-text="."' if points else ""
                    lignes.append(f'<style:tab-stop style:position="{_cm(position)}" style:type="{genre}"{meneur}/>')
                lignes.append("</style:tab-stops></style:paragraph-properties>")
            else:
                lignes.append(f"<style:paragraph-properties{attributs}/>")
            if texte:
                lignes.append("<style:text-properties" + "".join(f" {k}={quoteattr(v)}" for k, v in texte) + "/>")
            lignes.append("</style:style>")
        for cle, nom in self.textes.items():
            attributs = "".join(f" {k}={quoteattr(v)}" for k, v in cle)
            lignes.append(f'<style:style style:name="{nom}" style:family="text"><style:text-properties{attributs}/></style:style>')
        return "\n".join(lignes)


# ---------- Lecture du document Qt ----------

def _famille(fmt, defaut):
    familles = fmt.fontFamilies()
    if familles:
        return familles[0]
    return defaut


def proprietes_texte(fmt, police_defaut):
    """Police d'un morceau de texte Qt -> propriétés ODF."""
    taille = fmt.fontPointSize() or police_defaut.pointSizeF()
    p = {
        "style:font-name": _famille(fmt, police_defaut.family()),
        "fo:font-size": _pt(taille),
        "fo:font-weight": "bold" if fmt.fontWeight() >= QFont.Weight.Bold else "normal",
        "fo:font-style": "italic" if fmt.fontItalic() else "normal",
        "style:text-underline-style": "solid" if fmt.fontUnderline() else "none",
        "style:text-line-through-style": "solid" if fmt.fontStrikeOut() else "none",
    }
    if p["style:text-underline-style"] == "solid":
        p["style:text-underline-width"] = "auto"
        p["style:text-underline-color"] = "font-color"
    return p


def proprietes_paragraphe(fmt, dans_liste):
    """Format de paragraphe Qt -> propriétés ODF (les longueurs Qt sont en px à 96 ppp)."""
    horizontal = fmt.alignment() & Qt.AlignmentFlag.AlignHorizontal_Mask
    if horizontal & Qt.AlignmentFlag.AlignJustify:
        alignement = "justify"
    elif horizontal & Qt.AlignmentFlag.AlignHCenter:
        alignement = "center"
    elif horizontal & Qt.AlignmentFlag.AlignRight:
        alignement = "end"
    else:
        alignement = "start"
    p = {
        "fo:text-align": alignement,
        "fo:margin-top": _pt(fmt.topMargin() * PT_PAR_PX),
        "fo:margin-bottom": _pt(fmt.bottomMargin() * PT_PAR_PX),
        "fo:margin-right": _cm(fmt.rightMargin() * CM_PAR_PX),
    }
    if alignement == "justify":
        p["fo:text-align-last"] = "start"
    if not dans_liste:  # dans une liste, le retrait vient de la liste
        p["fo:margin-left"] = _cm(fmt.leftMargin() * CM_PAR_PX)
        p["fo:text-indent"] = _cm(fmt.textIndent() * CM_PAR_PX)
    genre = fmt.lineHeightType()
    hauteur = fmt.lineHeight()
    if genre == QTextBlockFormat.LineHeightTypes.ProportionalHeight.value:
        p["fo:line-height"] = f"{hauteur:g}%"
    elif genre == QTextBlockFormat.LineHeightTypes.FixedHeight.value:
        p["fo:line-height"] = _pt(hauteur * PT_PAR_PX)
    elif genre == QTextBlockFormat.LineHeightTypes.MinimumHeight.value:
        p["style:line-height-at-least"] = _pt(hauteur * PT_PAR_PX)
    elif genre == QTextBlockFormat.LineHeightTypes.LineDistanceHeight.value:
        p["style:line-spacing"] = _pt(hauteur * PT_PAR_PX)
    else:
        p["fo:line-height"] = "100%"
    politique = fmt.pageBreakPolicy()
    if politique & QTextFormat.PageBreakFlag.PageBreak_AlwaysBefore:
        p["fo:break-before"] = "page"
    if politique & QTextFormat.PageBreakFlag.PageBreak_AlwaysAfter:
        p["fo:break-after"] = "page"
    return p


def _fragments(bloc):
    it = bloc.begin()
    while not it.atEnd():
        frag = it.fragment()
        if frag.isValid():
            yield frag
        it += 1


def _pages_qt(document, mp):
    """Copie mise en pages comme l'aperçu (pour placer la table des matières). Lève ValueError."""
    imp = imprimante(mp)
    copie = document.clone()
    copie.setDocumentMargin(0)
    ecran = QGuiApplication.primaryScreen()
    dpi = ecran.logicalDotsPerInch() if ecran else 96
    zone = imp.pageLayout().paintRect(QPageLayout.Unit.Inch)
    copie.setPageSize(QSizeF(zone.width() * dpi, zone.height() * dpi))
    return copie


# ---------- Corps du document ----------

def _largeur_texte_cm(mp):
    largeur, hauteur = FORMATS[mp.format]
    if mp.paysage:
        largeur, hauteur = hauteur, largeur
    return largeur - mp.gauche - mp.droite


def _largeur_colonne_cm(mp):
    return (_largeur_texte_cm(mp) - (mp.colonnes - 1) * ECART_COLONNES) / mp.colonnes


def _sommaire(styles, liste, pages, police_defaut, mp, saut_avant):
    """Paragraphes de la table des matières : (saut avant, xml sans saut, xml avec saut).

    Le numéro de page est un renvoi vers le titre : LibreOffice le calcule lui-même.
    """
    famille = police_defaut.family()
    largeur = _largeur_colonne_cm(mp)
    titre_texte = {"style:font-name": famille, "fo:font-size": _pt(16), "fo:font-weight": "bold"}
    sortie = []

    def para(props, texte, tabs, contenu):
        sans = styles.paragraphe(props, texte, tabulations=tabs)
        avec = styles.paragraphe({**props, "fo:break-before": "page"}, texte, tabulations=tabs)
        return (f'<text:p text:style-name="{sans}">{contenu}</text:p>', f'<text:p text:style-name="{avec}">{contenu}</text:p>')

    props_titre = {"fo:text-align": "center", "fo:margin-top": "0pt", "fo:margin-bottom": _pt(24 * PT_PAR_PX)}
    sortie.append((saut_avant, *para(props_titre, titre_texte, (), escape(TITRE_SOMMAIRE))))
    texte_entree = {"style:font-name": famille, "fo:font-size": _pt(12), "fo:font-weight": "normal"}
    for niveau, texte, numero_bloc in liste:
        retrait = RETRAIT_SOUS_TITRE if niveau == 2 else 0.0
        props = {
            "fo:text-align": "start",
            "fo:margin-top": "0pt",
            "fo:margin-bottom": _pt(4 * PT_PAR_PX),
            "fo:margin-left": _cm(retrait),
            "fo:text-indent": "0cm",
        }
        tabs = ((largeur, "right", True),)  # depuis la marge (voir RÉGLAGES_LIBREOFFICE)
        contenu = (
            f"{texte_odf(texte)}<text:tab/>"
            f'<text:bookmark-ref text:reference-format="page" text:ref-name="titre{numero_bloc}">'
            f"{pages.get(numero_bloc, 1)}</text:bookmark-ref>"
        )
        sortie.append((False, *para(props, texte_entree, tabs, contenu)))
    return sortie


def _corps(document, mp, styles):
    """XML du corps : liste de (saut de page avant ?, xml sans saut forcé, xml avec saut forcé)."""
    police_defaut = document.defaultFont()
    if police_defaut.pointSizeF() <= 0:
        police_defaut.setPointSizeF(12)
    liste_sommaire = entrees(document, mp.sommaire_titres_seuls) if mp.sommaire != "aucun" else []
    titres_marques = {n for _, _, n in liste_sommaire}

    # Pages selon Qt : seulement pour placer la table « après la première page » et
    # pour la valeur de départ des numéros (LibreOffice les recalcule).
    pages = {}
    cible_sommaire = None
    if mp.sommaire != "aucun":
        copie = _pages_qt(document, mp)
        decalage = 1  # la table prend au moins une page avant le texte qui suit
        bloc = copie.begin()
        while bloc.isValid():
            pages[bloc.blockNumber()] = page_du_bloc(copie, bloc) + decalage
            bloc = bloc.next()
        if mp.sommaire == "debut":
            cible_sommaire = 0
        else:
            cible_sommaire = None  # à la fin si tout tient sur une page
            bloc = copie.begin()
            while bloc.isValid():
                if page_du_bloc(copie, bloc) >= 2:
                    cible_sommaire = bloc.blockNumber()
                    break
                bloc = bloc.next()

    # Paragraphes de Marie, groupés par liste.
    elements = []  # (saut avant, xml sans saut, xml avec saut, liste Qt ou None)
    bloc = document.begin()
    while bloc.isValid():
        fmt = bloc.blockFormat()
        liste = bloc.textList()
        props = proprietes_paragraphe(fmt, liste is not None)
        saut = props.pop("fo:break-before", None) == "page"
        role = lire_role(fmt)
        niveau = _NIVEAUX_TITRE.get(role)
        texte_para = proprietes_texte(bloc.charFormat(), police_defaut)
        sans = styles.paragraphe(props, texte_para)
        avec = styles.paragraphe({**props, "fo:break-before": "page"}, texte_para)
        contenu = []
        if bloc.blockNumber() in titres_marques:
            contenu.append(f'<text:bookmark text:name="titre{bloc.blockNumber()}"/>')
        for frag in _fragments(bloc):
            nom = styles.texte(proprietes_texte(frag.charFormat(), police_defaut))
            contenu.append(f'<text:span text:style-name="{nom}">{texte_odf(frag.text())}</text:span>')
        contenu = "".join(contenu)
        if niveau:
            balise = (f'<text:h text:outline-level="{niveau}" text:style-name="{{}}">', "</text:h>")
        else:
            balise = ('<text:p text:style-name="{}">', "</text:p>")
        xml_sans = balise[0].format(sans) + contenu + balise[1]
        xml_avec = balise[0].format(avec) + contenu + balise[1]
        if mp.sommaire != "aucun" and cible_sommaire == bloc.blockNumber():
            for s, x1, x2 in _sommaire(styles, liste_sommaire, pages, police_defaut, mp, saut):
                elements.append((s, x1, x2, None))
            saut = True  # la suite commence sur une nouvelle page
        elements.append((saut, xml_sans, xml_avec, liste))
        bloc = bloc.next()
    if mp.sommaire != "aucun" and cible_sommaire is None:
        for s, x1, x2 in _sommaire(styles, liste_sommaire, pages, police_defaut, mp, True):
            elements.append((s, x1, x2, None))
    return elements


def _styles_listes(document):
    """Styles de liste ODF pour chaque liste Qt : {id de la liste: (nom, xml)}."""
    resultat = {}
    bloc = document.begin()
    while bloc.isValid():
        liste = bloc.textList()
        if liste is not None and id(liste) not in resultat:
            fmt = liste.format()
            nom = f"L{len(resultat) + 1}"
            puce, numero = _LISTES_QT.get(fmt.style(), ("•", None))
            retrait = max(fmt.indent(), 1) * document.indentWidth() * CM_PAR_PX
            alignement = (
                '<style:list-level-properties text:list-level-position-and-space-mode="label-alignment">'
                f'<style:list-level-label-alignment text:label-followed-by="listtab" text:list-tab-stop-position="{_cm(retrait)}" '
                f'fo:text-indent="{_cm(-0.635)}" fo:margin-left="{_cm(retrait)}"/></style:list-level-properties>'
            )
            if numero:
                debut = f' text:start-value="{fmt.start()}"' if fmt.start() != 1 else ""
                niveau = (
                    f'<text:list-level-style-number text:level="1" style:num-format="{numero}"'
                    f" style:num-prefix={quoteattr(fmt.numberPrefix())} style:num-suffix={quoteattr(fmt.numberSuffix())}{debut}>"
                    f"{alignement}</text:list-level-style-number>"
                )
            else:
                niveau = f'<text:list-level-style-bullet text:level="1" text:bullet-char="{puce}">{alignement}</text:list-level-style-bullet>'
            resultat[id(liste)] = (nom, f'<text:list-style style:name="{nom}">{niveau}</text:list-style>')
        bloc = bloc.next()
    return resultat


def _contenu(document, mp):
    # Lignes vides et position sur la page : calculées comme à l'aperçu, sur une copie.
    document = _pages_qt(document, mp)
    preparer(document, document.pageSize().height(), espaceur=False)
    styles = _Styles()
    elements = _corps(document, mp, styles)
    listes = _styles_listes(document)

    # Un saut de page sur le tout premier paragraphe donne une page 1 vide (couverture), comme à l'aperçu.
    corps = []
    if elements and elements[0][0]:
        vide = styles.paragraphe({"fo:margin-top": "0pt", "fo:margin-bottom": "0pt"})
        elements.insert(0, (False, f'<text:p text:style-name="{vide}"/>', None, None))
    # La première page n'a ni en-tête ni pied si demandé : page maîtresse « Premiere ».
    if mp.rien_premiere_page and elements:
        saut, xml_sans, xml_avec, liste = elements[0]
        nom = xml_sans.split('text:style-name="', 1)[1].split('"', 1)[0]
        for cle, valeur in list(styles.paragraphes.items()):
            if valeur == nom:
                para, texte, _, tabs = cle
                nouveau = styles.paragraphe(dict(para), dict(texte), "Premiere", tabs)
                xml_sans = xml_sans.replace(f'text:style-name="{nom}"', f'text:style-name="{nouveau}"', 1)
                break
        elements[0] = (False, xml_sans, xml_avec, liste)

    deja_vues = {}
    liste_ouverte = None
    for saut, xml_sans, xml_avec, liste in elements:
        xml = xml_avec if saut else xml_sans
        cle = id(liste) if liste is not None else None
        if cle != liste_ouverte:
            if liste_ouverte is not None:
                corps.append("</text:list>")
            if cle is not None:
                nom = listes[cle][0]
                xml_id = f"liste{len(deja_vues) + 1}"
                suite = f' text:continue-list="{deja_vues[cle]}"' if cle in deja_vues else ""
                deja_vues.setdefault(cle, xml_id)
                corps.append(f'<text:list xml:id="{xml_id}" text:style-name="{nom}"{suite}>')
            liste_ouverte = cle
        if cle is not None:
            corps.append(f"<text:list-item>{xml}</text:list-item>")
        else:
            corps.append(xml)
    if liste_ouverte is not None:
        corps.append("</text:list>")

    polices = "".join(
        f"<style:font-face style:name={quoteattr(p)} svg:font-family={quoteattr(p)}/>"
        for p in sorted(styles.polices | {document.defaultFont().family()})
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f"<office:document-content {NS}>\n"
        f"<office:font-face-decls>{polices}</office:font-face-decls>\n"
        f"<office:automatic-styles>\n{styles.xml()}\n{''.join(x for _, x in listes.values())}\n</office:automatic-styles>\n"
        "<office:body><office:text>\n" + "\n".join(corps) + "\n</office:text></office:body>\n"
        "</office:document-content>\n"
    ), styles.polices


# ---------- Page, en-tête, pied ----------

def _numero_xml(style):
    page = '<text:page-number text:select-page="current">1</text:page-number>'
    if style == "simple":
        return page
    if style == "page":
        return "Page " + page
    if style == "total":
        return page + " / <text:page-count>1</text:page-count>"
    raise ValueError(f"Style de numéro inconnu : {style}")


def _bandeaux(mp):
    """{haut|bas: (centre xml, droite xml)} : en-tête et pied, comme `elements_de_page`."""
    places = {}
    if mp.entete:
        places[("haut", "centre")] = texte_odf(mp.entete)
    if mp.pied:
        places[("bas", "centre")] = texte_odf(mp.pied)
    if mp.numero != "aucun":
        cote, colonne = {"bas_centre": ("bas", "centre"), "bas_droite": ("bas", "droite"), "haut_droite": ("haut", "droite")}[
            mp.numero
        ]
        numero = _numero_xml(mp.style_numero)
        if (cote, colonne) in places:
            places[(cote, colonne)] += texte_odf("   —   ") + numero
        else:
            places[(cote, colonne)] = numero
    resultat = {}
    for cote in ("haut", "bas"):
        if (cote, "centre") in places or (cote, "droite") in places:
            resultat[cote] = (places.get((cote, "centre"), ""), places.get((cote, "droite"), ""))
    return resultat


HAUTEUR_BANDEAU = 0.4  # cm (texte de 9 pt)


def _mise_en_page_xml(nom, mp, haut, bas):
    """Style de page ODF. haut / bas : avec en-tête / pied (placés au milieu des marges, comme l'aperçu)."""
    largeur, hauteur = FORMATS[mp.format]
    if mp.paysage:
        largeur, hauteur = hauteur, largeur

    def bandeau(marge):
        exterieur = max(0.0, marge / 2 - HAUTEUR_BANDEAU / 2)
        ecart = max(0.0, marge - exterieur - HAUTEUR_BANDEAU)
        return exterieur, ecart

    marge_haut, ecart_haut = bandeau(mp.haut) if haut else (mp.haut, 0)
    marge_bas, ecart_bas = bandeau(mp.bas) if bas else (mp.bas, 0)
    colonnes = ""
    if mp.colonnes > 1:
        colonnes = f'<style:columns fo:column-count="{mp.colonnes}" fo:column-gap="{_cm(ECART_COLONNES)}"/>'
    usage = ' style:page-usage="mirrored"' if mp.miroir else ""
    xml = (
        f'<style:page-layout style:name="{nom}"{usage}>'
        f'<style:page-layout-properties fo:page-width="{_cm(largeur)}" fo:page-height="{_cm(hauteur)}" '
        f'style:print-orientation="{"landscape" if mp.paysage else "portrait"}" '
        f'fo:margin-top="{_cm(marge_haut)}" fo:margin-bottom="{_cm(marge_bas)}" '
        f'fo:margin-left="{_cm(mp.gauche)}" fo:margin-right="{_cm(mp.droite)}">{colonnes}</style:page-layout-properties>'
    )
    if haut:
        xml += (
            f'<style:header-style><style:header-footer-properties fo:min-height="{_cm(HAUTEUR_BANDEAU)}" '
            f'fo:margin-bottom="{_cm(ecart_haut)}" fo:margin-left="0cm" fo:margin-right="0cm" style:dynamic-spacing="false"/></style:header-style>'
        )
    if bas:
        xml += (
            f'<style:footer-style><style:header-footer-properties fo:min-height="{_cm(HAUTEUR_BANDEAU)}" '
            f'fo:margin-top="{_cm(ecart_bas)}" fo:margin-left="0cm" fo:margin-right="0cm" style:dynamic-spacing="false"/></style:footer-style>'
        )
    return xml + "</style:page-layout>"


def _styles(mp, police_defaut, polices):
    bandeaux = _bandeaux(mp)
    largeur = _largeur_texte_cm(mp)
    lignes_seules = "2" if mp.eviter_lignes_seules else "0"
    cesure = "true" if mp.cesure else "false"
    taille = police_defaut.pointSizeF() if police_defaut.pointSizeF() > 0 else 12
    famille = police_defaut.family()
    toutes = sorted(set(polices) | {famille})
    faces = "".join(f"<style:font-face style:name={quoteattr(p)} svg:font-family={quoteattr(p)}/>" for p in toutes)

    contenu_maitre = ""
    for cote, balise in (("haut", "header"), ("bas", "footer")):
        if cote in bandeaux:
            centre, droite = bandeaux[cote]
            contenu_maitre += (
                f'<style:{balise}><text:p text:style-name="Bandeau"><text:tab/>{centre}<text:tab/>{droite}</text:p></style:{balise}>'
            )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f"<office:document-styles {NS}>\n"
        f"<office:font-face-decls>{faces}</office:font-face-decls>\n"
        "<office:styles>\n"
        '<style:default-style style:family="paragraph">'
        f'<style:paragraph-properties fo:widows="{lignes_seules}" fo:orphans="{lignes_seules}" '
        'fo:hyphenation-ladder-count="no-limit" style:writing-mode="lr-tb"/>'
        f'<style:text-properties style:font-name={quoteattr(famille)} fo:font-size="{_pt(taille)}" '
        f'fo:language="{LANGUE}" fo:country="{PAYS}" fo:hyphenate="{cesure}" '
        'fo:hyphenation-remain-char-count="2" fo:hyphenation-push-char-count="2"/>'
        "</style:default-style>\n"
        '<style:style style:name="Bandeau" style:family="paragraph">'
        '<style:paragraph-properties fo:margin-top="0cm" fo:margin-bottom="0cm" fo:margin-left="0cm" fo:margin-right="0cm" fo:text-indent="0cm">'
        f'<style:tab-stops><style:tab-stop style:position="{_cm(largeur / 2)}" style:type="center"/>'
        f'<style:tab-stop style:position="{_cm(largeur)}" style:type="right"/></style:tab-stops></style:paragraph-properties>'
        f'<style:text-properties fo:font-size="{_pt(TAILLE_ENTETE)}" fo:hyphenate="false"/></style:style>\n'
        "</office:styles>\n"
        "<office:automatic-styles>"
        + _mise_en_page_xml("MiseEnPage", mp, "haut" in bandeaux, "bas" in bandeaux)
        + _mise_en_page_xml("MiseEnPageSeule", mp, False, False)
        + "</office:automatic-styles>\n"
        "<office:master-styles>"
        f'<style:master-page style:name="Standard" style:page-layout-name="MiseEnPage">{contenu_maitre}</style:master-page>'
        '<style:master-page style:name="Premiere" style:page-layout-name="MiseEnPageSeule" style:next-style-name="Standard"/>'
        "</office:master-styles>\n"
        "</office:document-styles>\n"
    )


def _meta(titre):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f"<office:document-meta {NS}><office:meta>"
        f"<meta:generator>Finalisation Marie</meta:generator><dc:title>{escape(titre)}</dc:title>"
        "</office:meta></office:document-meta>\n"
    )


# Réglages de LibreOffice : une ligne finie par un retour à la ligne interne (poème) n'est pas
# étirée dans un paragraphe justifié (comme à l'aperçu) ; tabulations comptées depuis la marge.
REGLAGES_LIBREOFFICE = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<office:document-settings xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
    'xmlns:ooo="http://openoffice.org/2004/office" '  # le nom « ooo:configuration-settings » en a besoin
    'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0" office:version="1.3"><office:settings>'
    '<config:config-item-set config:name="ooo:configuration-settings">'
    '<config:config-item config:name="DoNotJustifyLinesWithManualBreak" config:type="boolean">true</config:config-item>'
    '<config:config-item config:name="TabsRelativeToIndent" config:type="boolean">false</config:config-item>'
    "</config:config-item-set></office:settings></office:document-settings>\n"
)

MANIFESTE = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.3">'
    f'<manifest:file-entry manifest:full-path="/" manifest:version="1.3" manifest:media-type="{MIME_ODT}"/>'
    '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
    '<manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/>'
    '<manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>'
    '<manifest:file-entry manifest:full-path="settings.xml" manifest:media-type="text/xml"/>'
    "</manifest:manifest>\n"
)


def verifier(mp):
    """Refuse clairement un réglage impossible (lève ValueError)."""
    if mp.format not in FORMATS:
        raise ValueError(f"Format de page inconnu : {mp.format}")
    if mp.numero not in POSITIONS_NUMERO:
        raise ValueError(f"Position de numéro inconnue : {mp.numero}")
    if mp.style_numero not in STYLES_NUMERO:
        raise ValueError(f"Style de numéro inconnu : {mp.style_numero}")
    if mp.sommaire not in PLACES_SOMMAIRE:
        raise ValueError(f"Place de la table des matières inconnue : {mp.sommaire}")
    if not 1 <= mp.colonnes <= COLONNES_MAX:
        raise ValueError(f"Nombre de colonnes impossible : {mp.colonnes} (de 1 à {COLONNES_MAX}).")
    imprimante(mp)  # marges trop grandes : même refus que l'aperçu et le PDF
    if _largeur_colonne_cm(mp) <= 0:
        raise ValueError("Colonnes trop nombreuses pour la largeur de la page.")


def exporter_odt(document, mp, chemin):
    """Écrit l'ODT. Renvoie le chemin écrit. Lève ErreurOdt si l'écriture échoue.

    Écrit d'abord un fichier provisoire, le vérifie, puis le met à la place du fichier final.
    """
    if not chemin.lower().endswith(EXTENSION_ODT):
        chemin += EXTENSION_ODT
    dossier = os.path.dirname(os.path.abspath(chemin))
    if not os.path.isdir(dossier):
        raise ErreurOdt(f"Dossier introuvable : {dossier}")
    try:
        verifier(mp)
        contenu, polices = _contenu(document, mp)
        styles = _styles(mp, document.defaultFont(), polices)
    except ValueError as e:
        raise ErreurOdt(str(e)) from e
    titre = os.path.splitext(os.path.basename(chemin))[0]
    provisoire = chemin + ".tmp"
    try:
        try:
            with zipfile.ZipFile(provisoire, "w") as z:
                # « mimetype » en premier et non compressé : règle du format ODF.
                z.writestr(zipfile.ZipInfo("mimetype"), MIME_ODT, compress_type=zipfile.ZIP_STORED)
                for nom, texte in (
                    ("content.xml", contenu),
                    ("styles.xml", styles),
                    ("meta.xml", _meta(titre)),
                    ("settings.xml", REGLAGES_LIBREOFFICE),
                    ("META-INF/manifest.xml", MANIFESTE),
                ):
                    z.writestr(nom, texte.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)
            with zipfile.ZipFile(provisoire) as z:
                if z.testzip() is not None or z.read("mimetype").decode() != MIME_ODT:
                    raise ErreurOdt(f"L'ODT écrit est abîmé :\n{chemin}")
        except (OSError, zipfile.BadZipFile) as e:
            raise ErreurOdt(f"Impossible d'écrire l'ODT :\n{chemin}\n{e}") from e
        try:
            os.replace(provisoire, chemin)
        except OSError as e:
            raise ErreurOdt(
                f"Impossible de remplacer le fichier (est-il ouvert dans un autre logiciel ?) :\n{chemin}\n{e}"
            ) from e
    finally:
        if os.path.exists(provisoire):
            os.remove(provisoire)
    return chemin

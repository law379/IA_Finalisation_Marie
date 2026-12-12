# LEXIQUE — où se trouve chaque élément

Recherche rapide : chercher le MOT-CLÉ (en majuscules) dans ce fichier.
Mettre à jour après chaque travail. Une ligne par élément.

## Mots-clés
| Mot-clé | Sens |
|---|---|
| ENTREE | Lecture des fichiers .txt et order.json |
| ORDRE | Tri des blocs selon order.json |
| ECART | Détection bloc manquant / en trop |
| FENETRE | Interface (fenêtre, boutons, affichage) |
| SORTIE | Écriture du résultat |
| FORME | Mise en forme (plus tard) |
| SUIVI | Fichiers de suivi du projet |
| FINAL | Format des fichiers écrits par Marie |
| EXE | Exécutable Windows (.exe) |

## Emplacements
| Mot-clé | Élément | Fichier | Note |
|---|---|---|---|
| SUIVI | Règles de travail | `CLAUDE.md` | Lire en premier |
| SUIVI | Tâches | `TODO.md` | Section « En cours » |
| SUIVI | Index | `LEXIQUE.md` | Ce fichier |
| FENETRE | Interface graphique | PySide6 | Choix confirmé |
| SUIVI | Fichiers ignorés | `.gitignore` | `exemple/` exclu |
| ENTREE | Lecture texte / ordre | `app/lecture.py` | `lire_texte`, `lire_ordre` |
| ORDRE | Positions 1..N, doublons | `app/lecture.py` | `verifier_ordre` |
| ECART | Bloc manquant / en trop | `app/lecture.py` | `comparer` |
| ENTREE | Tout lire et contrôler | `app/lecture.py` | `charger` → (paragraphes, erreurs) |
| FENETRE | Fenêtre, Entrée / Dossier de sortie (menu Fichier) | `app/fenetre.py` | Lancer : `py -m app.fenetre` ; `choisir_entree`, `choisir_sortie` |
| FENETRE | Menus Fichier, Édition, Format, Affichage (Aperçu, Mode CSS), Aide | `app/fenetre.py` | `creer_actions` (`nouvelle_action`), `creer_menus` ; raccourcis Ctrl+O, Ctrl+S, Ctrl+Q, Ctrl+E ; Ctrl+C / Ctrl+A laissés à la zone de texte |
| FENETRE | Barre d'icônes (sous les menus) | `app/fenetre.py` | `creer_barre_icones` : Entrée, Ouvrir, Enregistrer, Annuler, Rétablir, Aperçu, PDF, ODT |
| FENETRE | Ligne d'infos Entrée / Sortie / Page / Profil | `app/fenetre.py` | `LigneInfos` (une ligne, retour à la ligne sur petit écran), `MorceauInfo` ; `info_entree`, `info_sortie`, `info_page` |
| FENETRE | Aide → À propos | `app/fenetre.py` | `a_propos`, texte `A_PROPOS` (auteur law379, licence) |
| FENETRE | Tests des menus | `tests/test_menus.py` | menus, barre d'icônes, raccourcis, Ctrl+A / Ctrl+C |
| SORTIE | Choix du dossier seulement | `app/fenetre.py` | `choisir_sortie`, rien n'est écrit |
| SORTIE | Formats décidés (PDF, ODT, `.msb`) | `TODO.md` | Section « Sortie » |
| SORTIE | Écriture du PDF | `app/pdf.py` | `exporter_pdf` (même dessin que l'aperçu : `imprimante` + `imprimer`), `nom_pdf`, `ErreurPdf`, `EXTENSION_PDF` |
| SORTIE | Fichier → « Écrire en PDF » | `app/fenetre.py` | `sortie_pdf`, `action_pdf` ; actif seulement avec un texte |
| SORTIE | Tests PDF | `tests/test_pdf.py` | Sans écran, exemple inventé ; texte relu par `texte_du_pdf` (lecteur simple, sans outil extérieur, marche aussi sous Windows) ; `charger_une_police` : police de Windows en mode sans écran |
| SORTIE | Écriture de l'ODT (LibreOffice) | `app/odt.py` | `exporter_odt`, `nom_odt`, `ErreurOdt`, `EXTENSION_ODT`, `verifier` ; XML écrit à la main (pas l'outil ODF de Qt, qui abîme les retours internes) ; `texte_odf` garde chaque espace, tabulation, retour interne |
| SORTIE | Styles ODT (page, en-tête, pied, colonnes, césure, lignes seules) | `app/odt.py` | `_styles`, `_mise_en_page_xml`, `_bandeaux` ; pages maîtresses `Standard` et `Premiere` (rien sur la 1re page) |
| SORTIE | Corps ODT (paragraphes, titres, listes, table des matières) | `app/odt.py` | `_corps`, `_contenu`, `_styles_listes`, `_sommaire` (numéros = renvois `bookmark-ref`, recalculés par LibreOffice) |
| SORTIE | Réglages LibreOffice dans l'ODT | `app/odt.py` | `REGLAGES_LIBREOFFICE` (settings.xml) : ligne de poème non étirée si justifié, tabulations depuis la marge ; `xmlns:ooo` obligatoire sinon ignoré |
| SORTIE | Fichier → « Écrire en ODT » | `app/fenetre.py` | `sortie_odt`, `action_odt` ; actif seulement avec un texte |
| SORTIE | Tests ODT | `tests/test_odt.py` | Sans écran, exemple inventé ; texte relu dans le XML (`_texte`) et comparé caractère par caractère |
| FORME | Colonnes, césure, lignes seules (ODT seulement) | `app/page.py` | Champs `colonnes`, `cesure`, `eviter_lignes_seules` de `MiseEnPage` ; groupe « Sortie ODT seulement » de `DialogueMiseEnPage` ; `COLONNES_MAX` |
| SORTIE | Anciens `.msb` sans réglages ODT | `app/projet.py` | `AJOUTS_ODT` : valeurs de départ si absents ; `dict_en_page` refuse colonnes hors 1..3 |
| FORME | Marges trop grandes refusées | `app/page.py` | `imprimante` : zone imprimable vide → erreur (aperçu et PDF) |
| SORTIE | Fichier de projet `.msb` | `app/projet.py` | `enregistrer`, `ouvrir`, `decrire_document`, `restaurer_document`, `ErreurProjet` ; archive : `texte.txt` + `order.json` (octet par octet) + `reglages.json` |
| FENETRE | Fichier → « Enregistrer » / « Ouvrir » (.msb) | `app/fenetre.py` | `enregistrer_projet`, `ouvrir_projet`, `charger_projet` (essai sur une copie, rien ne change si erreur) ; `remplir` met le texte ; `chemin_projet` = nom proposé (le .msb en cours, sinon nom du fichier de Marie en .msb) |
| SORTIE | Tests `.msb` | `tests/test_projet.py` | Aller-retour identique, fichiers abîmés refusés |
| SUIVI | Idées à venir et ordre des chantiers | `TODO.md` | Sections « Idées à venir » et « Ordre conseillé » |
| FENETRE | Fichier → « Annuler le travail » | `app/fenetre.py` | `annuler_travail`, remet tout à zéro, rien n'est sauvegardé |
| FENETRE | Dossier du code | `app/` | Code de l'application |
| FORME | Groupe Police (données) | `app/forme.py` | `FormePolice`, `format_partiel`, `format_qt`, `lire_forme` |
| FORME | Groupe Paragraphe (données) | `app/forme.py` | `FormeParagraphe`, `format_paragraphe_partiel`, `format_paragraphe`, `lire_paragraphe` |
| FENETRE | Champs numériques (virgule, flèches) | `app/champs.py` | `ChampEntier`, `ChampDecimal` |
| FORME | Rôles du bloc (réglages de départ) | `app/roles.py` | `ROLES`, `format_bloc_role`, `format_texte_role`, `lire_role` |
| FORME | Mise en page (format, orientation, marges) | `app/page.py` | `MiseEnPage`, `DialogueMiseEnPage`, `mise_en_page_qt` |
| FORME | Aperçu des vraies pages | `app/page.py` | `preparer_apercu` (grand, agrandissable), `montrer_apercu`, `imprimer` (dessine page par page, sans marges ni numéros ajoutés par Qt) |
| FORME | Marges en miroir (livre) | `app/page.py` | Champ `miroir` de `MiseEnPage`, `decalage_miroir_cm` ; aperçu en vis-à-vis si miroir ; `marge_cote_qt` (Qt reçoit la plus petite marge des deux côtés, sinon lettres grisées à l'aperçu sur les pages paires) |
| FORME | Taille de la zone de texte | `app/page.py` | `zone_texte_cm`, `taille_page_doc` (vraies marges ; aperçu, PDF, ODT) |
| FORME | Table des matières | `app/sommaire.py` | `ajouter_sommaire`, `entrees`, `page_du_bloc` ; faite sur une copie, seulement à l'aperçu, recalculée à chaque fois |
| FORME | Réglage table des matières | `app/page.py` | Champs `sommaire` (aucun / debut / apres_premiere) et `sommaire_titres_seuls` de `MiseEnPage` ; groupe « Table des matières » dans `DialogueMiseEnPage` |
| FORME | Découpe des pages à l'aperçu | `app/page.py` | `imprimer` : zone de chaque page réduite de 1 px (évite le texte caché en double) |
| FORME | Tests Table des matières | `tests/test_sommaire.py` | Sans écran, exemple inventé |
| FORME | Modèles (roman, CV, lettre, poème, journal) | `app/modeles.py` | `MODELES`, `appliquer_modele` (page + paragraphes de rôle Paragraphe + nouvelle page des Titres/Dates) ; aussi un réglage à l'intérieur d'un profil |
| FORME | Format → « Modèle » | `app/fenetre.py` | `menu_modele`, `actions_modele`, `appliquer_modele` |
| FORME | Tests Modèles | `tests/test_modeles.py` | Sans écran, exemple inventé |
| FORME | Page 1 vide (couverture) | `app/fenetre.py` | « Nouvelle page » sur le 1er paragraphe : voulu, gardé à l'aperçu |
| FORME | En-tête, pied de page, numéros | `app/page.py` | Champs de `MiseEnPage`, `elements_de_page`, `texte_numero` ; réglés dans `DialogueMiseEnPage` |
| FORME | Saut de page (« Nouvelle page ») | `app/forme.py` / `app/fenetre.py` | champ `nouvelle_page` ; marque pointillée dans `ZoneTexte` |
| FORME | Annuler / Rétablir (historique) | `app/historique.py` | `Historique` (100 pas), `etat`, `remettre` ; mise en forme + mise en page, jamais le texte |
| FORME | Édition → ↶ Annuler / ↷ Rétablir | `app/fenetre.py` | `annuler`, `retablir`, `retenir`, `vider_historique` ; Ctrl+Z, Ctrl+Y, Ctrl+Maj+Z |
| FORME | Multisélection avec Ctrl (morceaux) | `app/multiselection.py` | `Morceaux` (`ajouter`, `retirer_a`, `vider`, `curseurs`), `blocs_des_curseurs`, `surlignages` (affichage seulement) |
| FORME | Souris / clavier de la multisélection | `app/fenetre.py` | `ZoneTexte` : `mousePressEvent`, `mouseReleaseEvent`, `keyPressEvent` (Échap), `garder_selection`, `vider_morceaux` |
| FORME | Où appliquer un outil | `app/fenetre.py` | `cibles` : morceaux choisis (+ sélection en cours), sinon sélection ou curseur ; un seul pas d'historique |
| FORME | Styles en cascade (police + taille sous un Titre) | `app/cascade.py` | `regler`, `enlever`, `heriter`, `cascader` (police et taille hors cascade : celles du profil actif), `lire_cascade`, `titres`, `DialogueCascade`, `ErreurCascade` ; gardé dans les paragraphes (propriétés Qt) donc dans le .msb et l'historique |
| FORME | Format → « Cascade » | `app/fenetre.py` | `regler_cascade`, `titres_vises` (Ctrl : Titres choisis, sinon tous) ; `appliquer_role` relance `cascader` |
| FORME | Mode CSS (document <-> CSS) | `app/css.py` | `vers_css`, `lire_css`, `page_depuis_css`, `appliquer`, `ErreurCss`, `PROPRIETES` (CSS -> réglages ; `--lignes-avant`, `--lignes-apres`, `--position`), `FORMATS_CSS`, `POSITIONS_CSS`, `polices_permises` |
| FORME | Panneau « Mode CSS » | `app/css.py` / `app/fenetre.py` | `PanneauCss` (éditeur, Appliquer, Relire, message) ; Affichage → « Mode CSS » : `action_css`, `basculer_css`, `relire_css`, `maj_css` (appelé par `retenir` et `remettre_etat`), `appliquer_css` |
| FORME | Tests mode CSS | `tests/test_css.py` | Sans écran, exemple inventé |
| FORME | Profils utilisateur (données, fichier) | `app/profils.py` | `Profil`, `roles_depart`, `remplir_avec_modele`, `verifier_nom`, `verifier_roles`, `profil_en_dict` / `dict_en_profil`, `lire_profils` / `ecrire_profils`, `fichier_profils` (`profils.json` dans le dossier de l'app, hors dépôt), `ErreurProfil` |
| FORME | Profil -> document, document -> profil | `app/profils.py` | `appliquer_profil` (rôles, page, sauts du modèle, cascade), `profil_du_travail` |
| FORME | Fenêtres « Profils » et « Profil » | `app/profils.py` | `DialogueProfils` (liste, boutons), `DialogueProfil` (onglets Texte et rôles, Page, Modèle, Habitudes) |
| FORME | Profils dans la fenêtre | `app/fenetre.py` | `Fenetre(chemin_profils)` (None = rien d'écrit, pour les tests) ; `gerer_profils`, `choisir_profil_actif`, `garder_profils`, `appliquer_profil_actif`, `profil_actif`, `reglages_roles`, `texte_defaut`, `dossier_entree`, `habitudes_sortie`, `sortie_preferee` (Ctrl+E), `maj_profils` ; info « Profil : … » |
| FORME | Réglages d'un rôle venant d'un profil | `app/roles.py` | `format_bloc_role(cle, reglages)`, `format_texte_role(cle, police, reglages)` |
| FORME | Nouvelle page des Titres / Dates d'un modèle | `app/modeles.py` | `appliquer_sauts` (utilisé aussi par les profils) |
| FORME | Tests profils | `tests/test_profils.py` | Sans écran, exemple inventé, fichier de profils provisoire |
| FORME | Tests cascade | `tests/test_cascade.py` | Sans écran, exemple inventé |
| FORME | Lignes vides et position sur la page | `app/position.py` | `preparer` (copie : lignes -> espaces, groupes seuls sur leur page, haut / centre / bas ; `espaceur` : Qt ignore l'espace avant du 1er paragraphe), `groupes`, `hauteur_ligne`, `marques`, `format_retrait_cote`, `lire_retraits` |
| FORME | Champs lignes vides / position | `app/forme.py` | `lignes_avant`, `lignes_apres`, `position` de `FormeParagraphe` (ajoutés en fin de `CHAMPS_PARAGRAPHE`) ; `POSITIONS`, `LIGNES_MAX`, `RETRAIT_COTE_MAX` ; `garder_placement` (rôle / profil gardent saut, lignes, position) |
| FORME | Barre « Placement » et Format → « Position sur la page » | `app/fenetre.py` | `creer_barre_placement` (`choix_retrait_gauche`, `choix_retrait_droite`, `choix_lignes_avant`, `choix_lignes_apres`, `choix_position`), `changer_retrait_cote`, `menu_position`, `actions_position` ; marques grises dans `ZoneTexte.paintEvent` |
| FORME | Lignes vides / position dans l'aperçu, le PDF, l'ODT | `app/page.py` / `app/odt.py` | `imprimer` et `_contenu` appellent `preparer` |
| FORME | Tests lignes vides et position | `tests/test_position.py` | Sans écran, exemple inventé |
| FORME | Liste sur des paragraphes séparés | `app/forme.py` | `mettre_blocs_en_liste` |
| FORME | Tests multisélection | `tests/test_multiselection.py` | Sans écran, exemple inventé |
| FORME | Tests Annuler / Rétablir | `tests/test_historique.py` | Sans écran, exemple inventé |
| FORME | Tests Page | `tests/test_page.py` | Sans écran |
| FORME | Liste « Rôle » | `app/fenetre.py` | `choix_role`, `appliquer_role` |
| FORME | Listes (puces, numéros) | `app/forme.py` / `app/fenetre.py` | `mettre_en_liste`, `retirer_liste`, `style_liste` ; boutons `actions_liste`, `changer_liste` |
| FORME | Barre d'outils Paragraphe | `app/fenetre.py` | `creer_barre_paragraphe`, `changer_paragraphe` |
| FORME | Barre d'outils Police | `app/fenetre.py` | `creer_barre_police`, `changer` (sélection ou paragraphe), `montrer_forme` |
| FORME | Où est stockée la mise en forme | `app/fenetre.py` | Dans le document affiché (`self.zone`), caractère par caractère |
| FORME | Tests Police, Paragraphe et Rôle | `tests/test_forme.py` | Sans écran |
| FORME | Liste de la mise en forme | `TODO.md` | Section « Mise en forme » |
| SUIVI | Licence (PolyForm Noncommercial 1.0.0) | `LICENSE` | Texte officiel, non modifié |
| SUIVI | Présentation du projet | `README.md` | But, lancement, licence |
| SUIVI | Branche principale | `main` | Protégée : changements par pull request seulement |
| SUIVI | Dépendances | `requirements.txt` | PySide6 |
| EXE | Point de départ de l'exécutable | `lancer.py` | Appelle `main` de `app/fenetre.py` ; exe : `dist\Finalisation Marie.exe` (PyInstaller, un seul fichier, commande dans le README) |
| EXE | Test du point de départ | `tests/test_lancer.py` | `lancer.main` est bien `app.fenetre.main` |
| ECART | Tests (exemples inventés) | `tests/test_lecture.py` | `py -m unittest discover -s tests` |

## FINAL — format des fichiers (Marie version 546082b)

### Fichiers
- FINAL : deux fichiers par texte, `texte.txt` et `order.json`.
- FINAL : téléchargés sous `<nom>_FINAL.txt` et `<nom>_FINAL_order.json`.
- FINAL : toujours réécrits en entier. Encodage UTF-8 non contrôlé. Fins de ligne Linux.

### texte.txt
- FINAL : 1re ligne `contenue`.
- FINAL : chaque bloc = ligne `[S0001]`, puis son texte. Une ligne vide entre deux blocs.
- FINAL : un bloc = un paragraphe. Retours à la ligne internes gardés (poème). Pas de titre.
- FINAL ⚠ : l'ordre du fichier n'est PAS l'ordre de lecture. Un ajout va à la fin.
- FINAL ⚠ : un bloc supprimé reste, son texte devient `deleted`.

### order.json
- FINAL ⚠ : pas du JSON pur. 1re ligne `order`, JSON à partir de la 2e.
- FINAL ⚠ : le JSON peut tenir sur plusieurs lignes. Lire tout ce qui suit `order`.
- FINAL : contient `next_sn` (prochain numéro libre) et `blocks`.
- FINAL : chaque bloc a `id`, `position`, `status` (`active` ou `deleted`).
- FINAL : blocs actifs en positions 1 à N, sans trou. Supprimés ensuite.
- FINAL : un numéro n'est jamais réutilisé. Numéro = `S` + 4 chiffres (max 9 999).

### Règles pour l'application
- FINAL ⚠ : se fier à `status`, jamais au mot `deleted` (un vrai paragraphe peut le contenir).
- FINAL : vérifier `contenue` et `order`, mêmes numéros des deux côtés, sans doublon, positions 1 à N.

### Exemple (inventé)
texte.txt :
```
contenue
[S0001]
Chapitre un

[S0002]
deleted

[S0003]
Fin.

[S0004]
Il pleuvait depuis l'aube.
```
order.json :
```
order
{"next_sn": "S0005", "blocks": [
 {"id": "S0001", "position": 1, "status": "active"},
 {"id": "S0004", "position": 2, "status": "active"},
 {"id": "S0003", "position": 3, "status": "active"},
 {"id": "S0002", "position": 4, "status": "deleted"}]}
```
Ordre de lecture : Chapitre un / Il pleuvait depuis l'aube. / Fin.

# TODO

## En cours
- [x] 7. Modèles : testé et fusionné.
- [x] Sortie décidée : PDF + ODT + fichier de projet `.msb` (voir « Sortie »).
- [x] 1. Fichier `.msb` : boutons « Enregistrer » / « Ouvrir » (`app/projet.py`). Fusionné.
- [x] 2. Annuler / Rétablir (`app/historique.py`). Testé chez l'utilisateur.
- [x] 3. Multisélection avec Ctrl (`app/multiselection.py`). Testé chez l'utilisateur.
- [x] 4. Styles en cascade (`app/cascade.py`, bouton « Cascade »). Testé chez l'utilisateur.
- [x] 5. Sortie PDF (`app/pdf.py`, bouton « PDF »). Testé chez l'utilisateur.
- [x] 6. Sortie ODT (`app/odt.py`, bouton « ODT »), avec colonnes, césure, lignes seules. Testé chez l'utilisateur.
- [x] Ranger les boutons : barre de menus (Fichier, Édition, Format, Affichage, Aide) + petite barre d'icônes ; Ctrl+O, Ctrl+S, Ctrl+Q ; Ctrl+C / Ctrl+A intacts ; infos Entrée / Sortie / Page sur une seule ligne ; À propos avec l'auteur (law379) et la licence. Testé chez l'utilisateur.
- [x] 7. Mode CSS (`app/css.py`, Affichage → « Mode CSS »). Testé chez l'utilisateur.
- [x] 8. Profils utilisateur (`app/profils.py`, Fichier → « Profils… »). Testé chez l'utilisateur.
- [x] 9. Exécutable Windows : un seul fichier `Finalisation Marie.exe` (PyInstaller, `lancer.py`, commande dans le README). Testé chez l'utilisateur.
- [ ] 10. Lignes vides et position sur la page (`app/position.py`, barre « Placement », Format → « Position sur la page ») : lignes vides avant / après, position haut / centre / bas, retrait gauche / droite. Aperçu, PDF, ODT, `.msb`, CSS. À tester chez l'utilisateur.

## Ordre conseillé
1. Fichier `.msb` : on ne perd plus le travail. C'est la base du reste.
2. Annuler / Rétablir : fait (`app/historique.py`).
3. Multisélection avec Ctrl : fait (`app/multiselection.py`).
4. Styles en cascade : fait (`app/cascade.py`).
5. Sortie PDF : fait (`app/pdf.py`).
6. Sortie ODT, avec colonnes, césure, lignes seules : fait (`app/odt.py`).
7. Mode CSS : fait (`app/css.py`).

## Sortie (mot-clé `SORTIE`)
- [x] PDF : bouton « PDF », même rendu que l'« Aperçu ».
- [x] ODT (LibreOffice) : bouton « ODT ». Pas de .docx.
- [x] Fichier de projet `.msb` : garde le texte de Marie intact et tous les réglages, pour rouvrir le travail plus tard.
- [x] Rattachés à la sortie : colonnes, césure, lignes seules en haut ou en bas de page (ODT seulement, réglés dans « Mise en page »).

## Idées à venir
- [x] Multisélection avec Ctrl : choisir plusieurs morceaux (mot, phrase, bloc) et leur donner le même réglage d'un coup (ex. tous les titres).
- [x] Styles en cascade : tout le texte sous un Titre prend la police et la taille réglées par l'utilisateur.
- [x] Mode CSS, à activer ou désactiver, pour régler la mise en forme.

## À faire
- [x] Réglages des rôles personnalisables par l'utilisateur → fait avec les profils (chantier 8).
  - Un rôle donné plus tard prend le réglage du profil actif.
  - Reste : sans profil actif, un rôle donné plus tard prend le réglage de départ, pas celui écrit dans le CSS.
- [x] Menu « Aide » / « À propos » : à quoi sert l'app, le texte n'est pas modifiable.
- [ ] Demander ce que doit contenir la sortie (rien n'est écrit pour l'instant).

## Étape 1 — lecture et contrôle (format : `LEXIQUE.md` → `FINAL`)
- [x] Fenêtre PySide6.
- [x] Bouton d'entrée : choisir `<nom>_FINAL.txt` et `<nom>_FINAL_order.json`.
- [x] Bouton de sortie : choisir le dossier.
- [x] Vérifier la 1re ligne `contenue` du .txt.
- [x] Vérifier la 1re ligne `order` du .json, puis lire le JSON.
- [x] Lire les blocs `[S0001]` du .txt (UTF-8, fins de ligne Linux).
- [x] Vérifier : mêmes numéros dans les deux fichiers, sans doublon.
- [x] Vérifier : positions des blocs actifs de 1 à N, sans trou.
- [x] Ignorer les blocs supprimés selon `status`, jamais selon le mot `deleted`.
- [x] Afficher le texte dans l'ordre de `position`.
- [x] Signaler clairement chaque écart. Ne rien réparer.

## Mise en forme (mot-clé `FORME`)

### Groupes d'outils (ordre de travail)
- [x] 1. Police : police, taille, gras, italique, souligné, barré (`app/forme.py`).
- [x] 2. Paragraphe : alignement, interligne, espace avant/après, retrait de 1re ligne (`app/forme.py`).
- [x] 3. Rôle du bloc : titre, sous-titre, paragraphe, citation, date, signature (`app/roles.py`).
- [x] 4. Page : format, orientation, marges, sauts de page, aperçu (`app/page.py`).
- [x] 5. En-tête et pied de page : numéros, en-tête, pied (`app/page.py`).
- [x] 6. Mise en page avancée, en 3 étapes :
  - [x] 6a. Listes : puces et numéros (`app/forme.py`).
  - [x] 6b. Marges en miroir (livre) (`app/page.py`).
  - [x] 6c. Table des matières (rôles Titre et Sous-titre) (`app/sommaire.py`).
  - Fait dans la sortie ODT (Qt ne sait pas le faire à l'écran ni en PDF) : colonnes, césure, lignes seules en haut ou en bas de page.
- [x] 7. Modèles : roman, CV, lettre, poème, journal (`app/modeles.py`, liste « Modèle »).
  - Hors modèles (ajouterait du texte) : séparateur de scène, page de titre écrite.

### Commun à tous les documents
- [x] Rôle de chaque bloc : titre, sous-titre, paragraphe, citation, date, signature…
- [x] Format de page : A4, A5, livre ; portrait ou paysage.
- [x] Marges.
- [x] Police et taille (texte et titres).
- [x] Gras, italique, souligné, barré sur un bloc entier.
- [x] Alignement : gauche, centré, droite, justifié.
- [x] Interligne, espace avant et après un paragraphe.
- [x] Retrait de première ligne.
- [x] Sauts de page.
- [x] Numéros de page, en-tête, pied de page.
- [x] Coupure des mots en fin de ligne (césure) : oui ou non. → ODT seulement.
- [x] Pas de ligne seule en haut ou en bas de page. → ODT seulement.
- [x] Modèles prêts à l'emploi par type de document.
- [x] Format du fichier de sortie : PDF + ODT + `.msb` (voir « Sortie »).

### Roman
- [ ] Page de titre.
- [x] Chaque chapitre (rôle Titre) sur une nouvelle page.
- [x] Texte justifié, retrait de 1re ligne, pas d'espace entre paragraphes.
- [ ] Séparateur de scène (ex. ***).
- [x] Marges en miroir (pages gauche et droite).
- [x] Table des matières.

### CV
- [ ] Une ou deux pages maximum.
- [ ] Nom et contacts en haut.
- [ ] Sections avec titres (expérience, formation…).
- [x] Listes à puces.
- [x] Mise en page en une ou deux colonnes. → ODT seulement.

### Lettre
- [ ] Expéditeur en haut à gauche, destinataire à droite.
- [ ] Lieu et date.
- [ ] Objet en gras.
- [ ] Signature en bas à droite.
- [ ] Tenir sur une page.

### Poème
- [ ] Retours à la ligne gardés.
- [x] Aligné à gauche ou centré, jamais justifié.
- [ ] Pas de coupure de mots.
- [ ] Ne pas couper une strophe entre deux pages.

### Journal intime
- [ ] Date en tête de chaque entrée.
- [x] Entrée sur nouvelle page (rôle Date).

### Autres possibles
- [ ] Nouvelle, discours, rapport (page de garde, sommaire).

### À décider
- [ ] Typographie française (espaces avant « ; : ! ? », guillemets « ») : change des caractères, à valider avec l'utilisateur.
- [ ] Liste ouverte : ajouter en cours de route les éléments utiles.

## Fait
- [x] Lignes vides et position sur la page (à tester) : barre « Placement » : retrait gauche / droite (cm, 0 à 10), lignes vides avant / après (0 à 50, aucun caractère ajouté), position (aucune, haut, centre, bas ; aussi Format → « Position sur la page »). Paragraphes qui se suivent avec la même position : ensemble, seuls sur leur page. Marque grise dans le texte. Calcul sur une copie (`preparer`) pour l'aperçu, le PDF et l'ODT ; en-tête, pied, marges intacts. Gardé dans le .msb, l'historique, le CSS (`--lignes-avant`, `--lignes-apres`, `--position`) ; un rôle ou un profil ne l'efface pas (`garder_placement`). Les profils ne retiennent pas ces réglages (propres à chaque texte).
- [x] Corrigé (à tester) : marges en miroir, pages paires : les premières lettres de chaque ligne étaient grisées à l'aperçu (texte dessiné dans la marge de Qt). `marge_cote_qt`.
- [x] Profils utilisateur (« profil » = façon de travailler de l'utilisateur, plus large qu'un modèle). Un profil, sous un nom : texte par défaut et chaque rôle (police, taille, gras…, alignement, interligne, espaces, retrait, marges), page (tous les réglages de « Mise en page »), modèle (aucun, roman, CV, lettre, poème, journal : remplit page et texte, met Titres ou Dates sur nouvelle page), habitudes (dossier d'entrée, dossier de sortie, sortie préférée PDF/ODT avec Ctrl+E, mode CSS ouvert, cascade). Profil actif : appliqué à chaque nouveau texte, retenu à la prochaine ouverture. Fichier → « Profils… » (nouveau, depuis le travail en cours, modifier, copier, renommer, supprimer, rendre actif) et « Profil actif » ; Format → « Appliquer le profil actif » (un pas d'Annuler). Gardés sur le PC (`profils.json`, dossier de l'app), jamais dans le dépôt. Fichier abîmé : message, jamais écrasé.
- [x] Mode CSS : Affichage → « Mode CSS », panneau à droite. Montre les réglages actuels en CSS : une règle par rôle (police, taille, gras, italique, souligné/barré, alignement, interligne, espaces avant/après, retrait, nouvelle page, marges gauche/droite) + `@page` (format, orientation, marges). « Appliquer » : un seul pas d'Annuler, seules les valeurs qui changent. Valeur différente selon les paragraphes : écrite en commentaire « varie ». Menus → le CSS suit ; CSS modifié non appliqué jamais écrasé (message, bouton « Relire »). Erreur : ligne indiquée, curseur dessus, rien n'est appliqué.
- [x] Sortie ODT : bouton « ODT » (LibreOffice). Toute la mise en forme ; Titre / Sous-titre = vrais titres ; table des matières avec numéros calculés par LibreOffice ; page 1 vide gardée (saut sur le 1er paragraphe). « Mise en page » → « Sortie ODT seulement » : colonnes (1 à 3, écart 1 cm), césure (français), éviter les lignes seules (par défaut : 1 colonne, pas de césure, lignes seules évitées). Les anciens .msb s'ouvrent (réglages de départ). Fichier provisoire vérifié, erreur claire sinon.
- [x] Sortie PDF : bouton « PDF ». Même dessin que l'aperçu (toute la mise en forme). Nom proposé : nom du travail en .pdf, dans le dossier de sortie s'il est choisi. Écrit d'abord un fichier provisoire, vérifié, puis mis à la place. Erreur claire sinon (dossier introuvable, fichier ouvert ailleurs, marges trop grandes).
- [x] Styles en cascade : bouton « Cascade » (police + taille). Paragraphes sous un Titre, jusqu'au Titre suivant ; Sous-titre ne coupe pas. Nouveau Titre : prend la cascade du Titre au-dessus (sinon du dessous). Ctrl : seulement les Titres choisis. Un réglage à la main reste. Un seul pas d'Annuler, gardé dans le .msb.
- [x] Multisélection : Ctrl + glisser ajoute un morceau, Ctrl + clic l'enlève, clic simple ou Échap vide. Chaque outil s'applique à tous les morceaux, en un seul pas d'Annuler.
- [x] Annuler / Rétablir la mise en forme (Ctrl+Z / Ctrl+Y ou Ctrl+Maj+Z, boutons ↶ ↷). 100 pas. Remis à zéro : nouveau texte, ouverture d'un .msb, « Annuler le travail ». Jamais le texte.
- [x] Champs numériques : saisie libre (virgule ou point), flèches du clavier ; interligne libre + valeurs rapides.
- [x] Groupe 2 (Paragraphe) : par défaut gauche, interligne 1, avant 0 pt, après 8 pt, retrait 0 cm.
- [x] Police sur une partie seulement (sélection à la souris). Sans sélection : paragraphe entier.
- [x] Groupe 1 (Police) testé chez l'utilisateur : tous les tests OK.
- [x] Étape 1 testée chez l'utilisateur : ordre correct, écarts bien signalés.
- [x] Bouton « Annuler le travail » (`app/fenetre.py`, `annuler_travail`).
- [x] .gitignore
- [x] CLAUDE.md, TODO.md, LEXIQUE.md
- [x] Interface choisie : fenêtre PySide6.
- [x] Format FINAL vérifié (rapport Marie, version 546082b) → `LEXIQUE.md`

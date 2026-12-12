# Finalisation Marie

Application locale qui prend la sortie FINAL de Marie (un assistant d'écriture) et la transforme en texte propre et mis en forme.

- Le texte n'est jamais corrigé : il est seulement remis dans l'ordre et mis en forme.
- Tout écart dans les fichiers est signalé clairement, rien n'est réparé en silence.

## Lancer

```
py -m pip install -r requirements.txt
py -m app.fenetre
```

## Fabriquer l'exécutable Windows (.exe)

Une seule commande, dans le dossier du projet (PyInstaller sert seulement à fabriquer l'exe) :

```
py -m pip install pyinstaller ; py -m PyInstaller --onefile --windowed --name "Finalisation Marie" lancer.py
```

- Résultat : `dist\Finalisation Marie.exe` (dans `dist`, pas dans `build`), un seul fichier, lancé d'un double-clic, sans Python.
- Il démarre en quelques secondes. Il peut être copié n'importe où.
- Les profils restent au même endroit sur le PC, que l'app soit lancée par Python ou par l'exe.
- `build/`, `dist/` et `*.spec` ne vont jamais sur GitHub.

## Menus

- **Fichier** : Entrée (fichiers de Marie), Ouvrir (Ctrl+O), Enregistrer (Ctrl+S), Dossier de sortie, Écrire en PDF, Écrire en ODT, Écrire (sortie préférée, Ctrl+E), Profils, Profil actif, Annuler le travail, Quitter (Ctrl+Q).
- **Édition** : ↶ Annuler (Ctrl+Z), ↷ Rétablir (Ctrl+Y).
- **Format** : Mise en page, Modèle, Position sur la page, Cascade, Appliquer le profil actif.
- **Affichage** : Aperçu, Mode CSS.
- **Aide** : À propos (auteur law379, licence).
- Petite barre d'icônes sous les menus : Entrée, Ouvrir, Enregistrer, ↶, ↷, Aperçu, PDF, ODT.
- Entrée, Sortie, Page et Profil s'affichent sur une seule ligne, qui passe à la ligne sur un petit écran.
- Ctrl+C (copier) et Ctrl+A (tout sélectionner) marchent dans le texte. Le texte de Marie ne peut pas être modifié.

## Profils

- Un profil garde votre façon de travailler, sous un nom (ex. « Mon roman », « Mes lettres ») :
  - le texte par défaut et chaque rôle (Titre, Sous-titre, Citation, Date, Signature) : police, taille, gras, italique, souligné, barré, alignement, interligne, espaces, retrait, marges ;
  - la page : tous les réglages de « Mise en page » ;
  - un modèle (aucun, roman, CV, lettre, poème, journal) : il remplit la page et le texte, puis tout reste modifiable ;
  - des habitudes : dossier d'entrée, dossier de sortie, sortie préférée (PDF ou ODT, avec Ctrl+E), mode CSS ouvert, cascade sous les Titres.
- Fichier → « Profils… » : nouveau, depuis le travail en cours, modifier, copier, renommer, supprimer, rendre actif.
- Le profil actif s'applique tout seul à chaque nouveau texte. Un rôle donné ensuite prend ses réglages. L'app s'en souvient à la prochaine ouverture.
- Format → « Appliquer le profil actif » : met ses réglages sur le travail affiché (un seul Ctrl+Z pour revenir).
- Les profils sont gardés sur votre PC (fichier `profils.json` dans le dossier de l'application). Un fichier abîmé est signalé et jamais écrasé.

## Mode CSS

- Affichage → « Mode CSS » : un panneau s'ouvre à droite avec les réglages actuels écrits en CSS.
- Une règle par rôle (`titre`, `sous_titre`, `paragraphe`, `citation`, `date`, `signature`) et `@page`.
- Propriétés : `font-family`, `font-size` (pt), `font-weight`, `font-style`, `text-decoration`, `text-align`, `line-height`, `margin-top` / `margin-bottom` (pt), `text-indent` / `margin-left` / `margin-right` (cm), `break-before`, `--lignes-avant` / `--lignes-apres` (nombre entier), `--position` (`none`, `top`, `center`, `bottom`). `@page` : `size` (A4, A5, letter, 13cm 20cm ; portrait ou landscape), `margin` (cm).
- « Appliquer » : change tous les paragraphes du rôle, en un seul pas d'Annuler. Une erreur indique sa ligne et rien n'est appliqué.
- Un réglage fait avec les menus apparaît aussitôt dans le CSS. « Relire » remet le CSS des réglages actuels.
- Exemple :

```
titre { font-family: Georgia; font-size: 22pt; text-align: center; }
@page { size: A5 portrait; margin: 2cm; }
```

## Lignes vides et position sur la page

- Barre « Placement » (sous la barre Paragraphe) :
  - Retrait du paragraphe, gauche et droite (cm) : décale tout le paragraphe à l'horizontale.
  - Lignes vides avant / après : espace réservé, en lignes de ce paragraphe. Aucun caractère n'est ajouté au texte de Marie.
  - Position sur la page : aucune, en haut, au centre, en bas.
- Position : le paragraphe va seul sur sa page. Plusieurs paragraphes qui se suivent avec la même position restent ensemble (ex. titre + sous-titre au centre). Gauche / centre / droite : l'alignement.
- Aussi dans Format → « Position sur la page ».
- Dans le texte, une petite marque grise le rappelle (ex. « Au centre de la page », « 3 lignes vides avant ») ; l'espace réel se voit à l'aperçu.
- Tout reste dans les marges : en-tête, pied de page et numéros ne bougent pas. Un groupe plus haut qu'une page commence en haut.
- Pris en compte : aperçu, PDF, ODT, `.msb`, Annuler / Rétablir, mode CSS. Un rôle ou un profil appliqué ensuite ne les efface pas.

## Sauvegarder le travail

- « Enregistrer » : crée un fichier `.msb` (texte de Marie intact + tous les réglages).
- « Ouvrir » : reprend le travail exactement où il en était. Un fichier abîmé est refusé avec un message clair.

## Annuler / Rétablir

- « ↶ Annuler » (Ctrl+Z) et « ↷ Rétablir » (Ctrl+Y) : la mise en forme et la mise en page seulement. Le texte n'est jamais touché.
- L'historique repart de zéro à chaque nouveau texte, à l'ouverture d'un `.msb` et avec « Annuler le travail ».

## Multisélection

- Ctrl + glisser la souris : ajoute un morceau (mot, phrase, paragraphe). Les morceaux restent surlignés.
- Ctrl + clic sur un morceau choisi : l'enlève.
- Clic simple ou Échap : tout désélectionner.
- Chaque outil (police, paragraphe, rôle, listes) s'applique à tous les morceaux d'un coup. Un seul Ctrl+Z annule le tout.

## Styles en cascade

- Format → « Cascade » : choisir une police et une taille pour le texte sous les Titres.
- Chaque paragraphe (rôle Paragraphe) sous un Titre les prend, jusqu'au Titre suivant. Gras, italique, souligné restent.
- Un nouveau Titre suit tout seul. Avec Ctrl : seulement sous les Titres choisis.
- « Enlever la cascade » remet la police et la taille par défaut.

## Sortie PDF

- Fichier → « Écrire en PDF » (ou icône « PDF ») : écrit le document tel qu'il apparaît dans l'« Aperçu » (police, paragraphes, rôles, page, en-tête et pied, numéros, listes, miroir, table des matières, modèles, cascade).
- Nom proposé : nom du travail en `.pdf`, dans le dossier de sortie s'il est choisi.
- Le texte de Marie n'est jamais modifié. Une erreur d'écriture est affichée clairement.

## Sortie ODT (LibreOffice)

- Fichier → « Écrire en ODT » (ou icône « ODT ») : écrit un fichier `.odt` pour LibreOffice, avec toute la mise en forme (comme le PDF). Titre et Sous-titre deviennent de vrais titres LibreOffice.
- En plus, dans « Mise en page » (ODT seulement) : colonnes (1 à 3), césure, éviter les lignes seules en haut ou en bas de page.
- Table des matières : les numéros de page sont calculés par LibreOffice.
- Le texte de Marie n'est jamais modifié. Une erreur d'écriture est affichée clairement.

## Licence

PolyForm Noncommercial 1.0.0 (voir `LICENSE`).

- Usage personnel et non commercial : libre.
- Usage commercial : interdit sans une licence accordée par écrit par l'auteur (law379).

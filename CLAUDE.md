# CLAUDE.md — règles de travail

## Vocabulaire
- « le TODO » = `TODO.md`
- « les règles » = `CLAUDE.md`
- « le lexique » = `LEXIQUE.md`

## Début de chaque session (ordre fixe)
1. Lire `TODO.md` → section « En cours ».
2. Chercher le mot-clé du travail dans `LEXIQUE.md` (ex. `ENTREE`, `ORDRE`, `ECART`).
3. Ouvrir seulement les fichiers indiqués. Ne pas parcourir tout le projet.

## Fin de chaque travail (obligatoire)
1. `TODO.md` : cocher ce qui est fini, noter la suite.
2. `LEXIQUE.md` : ajouter ou corriger les lignes des éléments créés, déplacés ou renommés.
3. Avant de donner la commande de fusion ou de pull : vérifier que tous les fichiers concernés sont à jour dans la pull request (`TODO.md`, `LEXIQUE.md`, `CLAUDE.md`, `README.md`, `requirements.txt`, tests). Le dire à l'utilisateur en une ligne.
4. Pull request : donner d'abord SEULEMENT la commande de test. La commande de fusion vient après la validation du test par l'utilisateur ET après une nouvelle vérification des fichiers de support (point 3).

## Fils de discussion
- Chaque travail (étape, groupe) se fait dans un nouveau fil. Ne pas laisser traîner un long fil : cela coûte beaucoup de tokens pour rien.
- Un nouveau fil repart de `CLAUDE.md`, `TODO.md` et `LEXIQUE.md` sur `main`.

## Communication
- Répondre en français.
- Messages très courts, langage simple.
- Une étape à la fois. Attendre la réponse avant la suite.

## Accord
- Rien créer ni modifier sans accord explicite.
- Annoncer ce qui va être ajouté avant de l'ajouter.
- Reprendre les noms donnés par l'utilisateur. Ne pas en inventer.

## Erreurs
- Aucun repli silencieux. Une erreur reste visible et claire.
- Le texte de Marie n'est jamais corrigé. Seulement ordonné et mis en forme.
- Format FINAL : voir `LEXIQUE.md`, mot-clé `FINAL`. Ne pas le deviner.

## Rangement
- Ranger les fichiers dans un dossier quand c'est logique (code : `app/`, tests : `tests/`).
- Dire à l'utilisateur où chaque nouveau fichier est rangé.

## Interface
- Champs numériques (taille, espaces, retrait, interligne, et les prochains) : saisie libre avec virgule ou point, flèches haut / bas du clavier et boutons pour monter ou descendre. Une valeur tapée s'applique avec Entrée ou en quittant le champ. Utiliser `ChampEntier` / `ChampDecimal` (`app/champs.py`).
- Valeurs courantes proposées dans un menu, mais toute valeur permise.

## Commandes
- Toujours dans un bloc de code (avec le bouton copier), sur une seule ligne.
- Jamais une commande à taper dans une phrase, même pour un rappel : elle est presque invisible.
- Donner le résultat attendu.
- Windows PowerShell 5 : jamais `&&`. Enchaîner avec `;`.

## Dépôt public
- Branche principale : `main`. Elle est protégée : pas d'envoi direct, pas de suppression ni de réécriture.
- Tout changement passe par une branche de travail, puis une pull request vers `main`.
- L'utilisateur relit et fusionne la pull request lui-même (il est administrateur).
- Pour chaque pull request, une fois le test validé (voir « Fin de chaque travail », point 4), lui donner la commande de fusion avec le bon numéro : `git switch main ; gh pr merge N --merge --admin ; git pull`.
- Après la fusion, récupérer chez l'utilisateur : `git pull` (son `main` suit `origin/main`).
- Aucun mot de passe, chemin local, base de données, info sensible ni nom de personne.
- Le dossier `exemple/` reste hors du dépôt (`.gitignore`).

## Portée
- Faire seulement l'étape en cours. Ne pas anticiper la mise en forme ni les mods.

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

## Commandes
- Toujours dans un bloc de code (avec le bouton copier), sur une seule ligne.
- Jamais une commande à taper dans une phrase, même pour un rappel : elle est presque invisible.
- Donner le résultat attendu.
- Windows PowerShell 5 : jamais `&&`. Enchaîner avec `;`.

## Dépôt public
- Branche principale : `main`. Elle est protégée : pas d'envoi direct, pas de suppression ni de réécriture.
- Tout changement passe par une branche de travail, puis une pull request vers `main`.
- L'utilisateur relit et fusionne la pull request lui-même (il est administrateur).
- Après la fusion, récupérer chez l'utilisateur : `git pull` (son `main` suit `origin/main`).
- Aucun mot de passe, chemin local, base de données, info sensible ni nom de personne.
- Le dossier `exemple/` reste hors du dépôt (`.gitignore`).

## Portée
- Faire seulement l'étape en cours. Ne pas anticiper la mise en forme ni les mods.

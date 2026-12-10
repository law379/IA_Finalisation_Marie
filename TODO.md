# TODO

## En cours
- [ ] Tester le bouton « Annuler le travail » chez l'utilisateur.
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

## Plus tard (ne pas commencer)
- [ ] Mise en forme : police, titres, italique, sauts de page.
- [ ] Mods.

## Fait
- [x] Étape 1 testée chez l'utilisateur : ordre correct, écarts bien signalés.
- [x] Bouton « Annuler le travail » (`app/fenetre.py`, `annuler_travail`).
- [x] .gitignore
- [x] CLAUDE.md, TODO.md, LEXIQUE.md
- [x] Interface choisie : fenêtre PySide6.
- [x] Format FINAL vérifié (rapport Marie, version 546082b) → `LEXIQUE.md`

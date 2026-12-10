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
| MOD | Mods (plus tard) |
| SUIVI | Fichiers de suivi du projet |

## Emplacements
| Mot-clé | Élément | Fichier | Note |
|---|---|---|---|
| SUIVI | Règles de travail | `CLAUDE.md` | Lire en premier |
| SUIVI | Tâches | `TODO.md` | Section « En cours » |
| SUIVI | Index | `LEXIQUE.md` | Ce fichier |
| SUIVI | Fichiers ignorés | `.gitignore` | `exemple/` exclu |

## Formats d'entrée (confirmés)
| Mot-clé | Fichier | Format |
|---|---|---|
| ENTREE | texte .txt | 1re ligne `contenue`, puis `[S0001]` seul sur sa ligne, puis le paragraphe |
| ENTREE | order.json | 1re ligne `order` (pas du JSON pur), puis `{"next_sn":"S0002","blocks":[{"id":"S0001","position":1,"status":"active"}]}` |

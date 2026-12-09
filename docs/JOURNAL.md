# Journal de contribution

Les travaux ci-dessous correspondent à l'historique des commits du dépôt. Chaque membre pousse sous son propre
compte : Davide Cipolla apparaît sous `dav-cip` et `Dav-253` (même personne, deux configurations Git), German Viter
sous `GermanViter` et `gviter` (compte GitHub utilisé pour fusionner des pull requests).

| Membre | Période | Travaux principaux réalisés |
|---|---|---|
| Davide Cipolla (`dav-cip`, `Dav-253`) | 18 nov. | Création du dépôt (commit initial), relecture du README |
| | 25 nov. | Mise à jour du README |
| | 30 nov. au 3 déc. | Réorganisation du dépôt (`src`, `tools`, `tests`, `docs`) ; nettoyage du code (`_new_game()`, paramètre inutilisé, print de debug) ; fusion des deux README en un seul en français ; corrections de la documentation (écran 2,8", 24 DEL) ; rétroéclairage de l'écran sur D6 ; mise à jour des broches, du README et du schéma de câblage (`wiring.png`, `wiring.drawio`) |
| | 4 déc. | Roulette à 24 cases (0, 00, 1 à 22) : roue colorée sur l'anneau, bille synchronisée entre l'écran et l'anneau, animation du résultat ; documentation de la roue |
| | 8 déc. | Nettoyage du code (constante `ENV_MIN_FACTOR`), section « Utilisation de l'IA », `docs/DEMO.md` |
| | 9 déc. | Lisibilité du code (issue #17) : docstrings en français ; découpage de `App.enter`, `App._do_bet` et `Ring.update` ; texte centré regroupé (`_centered_text`) ; `PresenceSensor.present` ; noms clairs ; constantes `BTN_*` / `EV_*` et positions de l'écran nommées ; `docs/ARCHITECTURE.md` |
| German Viter (`GermanViter`, `gviter`) | 18 nov. | README initial (aperçu, matériel, branchements, alimentation, sécurité, installation, erreurs, limites, sources), schéma de câblage (draw.io et PNG), modèles d'issues GitHub |
| | 25 nov. | Première version complète du code : configuration des broches, règles de la roulette et tests, boutons (anti-rebond, appui long), capteurs (lumière filtrée, PIR) et script de calibration, anneau WS2812B et DEL d'état, buzzer non bloquant, gestion des pannes, pilote ILI9341 et interface, machine à états (`main.py`), faux modules et test de fumée ; documents du livrable et de la maquette ; corrections (SPIN au réveil, GAME OVER et veille, identifiant ILI9341, 24 DEL) |
| | 2 et 7 déc. | Revue et fusion des pull requests #7 et #13 |
| | 9 déc. | Lisibilité du code (issue #17, suite) : constantes `ROW_*` et `MSG_*`, docstrings des `__init__`, mise à jour de `docs/ARCHITECTURE.md`, du README et du journal, pull request #18 |
| Ensemble | | Branchements et montage des composants (3 breadboards, plaque d'alimentation de l'anneau), boîtier en carton (maquette), tests sur le montage |

Le travail demeure collectif : cette liste ne limite pas la matière pouvant être évaluée individuellement.
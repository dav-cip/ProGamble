# Issue #17 – Ce qu'il reste à faire

Issue : *Améliorer la lisibilité du code et réduire la duplication*.

## Déjà fait

- [x] Docstrings en français sur toutes les classes et fonctions (y compris les `__init__`, `Ring._frame_off` et `hexs` de `tools/tft_diag.py`)
- [x] `App.enter` découpée en `_enter_xxx`; `App._do_bet` découpée avec `_adjust_selection` et `_toggle_row`
- [x] Texte centré de `display.py` regroupé dans `_centered_text`
- [x] `docs/ARCHITECTURE.md` (fichiers, états, trajet des données, erreurs, où modifier quoi, constantes nommées)
- [x] README (« Fonctions principales », lien vers l'architecture) et `docs/JOURNAL.md` mis à jour
- [x] Noms clairs : `g` → `game`, `s` → `screen`, `t` → `tft`, `ev` → `event`
- [x] Constantes `BTN_*` et `EV_*` dans `buttons.py`, utilisées dans `main.py`
- [x] Positions de l'écran nommées en haut de `display.py`
- [x] Constantes `ROW_CHIP` / `ROW_BET` (rangée active) et `MSG_*` (types de message) dans `display.py`, utilisées dans `main.py`
- [x] Relu `Ring.update` (12 lignes, une table de modes) et le test de présence du PIR (une seule propriété, `PresenceSensor.present`) : ni longs ni dupliqués
- [x] Tests (`tests/`) : 30 / 30 OK (15 `test_smoke`, 15 `test_roulette`), et trace de comparaison identique avant/après (comportement inchangé)
- [x] Commits, push de la branche, PR avec « Closes #17 »

## Reste à faire

1. **Test sur la vraie carte (obligatoire, avant la remise)**
   - [ ] Copier tout le dossier `src/` sur l'ESP32 (presque tous les fichiers ont changé, au moins par des docstrings)
   - [ ] Jouer une partie complète : mise, tour, résultat, veille et réveil, GAME OVER, nouvelle partie
   - [ ] Vérifier la disposition de l'écran (jetons, mise, grille, dernier tirage, historique, barre de message)

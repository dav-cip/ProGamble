# Issue #17 – Ce qu'il reste à faire

Issue : *Améliorer la lisibilité du code et réduire la duplication*.

## Déjà fait

- [x] Docstrings en français sur les classes et les fonctions (sauf les `__init__`, voir plus bas)
- [x] `App.enter` découpée en `_enter_xxx`; `App._do_bet` découpée avec `_adjust_selection` et `_toggle_row`
- [x] Texte centré de `display.py` regroupé dans `_centered_text`
- [x] `docs/ARCHITECTURE.md` (fichiers, états, trajet des données, erreurs, où modifier quoi)
- [x] Noms clairs : `g` → `game`, `s` → `screen`, `t` → `tft`, `ev` → `event`
- [x] Constantes `BTN_*` et `EV_*` dans `buttons.py`, utilisées dans `main.py`
- [x] Positions de l'écran nommées en haut de `display.py`
- [x] Tests (`tests/`) : 15 / 15 OK, et trace de comparaison identique avant/après (comportement inchangé)

## Reste à faire

1. **Test sur la vraie carte (obligatoire, avant la remise)**
   - [ ] Copier `main.py`, `display.py` et `buttons.py` sur l'ESP32
   - [ ] Jouer une partie complète : mise, tour, résultat, veille et réveil, GAME OVER, nouvelle partie
   - [ ] Vérifier la disposition de l'écran (jetons, mise, grille, dernier tirage, historique, barre de message)
2. **`docs/ARCHITECTURE.md`**
   - [ ] Ajouter une ligne sur les constantes `BTN_*` / `EV_*` et sur les positions nommées de `display.py`
   - [ ] Ligne 55 : remplacer `("spin", "click")` par `(BTN_SPIN, EV_CLICK)`
3. **Vérification rapide**
   - [ ] Relire `Ring.update` (`leds.py`) et le test de présence du PIR (`sensors.py`) : confirmer qu'ils ne sont plus longs ni dupliqués
4. **Facultatif**
   - [ ] Docstring d'une ligne sur les `__init__` (11 classes), sur `Ring._frame_off` et sur `hexs` (`tools/tft_diag.py`)
   - [ ] Constantes pour `"chip"` / `"bet"` (rangée active) et pour les types de message (`"info"`, `"win"`, `"lose"`...)
5. **Git**
   - [ ] Commit(s), push de la branche, PR avec « Closes #17 »

# Architecture du code

Guide de lecture du projet : quel fichier fait quoi, et comment une donnée voyage du capteur jusqu'à la sortie.

## 1. Les fichiers (dossier `src/`)

| Fichier | Rôle | Ce qu'on y trouve |
|---|---|---|
| `config.py` | Tous les réglages | Broches, seuils, durées, calibration. **On change un réglage ici seulement.** |
| `main.py` | Le chef d'orchestre | Classe `App` : machine à états, boucle principale, gestion des erreurs |
| `roulette.py` | Règles du jeu (aucun matériel) | Roue de 24 cases, mises, gains, calcul de l'animation de la bille |
| `sensors.py` | Les 2 capteurs | `LightSensor` (analogique), `PresenceSensor` (numérique) |
| `buttons.py` | Les 4 boutons | Anti-rebond, appui court / long, répétition ; noms `BTN_*` (boutons) et `EV_*` (événements) |
| `leds.py` | Sorties lumineuses | `Ring` (anneau WS2812B, un mode = une animation), `StatusLed` (marche/arrêt) |
| `sound.py` | Sortie sonore | `Buzzer` (PWM), mélodies |
| `display.py` | Interface de l'écran | `Screen` (une méthode `draw_xxx` par zone), `Backlight` (PWM), positions nommées, `ROW_*` et `MSG_*` |
| `ili9341.py` | Pilote de l'écran | Commandes SPI, rectangles, texte |
| `errors.py` | Liste des pannes | `FaultManager` |

Autres dossiers : `tests/` (tests sur PC avec faux matériel), `tools/` (calibration, diagnostic de l'écran), `docs/`.

**Constantes nommées** : les valeurs utilisées à plusieurs endroits ont un nom. Les boutons et leurs événements
s'appellent `BTN_*` et `EV_*` (`buttons.py`) : on écrit `(BTN_SPIN, EV_CLICK)` et non `("spin", "click")`. Dans
`display.py`, les zones de l'écran de jeu ont des positions nommées (`Y_POINTS`, `X_ROW`, `CELL_W`…), la rangée active
vaut `ROW_CHIP` ou `ROW_BET`, et le type d'un message (`MSG_INFO`, `MSG_WIN`, `MSG_LOSE`…) choisit ses couleurs.

## 2. Le principe : aucune attente bloquante

Le programme n'utilise jamais `sleep` pour attendre un événement. Chaque tour de `App.step()` :

1. **Lit** les entrées (`_read_inputs`) : boutons, lumière, PIR ;
2. **Applique** la lumière aux sorties (`_update_environment`) ;
3. **Agit** selon l'état courant (`_do_xxx`) ;
4. **Fait avancer** les sorties (`buzzer.update`, `ring.update`, `led.update`).

Pour attendre sans bloquer, chaque objet garde l'heure à laquelle il doit agir et la compare à l'heure actuelle :
`ticks_diff(now, heure_prevue) >= 0` veut dire « c'est le moment ». Si ce n'est pas le moment, la fonction retourne tout de suite.

## 3. La machine à états

| État | Quand | Entrée (`_enter_xxx`) | Pendant (`_do_xxx`) | Sortie vers |
|---|---|---|---|---|
| BOOT | Démarrage | Anneau R/V/B, mélodie, écran de bienvenue | Attend `BOOT_MS` | BET |
| BET | Choix de la mise | Écran de jeu, anneau « deux points » | PREV/NEXT choisissent, SELECT change de rangée, SPIN lance | SPIN, SLEEP |
| SPIN | La bille tourne | Tirage, calcul du nombre de pas | Un pas de bille à chaque `spin_interval` (écran + anneau + tic) | RESULT |
| RESULT | Gain ou perte | Calcul du gain, mélodie, DEL d'état | Attend `RESULT_SHOW_MS` ou un clic | BET, GAMEOVER |
| GAMEOVER | Solde < 10 | Anneau rouge, DEL clignote | SPIN maintenu = nouvelle partie | BET, SLEEP |
| SLEEP | 60 s sans activité | Écran sombre, anneau lent | Un bouton ou un mouvement réveille | BET |
| ERROR | Écran absent ou erreur imprévue | Anneau rouge, DEL, bips | Nouvelle tentative toutes les 5 s (ou SPIN) | BOOT |

## 4. Le trajet des données

**Lumière (entrée analogique)** : photorésistance → `ADC.read_u16()` (0 à 65535) → moyenne de 8 lectures → validation (hors plage = panne) → filtre exponentiel (`LIGHT_FILTER_ALPHA`) → pourcentage grâce à la calibration (`LIGHT_RAW_DARK`, `LIGHT_RAW_BRIGHT`) → `App._apply_environment()` → trois sorties :
- rétroéclairage de l'écran (PWM, de `BACKLIGHT_MIN_PCT` à 100 %) ;
- intensité de l'anneau ;
- volume du buzzer (rapport cyclique du PWM).

**Présence (entrée numérique)** : PIR → `Pin.value()` (0 ou 1) → `PresenceSensor.present` (fiable ET mouvement) → `App.last_activity` → après `SLEEP_TIMEOUT_MS` sans activité : SLEEP ; un mouvement réveille.

**Boutons (entrées numériques)** : `Pin` en `PULL_UP` (0 = appuyé) → anti-rebond → événements `(BTN_SPIN, EV_CLICK)` → `_do_xxx` de l'état courant.

**Une partie** : SPIN lance `Game.draw_number()` (case de 0 à 23) → `spin_steps()` donne le nombre de pas pour s'arrêter exactement sur cette case → `_do_spin()` avance la bille d'une case à la fois, en même temps sur l'écran et sur l'anneau.

## 5. Les cas d'erreur

| Situation | Détection | Réaction |
|---|---|---|
| Photorésistance en court-circuit ou débranchée (lecture ≤ 50 ou ≥ 65400 pendant 3 s) | `LightSensor.fault` | Avertissement `!LIGHT` à l'écran, luminosité de secours à 70 %, retour à la normale tout seul |
| PIR bloqué à 1 pendant 10 min | `PresenceSensor.stuck` | Affiche `PIR BAD`, ignore le PIR |
| Écran absent (identifiant ILI9341 non reçu) | `ILI9341._check_present()` | État ERROR, nouvelle tentative automatique |
| Mise supérieure au solde | `Game.start_spin()` retourne `False` | Message `NOT ENOUGH POINTS` + bip |
| Erreur imprévue | `App.safe_step()` | Mise remboursée, état ERROR, le programme continue |

## 6. Où modifier quoi

| Je veux changer… | Je modifie… |
|---|---|
| Une broche | `PIN_xxx` dans `config.py` |
| La calibration de la lumière | `LIGHT_RAW_DARK`, `LIGHT_RAW_BRIGHT` (valeurs de `tools/calibrate.py`) |
| Le délai de veille | `SLEEP_TIMEOUT_MS` |
| Les jetons ou le solde de départ | `CHIPS`, `START_BALANCE` |
| La vitesse de la bille | `SPIN_MIN_INTERVAL_MS`, `SPIN_MAX_INTERVAL_MS` |
| Une mélodie | Les tuples en haut de `sound.py` (fréquence en Hz, durée en ms) |
| Les gains | `MULT_COLOR`, `MULT_GREEN`, `MULT_NUMBER` dans `roulette.py` |
| L'ordre des cases | Le tuple `WHEEL` dans `roulette.py` |
| La place d'une zone de l'écran | Les positions (`X_xxx`, `Y_xxx`, `xxx_W`, `xxx_H`) en haut de `display.py` |
| Les couleurs d'un message | `_STATUS_STYLE` dans `display.py` (une entrée par type `MSG_xxx`) |
| Ce que fait un bouton | Le `_do_xxx` de l'état concerné dans `main.py` (avec `BTN_xxx` et `EV_xxx`) |

# ProGamble – ESP32 ROULETTE (jeu à points)

Casino de poche qui joue à une **roulette à 24 cases avec des points virtuels** (aucun argent réel). Il fonctionne
sur une **Arduino Nano ESP32** programmée en MicroPython.
Cours 420-314 – Épreuve finale « Système embarqué interactif », automne 2026.

## But du projet

Une roulette interactive à 24 cases (0, 00 et 1 à 22) :

- l'appareil **se réveille quand une personne approche** (capteur PIR) ;
- il **adapte la luminosité de l'écran, l'intensité de l'anneau de DEL et le volume du buzzer à la lumière de la
  pièce** (photorésistance) ;
- il **se met en veille** quand personne n'est là.

Le joueur mise avec **4 boutons**. La roue tourne sur l'**écran TFT**, l'**anneau de DEL** et le **buzzer**, et une
**DEL d'état** indique l'état de l'appareil.

## Membres

- Davide Cipolla
- German Viter

Dépôt GitHub : https://github.com/dav-cip/ProGamble

## Matériel

| Qté | Composant | Rôle |
|---|---|---|
| 1 | Arduino Nano ESP32 (ABX00083, ESP32-S3) | Carte principale |
| 1 | Écran TFT SPI 2,8" ILI9341, 240×320 ([fiche](https://www.aliexpress.com/item/32847628219.html)) | **Composant nouveau** : écran de jeu |
| 1 | Anneau de DEL WS2812B, 24 DEL ([fiche](https://www.aliexpress.com/item/1005005898995061.html)) | **Composant nouveau** : animation de la roue |
| 1 | Photorésistance (module Keyestudio : S, +, −) | Capteur **analogique** : lumière ambiante |
| 1 | Capteur PIR (module Keyestudio PYE-IR : S, +, −) | Capteur **numérique** : présence |
| 1 | Buzzer passif | Sortie **PWM** : sons |
| 1 | DEL d'état (module Keyestudio) | Sortie **numérique** marche/arrêt |
| 4 | Boutons poussoirs à 2 broches | Interaction locale (PREV, NEXT, SELECT, SPIN) |
| 1 | Résistance 330 Ω | Protège la ligne de données (DIN) de l'anneau |
| 1 | Plaque perforée d'alimentation de l'anneau | Alimentation 5 V **indépendante** pour l'anneau (entrée USB 5 V, condensateur, sorties 5 V et GND vers l'anneau) |
| 1 | Condensateur électrolytique ~470 µF (≥ 10 V) | Sur la plaque perforée : absorbe les pointes de courant de l'anneau |
| – | 3 breadboards et fils de cavalier | Montage sans soudure (une plaque pour les boutons, une pour l'écran, une pour la carte et les fils) |
| – | Boîtier / structure (voir `docs/MAQUETTE.md`) | Maquette esthétique |

Les deux capteurs, les deux sorties (PWM : buzzer et rétroéclairage ; numérique : DEL d'état) et les deux composants
nouveaux sont visibles ou vérifiables pendant la démonstration.

## Schéma de câblage

![Schéma de câblage ProGamble](docs/wiring.png)

La source modifiable est [`docs/wiring.drawio`](docs/wiring.drawio) (à ouvrir avec diagrams.net / drawio-desktop).

## Branchements (Nano ESP32)

Les noms D2, A0… sont ceux **imprimés sur la carte**. En MicroPython on utilise le **numéro GPIO**, indiqué à côté
de chaque nom (et défini dans `config.py`). Chaque correspondance se vérifie sur la
[fiche de brochage officielle](https://docs.arduino.cc/hardware/nano-esp32/).

### Écran TFT 2,8" (SPI matériel)

| Broche de l'écran | Broche de la carte | GPIO | Remarque |
|---|---|---|---|
| VCC | 5V (VBUS) | – | Alimenté en **5 V** par le régulateur du module : le cavalier **J1 doit être ouvert** (voir « Alimentation et précautions »). |
| GND | GND | – | |
| CS | D10 | 21 | Sélection de l'écran |
| RESET | D8 | 17 | |
| DC / RS | D9 | 18 | Données / commande |
| SDI (MOSI) | D11 | 38 | Données SPI vers l'écran |
| SCK | D13 | 48 | Horloge SPI. La DEL intégrée de la carte (aussi sur D13) va clignoter : c'est normal. |
| LED | D6 | 9 | Rétroéclairage, variable en PWM selon la lumière ambiante (`PIN_TFT_BL = pin("D6")` dans `config.py`). Voir les précautions ci-dessous. |
| SDO (MISO) | D12 | 47 | Sert au test de présence de l'écran (lecture de l'identifiant). |
| T_CLK, T_CS, T_DIN, T_DO, T_IRQ | – | – | Tactile (XPT2046) : **non branché** |
| SD_CS, SD_MOSI, SD_MISO, SD_SCK | – | – | Lecteur de carte SD : **non branché** |

### Anneau WS2812B (24 DEL)

| Broche de l'anneau | Branchement | Remarque |
|---|---|---|
| DIN (DI) | D7 (GPIO 10) **via la résistance de 330 Ω** | Placer la résistance près de l'anneau. |
| 5V | Sortie **5 V** de la plaque perforée d'alimentation | **Pas** le rail 5 V de l'Arduino. |
| GND | Sortie **GND** de la plaque perforée d'alimentation | **Pas** relié au GND de l'Arduino (voir ci-dessous). |
| DOUT (DO) | – | Non branché et isolé (sert seulement à chaîner un deuxième anneau). |

L'anneau a sa **propre alimentation**, sur une plaque perforée (voir le schéma) :

| Élément de la plaque perforée | Branchement |
|---|---|
| Entrée **USB 5 V** | reliée au `+` du condensateur et à la sortie 5 V |
| Entrée **USB GND** | reliée à la bande (−) du condensateur et à la sortie GND |
| **Condensateur 470 µF** | entre le 5 V et le GND de la plaque. La **bande (−) va au GND**. Garder courts les fils vers l'anneau. |
| Sortie 5 V et sortie GND | deux fils vers le 5V et le GND de l'anneau |
| Arduino | **aucune liaison** entre cette plaque et le GND de l'Arduino (choix du montage) |

### Capteurs, buzzer, DEL d'état et boutons

| Composant | Broche du module | Broche de la carte | GPIO |
|---|---|---|---|
| Photorésistance | S / + / − | A0 / 3V3 / GND | 1 (ADC) |
| Capteur PIR | S / + / − | A1 / 3V3 / GND | 2 |
| DEL d'état | S / + / − | A2 / 3V3 / GND | 3 |
| Buzzer passif | S (+) / − | A3 / GND | 4 (PWM) |
| Bouton PREV | côté 1 / côté 2 | D2 / GND | 5 |
| Bouton NEXT | côté 1 / côté 2 | D3 / GND | 6 |
| Bouton SELECT | côté 1 / côté 2 | D4 / GND | 7 |
| Bouton SPIN | côté 1 / côté 2 | D5 / GND | 8 |

- **Boutons** : chaque bouton relie sa broche au GND. Le code active la résistance de tirage interne
  (`Pin.PULL_UP`) : un bouton enfoncé lit `0`, aucune résistance externe n'est nécessaire.
- **DEL d'état** : sur certains modules Keyestudio la broche `+` n'est pas utilisée ; la brancher au 3V3 est sans danger.
- **Buzzer** : s'il s'agit d'un module à 3 broches, relier son `+` au 3V3.
- **Tous les GND** de la carte, des capteurs, de l'écran et des boutons sont reliés ensemble par les rails GND.
  **Exception : l'anneau**, dont le GND vient de sa plaque perforée.
- **Plusieurs breadboards** : les rails ne se prolongent pas d'une plaque à l'autre. Chaque plaque doit recevoir son
  propre fil de GND (et de 3V3 ou de 5 V si un composant s'en sert) depuis la carte. Sur certaines plaques longues,
  les rails sont **coupés au milieu** : vérifier de quel côté se trouvent les fils.
- Toutes les entrées analogiques (A0–A3) sont sur l'**ADC1**.

## Alimentation et précautions

- **Sources** : deux alimentations séparées.
  - **La carte** (avec l'écran, les capteurs et les boutons) : USB-C, depuis un ordinateur ou une batterie externe 5 V.
    La broche `VBUS` fournit ce 5 V quand la carte est alimentée par l'USB et sert au `VCC` de l'écran.
    **Mesurer environ 5 V entre VBUS et GND avant de brancher l'écran.**
  - **L'anneau** : sa plaque perforée a sa propre entrée USB 5 V, donc son courant ne passe plus par l'USB de la carte.
    **Mesurer environ 5 V entre la sortie 5 V et la sortie GND de la plaque avant de brancher l'anneau.**
- **Courant de l'anneau** : une DEL WS2812B tire environ 60 mA en blanc plein. Au pire cas (24 DEL toutes en blanc à
  pleine intensité) : 24 × 60 mA ≈ **1,44 A**, ce qui dépasse ce qu'un port USB d'ordinateur fournit (~500 mA).
  Le code limite donc l'anneau avec `RING_MAX_LEVEL = 0.25` (dans `config.py`) :
  24 × 60 mA × 0,25 ≈ **360 mA** au maximum. En pratique le courant est plus bas, car `main.py` multiplie aussi
  par un facteur de 0,3 à 1,0 selon la lumière ambiante, et la plupart des animations n'allument que 1 à 4 DEL.
  Le condensateur de 470 µF absorbe les pointes de courant ; il ne réduit pas le courant moyen.
  Avec la roue, chaque DEL n'allume qu'une seule couleur (rouge, vert ou bleu-violet), soit environ 20 mA au lieu de
  60 mA en blanc : la consommation réelle est donc plus basse que ce pire cas.
  Cette limite reste utile avec l'alimentation séparée : la source USB de la plaque perforée doit pouvoir fournir au
  moins ces ~360 mA.
- **Données de l'anneau** : l'ESP32 envoie des données en 3,3 V à un anneau alimenté en 5 V. Cela fonctionne
  normalement avec un fil **court** et la résistance de 330 Ω. Si l'anneau scintille ou affiche des couleurs au
  hasard, raccourcir le fil ou ajouter un adaptateur de niveau (74AHCT125).
  Comme le GND de l'anneau n'est pas relié à celui de l'Arduino, la ligne `DIN` n'a pas de référence commune : si
  l'anneau scintille, reste éteint ou ne réagit pas, **relier le GND de la plaque perforée au GND de l'Arduino** est la
  première chose à essayer.
- **Écran** :
  - la logique est en **3,3 V seulement**, comme l'ESP32 ;
  - `VCC` est branché sur le **5 V (VBUS)** : sur les modules rouges ILI9341, il passe par un régulateur 3,3 V, mais
    **seulement si le cavalier J1 est ouvert** (J1 contourne le régulateur). **Vérifier que J1 est ouvert avant de
    brancher le 5 V** ; s'il est fermé, remettre `VCC` sur 3V3 ;
  - la broche `LED` commande normalement le rétroéclairage par un transistor, donc le PWM sur D6 est sûr
    (réglage actuel : `PIN_TFT_BL = pin("D6")` dans `config.py`). Si le module n'a **pas** de transistor,
    brancher `LED` sur 3V3 et mettre `PIN_TFT_BL = None` dans `config.py` (écran toujours allumé, sans variation).
- **PIR** : alimenté en 3,3 V (3V3) ; sa sortie est à environ 3,3 V : compatible avec l'ESP32. Il faut ~30 s de
  préchauffage après le démarrage. Les deux potentiomètres au dos règlent la sensibilité et la durée de maintien.
- **Photorésistance** : l'alimenter en **3V3, jamais en 5 V** (sa sortie doit rester sous 3,3 V).
- **Aucun signal à 5 V ne doit jamais entrer sur une broche de la carte.**

## Installation et exécution

1. Installer MicroPython sur la carte (Arduino Nano ESP32).
2. Avec **Pymakr**, envoyer sur la carte, **à la racine**, les fichiers du jeu :
   `main.py, boot.py, config.py, roulette.py, ili9341.py, display.py, buttons.py, sensors.py, leds.py, sound.py, errors.py`
   (ces fichiers sont dans le dossier `src/` du dépôt). Les fichiers `calibrate.py` et `tft_diag.py` (dossier `tools/`)
   sont des outils facultatifs : on ne les envoie sur la carte que pour les lancer à la main. Les dossiers `tests/` et
   `docs/` restent sur le PC.
3. Redémarrer la carte : `main.py` se lance seul, sans intervention.
4. **Calibration de la lumière** : lancer `calibrate.py`, couvrir puis éclairer le capteur, noter les valeurs et les
   copier dans `LIGHT_RAW_DARK` / `LIGHT_RAW_BRIGHT` de `config.py`.

Écran à l'envers ou couleurs inversées : changer `TFT_MADCTL` dans `config.py` (voir le commentaire).

## Utilisation

- **PREV / NEXT** : changer l'option sélectionnée (jeton ou mise). Maintenir = défilement rapide.
- **SELECT** : alterne entre la rangée JETON (10 / 25 / 50 / 100) et la rangée MISE (rouge, noir, vert, puis les numéros 0, 00 et 1 à 22).
- **SPIN** : lance la roue. **Maintenir SPIN 1,5 s** : nouvelle partie (500 points).

Règles (roue de 24 cases : 0, 00 et numéros 1 à 22) :

| Mise | Cases couvertes | Gain total (mise comprise) | Retour moyen |
|---|---|---|---|
| Rouge ou noir | 11 | ×2 | 91,7 % |
| Vert (0 ou 00) | 2 | ×11 | 91,7 % |
| Un numéro | 1 | ×22 | 91,7 % |

- Quand le 0 ou le 00 sort, les mises rouge et noir perdent.
- La mise est retirée du solde au lancement de la roue.
- Une mise supérieure au solde est refusée.
- Toutes les mises ont le même retour moyen (11/24 × 2 = 2/24 × 11 = 1/24 × 22), donc elles sont équilibrées entre elles.
- Les numéros impairs sont rouges, les numéros pairs sont noirs : 11 rouges, 11 noirs, 2 verts.

### La roue de 24 cases

Chaque case est une DEL de l'anneau (index 0 à 23). L'écran dessine la même roue en « U » : la rangée du haut va de
gauche à droite (DEL 0 à 11), la rangée du bas de droite à gauche (DEL 12 à 23), donc la DEL 23 est juste sous la DEL 0.

| DEL | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Case | 0 | 17 | 6 | 3 | 20 | 9 | 14 | 1 | 18 | 13 | 4 | 21 |
| Couleur | vert | rouge | noir | rouge | noir | rouge | noir | rouge | noir | rouge | noir | rouge |

| DEL | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Case | 00 | 10 | 5 | 22 | 15 | 8 | 19 | 12 | 7 | 16 | 11 | 2 |
| Couleur | vert | noir | rouge | noir | rouge | noir | rouge | noir | rouge | noir | rouge | noir |

Cet ordre est **notre propre roue** : on ne peut pas copier l'ordre d'une vraie roulette, qui est fait pour 37 cases.
On garde les mêmes règles de construction : couleurs en alternance, numéros voisins bien séparés, 0 et 00 face à face
(12 cases d'écart). La table `WHEEL` de `src/roulette.py` est la seule source de vérité : le jeu, l'écran et l'anneau la lisent.

Sur l'anneau, chaque DEL prend la couleur de sa case. Une DEL ne peut pas être noire : la case « noire » est un
bleu-violet sombre (`RING_BLACK_COLOR` dans `config.py`).

### Synchronisation de la bille

Pendant le tour, **une seule position de bille** (`ball_pos`, de 0 à 23) est partagée par l'écran et l'anneau : à chaque
pas, la bille avance d'une case sur les deux en même temps (et le buzzer fait un tick). Au début du tour, le jeu tire la
case gagnante puis calcule le nombre de pas pour que la bille s'arrête exactement dessus :
`pas = 24 × tours_min + (case_gagnante − départ) mod 24`. La bille repart de la case où elle s'était arrêtée au tour
précédent. L'attente entre deux pas grandit comme le carré du numéro du pas (de `SPIN_MIN_INTERVAL_MS` à
`SPIN_MAX_INTERVAL_MS`), donc la bille ralentit toujours de la même façon ; la durée du tour dépend de la distance à parcourir.

## États du système

`BOOT → BET ⇄ SPIN → RESULT → BET`, plus :

| État | Quand |
|---|---|
| `SLEEP` | Aucune présence ni appui de bouton pendant 60 s |
| `GAMEOVER` | Solde inférieur à 10 points |
| `ERROR` | Mode sûr après une panne |

| Sortie | Comportement |
|---|---|
| Écran | Se tamise en veille ; sa luminosité suit la lumière ambiante |
| Anneau et buzzer | Changent selon l'état et le résultat ; intensité et volume suivent la lumière ambiante |
| DEL d'état | S'allume 3 s après un gain |

## Gestion des erreurs

| Situation | Détection | Réaction |
|---|---|---|
| Photorésistance débranchée ou en court-circuit | Lecture ≤ 50 ou ≥ 65400 pendant 3 s | `!LIGHT` dans le bandeau, luminosité de secours de 70 %, retour automatique quand la lecture redevient valide |
| PIR bloqué à 1 | Signal haut pendant 10 min sans appui de bouton | `!PIR`, le PIR est ignoré (les boutons réveillent quand même l'appareil), se corrige quand le signal retombe |
| Écran absent ou qui plante | Lecture de l'identifiant ILI9341 (fil MISO requis), ou exception | Mode ERREUR : anneau rouge, DEL et bips ; nouvelle tentative toutes les 5 s ou en appuyant sur SPIN |
| Erreur imprévue pendant un tour | `try/except` dans la boucle principale | Mise remboursée, retour en mode sûr, aucun plantage |
| Mise supérieure au solde | `can_afford()` | Message « NOT ENOUGH POINTS » et bip |
| Plus de points | `is_broke()` | « GAME OVER » ; maintenir SPIN pour recommencer |

Tout est **non bloquant** : le programme utilise `ticks_ms()` / `ticks_diff()` et aucune attente bloquante.

## Fonctions principales

- `main.py` : classe `App`, machine à états (une méthode `_enter_xxx` pour l'entrée dans un état, une méthode `_do_xxx`
  pour ce qui se passe pendant), `step()` (un tour de boucle) et `safe_step()` (tour protégé contre les erreurs).
- `roulette.py` : la table `WHEEL` (24 cases), `Game` (mise, gains, historique), `color_of()` et le calcul des pas de la bille. Aucun matériel : testable sur PC.
- `sensors.py` : `LightSensor` (moyenne de lectures, filtre exponentiel, calibration en %) et `PresenceSensor`
  (préchauffage, détection de blocage ; `present` = capteur fiable et mouvement détecté).
- `buttons.py` : anti-rebond, appui long et répétition automatique ; noms des boutons (`BTN_*`) et des événements (`EV_*`).
- `leds.py` : `Ring` (une méthode par mode d'animation) et `StatusLed`. `sound.py` : `Buzzer` (mélodies en PWM).
- `display.py` / `ili9341.py` : interface de jeu (une méthode `draw_xxx` par zone ; positions, rangée active `ROW_*`
  et types de message `MSG_*` nommés en haut du fichier) et pilote de l'écran.
- `errors.py` : gestion des pannes (`FaultManager`).
- `config.py` : toute la configuration (broches, réglages, durées) au même endroit.

## Tests sur PC (facultatif)

Depuis la racine du dépôt :

```sh
python3 tests/test_roulette.py
python3 tests/test_smoke.py
```

Ils simulent le jeu avec un faux matériel (`tests/mocks/`) et vérifient les gains, les états, les pannes et la
reprise. Ils ne remplacent pas le test sur le montage réel.

## Remise

- Vidéo de secours (2 min max) : *à ajouter (lien ou fichier dans le dépôt)*.
- Journal de contribution : [`docs/JOURNAL.md`](docs/JOURNAL.md).
- Architecture du code (fichiers, états, trajet des données, erreurs, où modifier quoi) :
  [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).
- Scénario de démonstration : [`docs/DEMO.md`](docs/DEMO.md).

## Limites connues

- Un fil de signal de la photorésistance **débranché** (entrée flottante) n'est pas toujours détectable ; un
  court-circuit l'est.
- Un PIR débranché lit 0 : il est vu comme « personne ». Les boutons réveillent quand même l'appareil.
- Le test de présence de l'écran demande le fil MISO (D12) ; sans lui, mettre `TFT_CHECK_ID = False` dans `config.py`.
- Le tactile et le lecteur de carte SD de l'écran ne sont pas utilisés.
- L'anneau est alimenté par sa propre plaque perforée, sans GND commun avec la carte : si sa ligne de données est
  instable, relier les deux GND (voir « Alimentation et précautions »).
- La police 8x8 n'a pas d'accents : les messages à l'écran sont en anglais, en ASCII.
- Sur l'anneau, la case « noire » est un bleu-violet sombre : une DEL ne peut pas être noire.

## Utilisation de l'IA

**Outil employé : Claude (Anthropic).**

**Usages principaux :** génération et amélioration du code MicroPython du projet (organisation en modules, machine à
états non bloquante, pilote de l'écran ILI9341, anneau WS2812B, buzzer, gestion des erreurs), tests sur PC,
débogage, rédaction du README et de la documentation.

**Responsabilité de l'équipe :** le code a été testé sur le montage réel, et chaque membre l'a relu et doit pouvoir
l'expliquer. Les branchements et la construction de la maquette ont été faits par l'équipe.

## Sources externes

- [Documentation et brochage de l'Arduino Nano ESP32](https://docs.arduino.cc/hardware/nano-esp32/)
- Séquence d'initialisation de l'ILI9341 : suite de commandes classique de la fiche technique du contrôleur
  (reprise dans de nombreuses bibliothèques, dont Adafruit_ILI9341).
- Lecture de l'identifiant de l'écran avec la commande `0xD9` : méthode utilisée par Adafruit et TFT_eSPI.
- [Module SPI 2,8" ILI9341 (LCDwiki)](https://www.lcdwiki.com/2.8inch_SPI_Module_ILI9341_SKU:MSP2807)
- Police 8x8 : module `framebuf` de MicroPython.
- Fiche technique du WS2812B (Worldsemi) et module MicroPython `neopixel`.
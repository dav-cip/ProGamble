# Scénario de démonstration

Avant : brancher la carte, attendre ~30 s (préchauffage du PIR). Les deux capteurs, les deux sorties et les deux
composants nouveaux (écran ILI9341, anneau WS2812B) doivent être visibles.

## Scénario normal
1. **Démarrage** : écran de bienvenue, anneau rouge/vert/bleu, mélodie (BOOT).
2. **Présence (PIR, numérique)** : attendre la veille (60 s) puis bouger devant l'appareil : il se réveille. L'écran affiche `PIR ON`.
3. **Lumière (photorésistance, analogique)** : couvrir puis éclairer le capteur : le % `LUM` change, le rétroéclairage (PWM), l'anneau et le volume suivent.
4. **Jeu** : PREV/NEXT pour le jeton, SELECT pour passer à la mise, SPIN pour lancer. La bille avance sur l'écran et l'anneau en même temps, avec des tics.
5. **Résultat** : gain (mélodie, DEL d'état allumée 3 s, anneau qui clignote) ou perte.

## Situations limites
- **Mise trop élevée** : miser plus que le solde : `NOT ENOUGH POINTS` et bip.
- **GAME OVER** : solde < 10 points : anneau rouge et DEL qui clignote ; maintenir SPIN 1,5 s pour recommencer.
- **Photorésistance en panne** : relier momentanément son fil S au GND ; après 3 s, `!LIGHT` apparaît, luminosité de secours à 70 %. Remettre le fil : retour à la normale tout seul.
- **Écran absent** (optionnel) : débrancher le fil CS ou MISO de l'écran puis redémarrer : mode ERREUR (anneau rouge, DEL, bips), nouvelle tentative toutes les 5 s ou avec SPIN.

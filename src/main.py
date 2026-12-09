"""
main.py - Boucle principale du jeu ESP32 ROULETTE (machine a etats non bloquante).

ETATS :
  BOOT     demarrage (auto-test des sorties)
  SLEEP    veille : personne devant l'appareil depuis 60 s (ecran tamise)
  BET      choix du jeton et de la mise
  SPIN     la roue tourne (ecran + anneau + buzzer)
  RESULT   affichage du gain ou de la perte
  GAMEOVER plus assez de points pour jouer
  ERROR    ecran absent / probleme : mode sur, nouvelle tentative automatique

TRAJET DES DONNEES :
  photoresistance -> LightSensor (filtre, %) -> luminosite ecran (PWM) + anneau + volume
  PIR             -> PresenceSensor          -> veille / reveil
  boutons         -> ButtonPad (anti-rebond) -> evenements -> etat courant
Aucune attente bloquante : tout avance avec ticks_ms() / ticks_diff().
"""
import sys
from time import ticks_ms, ticks_diff, ticks_add, sleep_ms

import config
import sound
import leds
from roulette import Game, WHEEL_SIZE, color_of, spin_steps, spin_interval
from buttons import (ButtonPad, BTN_PREV, BTN_NEXT, BTN_SELECT, BTN_SPIN,
                     EV_PRESS, EV_CLICK, EV_LONG, EV_REPEAT)
from sensors import LightSensor, PresenceSensor
from leds import Ring, StatusLed
from sound import Buzzer
from errors import FaultManager, FAULT_LIGHT, FAULT_PIR, FAULT_SCREEN
from display import (Backlight, create_screen, ROW_CHIP, ROW_BET,
                     MSG_INFO, MSG_SPIN, MSG_WIN, MSG_LOSE, MSG_WARN, MSG_ERROR)

BOOT, SLEEP, BET, SPIN, RESULT, GAMEOVER, ERROR = range(7)


class App:
    """Le programme complet : possede tous les capteurs, sorties et l'etat courant du jeu."""

    def __init__(self):
        """Cree le materiel et la partie, essaie l'ecran puis demarre en BOOT (ou ERROR sans ecran)."""
        self.faults = FaultManager()
        self.game = Game()
        self.buzzer = Buzzer(config.PIN_BUZZER)
        self.ring = Ring(config.PIN_RING)
        self.led = StatusLed(config.PIN_STATUS_LED)
        self.pad = ButtonPad()
        self.light = LightSensor(config.PIN_LIGHT)
        self.pir = PresenceSensor(config.PIN_PIR)
        self.backlight = Backlight(config.PIN_TFT_BL)
        self.screen = None
        self.events = []
        self.active_row = ROW_CHIP        # ROW_CHIP ou ROW_BET : ce que PREV/NEXT modifient
        self.full_redraw = True
        self.shown_warning = ""
        self.last_activity = ticks_ms()
        self.next_env = 0
        self.next_retry = 0
        self.result = 0
        self.state = None
        self.state_start = 0
        self.next_tick = 0
        self.ball_pos = 0                 # position de la bille (0 a 23) : commune a l'ecran et a l'anneau
        self.spin_total = 0               # nombre de pas du tour en cours
        self.spin_done = 0                # pas deja faits
        self._try_init_screen()
        self.enter(BOOT if self.screen else ERROR)

    # ------------------------------------------------------------------
    # Ecran
    # ------------------------------------------------------------------
    def _try_init_screen(self):
        """Essaie d'initialiser l'ecran. Retourne True si ca a marche."""
        try:
            self.screen = create_screen()
            self.faults.update(FAULT_SCREEN, False)
            return True
        except Exception as e:                       # ecran absent, SPI en erreur...
            self.screen = None
            self.faults.update(FAULT_SCREEN, True)
            print("Ecran indisponible:", e)
            return False

    # ------------------------------------------------------------------
    # Changement d'etat : une methode _enter_xxx par etat (actions a l'ENTREE)
    # Les methodes _do_xxx plus bas gerent ensuite ce qui se passe PENDANT l'etat.
    # ------------------------------------------------------------------
    def enter(self, state, now=None):
        """Passe dans l'etat 'state' et execute les actions d'entree de cet etat."""
        now = ticks_ms() if now is None else now
        self.state = state
        self.state_start = now
        # Meme ordre que BOOT, SLEEP, BET, SPIN, RESULT, GAMEOVER, ERROR (voir range(7))
        entries = (self._enter_boot, self._enter_sleep, self._enter_bet, self._enter_spin,
                   self._enter_result, self._enter_gameover, self._enter_error)
        entries[state](now)

    def _enter_boot(self, now):
        """Demarrage : anneau rouge/vert/bleu, melodie, ecran de bienvenue."""
        self.ring.set_mode(leds.BOOT, now)
        self.buzzer.play(sound.BOOT)
        self.backlight.set_percent(100)
        self.screen.draw_splash()

    def _enter_sleep(self, now):
        """Veille : anneau lent, DEL eteinte, ecran tres sombre."""
        self.ring.set_mode(leds.IDLE, now)
        self.led.off()
        self.backlight.set_percent(config.BACKLIGHT_SLEEP_PCT)
        self.screen.draw_sleep()
        self.full_redraw = True                   # au reveil, tout l'ecran de jeu est redessine

    def _enter_bet(self, now):
        """Choix de la mise : ecran de jeu (complet ou partiel), anneau en attente."""
        game, screen = self.game, self.screen
        self.ring.set_mode(leds.READY, now)
        self.led.off()
        self._apply_environment()
        if self.full_redraw:
            screen.draw_all(game, self.active_row, self.light.percent, self._pir_text(),
                            self.faults.label())
            self.shown_warning = self.faults.label()
            self.full_redraw = False
        else:                                     # retour d'un tour : seulement ce qui change
            screen.set_ball(None)
            screen.draw_points(game.balance)
        screen.draw_status("PRESS SPIN", MSG_INFO)

    def _enter_spin(self, now):
        """Debut d'un tour : tirage, calcul du nombre de pas, depart de la bille."""
        game, screen = self.game, self.screen
        self.result = game.draw_number()
        self.spin_total = spin_steps(self.ball_pos, self.result)   # arret exact sur le resultat
        self.spin_done = 0
        self.next_tick = now
        self.ring.set_mode(leds.SPIN, now)
        self.ring.set_ball(self.ball_pos)
        screen.set_ball(self.ball_pos)
        self.led.blink(120)
        screen.draw_points(game.balance)
        screen.draw_status("SPINNING...", MSG_SPIN)

    def _enter_result(self, now):
        """Fin d'un tour : calcul du gain, affichage, son et DEL selon gagne / perdu."""
        game, screen = self.game, self.screen
        won, net = game.finish_spin(self.result)
        screen.set_ball(self.result)
        screen.draw_last_result(self.result)
        screen.draw_history(game.history)
        screen.draw_points(game.balance)
        self.ring.set_mode(leds.RESULT, now, leds.WHEEL_COLORS[color_of(self.result)], won)
        if won:
            screen.draw_status("WIN +%d" % net, MSG_WIN)
            self.buzzer.play(sound.WIN)
            self.led.on(3000, now)                # DEL d'etat allumee 3 s
        else:
            screen.draw_status("LOSE %d" % net, MSG_LOSE)
            self.buzzer.play(sound.LOSE)
            self.led.off()

    def _enter_gameover(self, now):
        """Plus assez de points : anneau rouge, DEL qui clignote lentement, melodie triste."""
        self.ring.set_mode(leds.ERROR, now)
        self.led.blink(1000)
        self.buzzer.play(sound.GAME_OVER)
        self.screen.draw_status("GAME OVER-HOLD SPIN", MSG_ERROR)

    def _enter_error(self, now):
        """Ecran absent : signaux sans ecran (anneau, DEL, buzzer), puis nouvelle tentative."""
        self.ring.set_mode(leds.ERROR, now)
        self.led.blink(300)
        self.buzzer.play(sound.ERROR)
        self.next_retry = ticks_add(now, config.ERROR_RETRY_MS)
        self.full_redraw = True

    # ------------------------------------------------------------------
    # Lecture des entrees et de l'environnement
    # ------------------------------------------------------------------
    def _pir_text(self):
        """Texte du PIR pour l'ecran : WAIT (prechauffage), BAD (bloque), ON ou OFF."""
        if self.pir.warming_up:
            return "WAIT"
        if self.pir.stuck:
            return "BAD"
        return "ON" if self.pir.motion else "OFF"

    def _read_inputs(self, now):
        """Lit boutons et capteurs, note la derniere activite et met a jour les pannes."""
        self.events = self.pad.poll(now)
        if self.events:
            self.last_activity = now
            self.pir.notify_activity(now)
        self.light.update(now)
        self.pir.update(now)
        if self.pir.present:
            self.last_activity = now
        self.faults.update(FAULT_LIGHT, self.light.fault)
        self.faults.update(FAULT_PIR, self.pir.stuck)

    def _apply_environment(self):
        """La lumiere ambiante regle l'ecran (PWM), l'anneau et le volume du buzzer."""
        if self.light.fault or self.light.percent is None:
            pct = config.LIGHT_FALLBACK_PCT           # capteur en panne : valeur de secours
        else:
            pct = self.light.percent
        factor = config.ENV_MIN_FACTOR + (1 - config.ENV_MIN_FACTOR) * pct / 100
        self.ring.set_brightness(factor)              # intensite de l'anneau
        self.buzzer.set_volume(factor)                # volume du buzzer
        if self.state not in (SLEEP, ERROR):
            low = config.BACKLIGHT_MIN_PCT
            self.backlight.set_percent(low + (100 - low) * pct / 100)

    def _update_environment(self, now):
        """Toutes les ENV_UPDATE_MS : applique la lumiere et rafraichit LUM / PIR / avertissement."""
        if ticks_diff(now, self.next_env) < 0:
            return
        self.next_env = ticks_add(now, config.ENV_UPDATE_MS)
        self._apply_environment()
        if self.state == BET and self.screen:
            self.screen.draw_env(None if self.light.fault else self.light.percent, self._pir_text())
            label = self.faults.label()
            if label != self.shown_warning:           # avertissement de panne dans le bandeau
                self.screen.draw_warning(label)
                self.shown_warning = label

    # ------------------------------------------------------------------
    # Un gestionnaire par etat
    # ------------------------------------------------------------------
    def _do_boot(self, now):
        """BOOT : apres BOOT_MS, on passe a la mise."""
        if ticks_diff(now, self.state_start) >= config.BOOT_MS:
            self.enter(BET, now)

    def _do_sleep(self, now):
        """SLEEP : un bouton ou un mouvement reveille l'appareil."""
        if self.events or self.pir.present:
            # Le bouton qui reveille ne doit pas aussi jouer (ex: SPIN lancerait un tour)
            self.pad.mute_held()
            self.buzzer.play(sound.CLICK)
            self.enter(BET, now)                         # redessine l'ecran de jeu
            if self.game.is_broke():
                self.enter(GAMEOVER, now)                # on s'etait endormi en GAME OVER

    def _new_game(self, now):
        """Nouvelle partie : points remis a 500, ecran redessine, retour a la mise."""
        self.game.reset()
        self.full_redraw = True
        self.enter(BET, now)
        self.screen.draw_status("NEW GAME", MSG_INFO)

    def _adjust_selection(self, name, event):
        """PREV / NEXT : change le jeton ou la mise, selon la rangee active (self.active_row)."""
        game, screen = self.game, self.screen
        step = -1 if name == BTN_PREV else 1
        if self.active_row == ROW_CHIP:
            game.change_chip(step)
            screen.draw_chips(game.chip_index, True)
        else:
            game.change_bet(step)
            screen.draw_bet(game, True)
            screen.set_selection(game.bet_cells())
        if event == EV_PRESS:                     # pas de bip a chaque repetition
            self.buzzer.play(sound.CLICK)

    def _toggle_row(self):
        """SELECT : alterne entre la rangee des jetons et la rangee de la mise."""
        screen = self.screen
        self.active_row = ROW_BET if self.active_row == ROW_CHIP else ROW_CHIP
        screen.draw_chips(self.game.chip_index, self.active_row == ROW_CHIP)
        screen.draw_bet(self.game, self.active_row == ROW_BET)
        self.buzzer.play(sound.CLICK)

    def _do_bet(self, now):
        """BET : PREV/NEXT choisissent, SELECT change de rangee, SPIN lance, SPIN long = nouvelle partie."""
        game, screen = self.game, self.screen
        for name, event in self.events:
            if name in (BTN_PREV, BTN_NEXT) and event in (EV_PRESS, EV_REPEAT):
                self._adjust_selection(name, event)
            elif name == BTN_SELECT and event == EV_PRESS:
                self._toggle_row()
            elif name == BTN_SPIN and event == EV_CLICK:
                if game.start_spin():
                    self.enter(SPIN, now)
                    return
                screen.draw_status("NOT ENOUGH POINTS", MSG_WARN)    # mise > solde : refusee
                self.buzzer.play(sound.ERROR)
            elif name == BTN_SPIN and event == EV_LONG:
                self._new_game(now)                              # reinitialisation locale
                self.buzzer.play(sound.BOOT)
                return
        if ticks_diff(now, self.last_activity) >= config.SLEEP_TIMEOUT_MS:
            self.enter(SLEEP, now)

    def _do_spin(self, now):
        """Un pas de la bille : meme position pour l'ecran et l'anneau, arret exact sur le resultat."""
        if ticks_diff(now, self.next_tick) < 0:
            return
        self.ball_pos = (self.ball_pos + 1) % WHEEL_SIZE
        self.spin_done += 1
        self.screen.set_ball(self.ball_pos)
        self.ring.set_ball(self.ball_pos)
        if self.spin_done >= self.spin_total:           # la bille est sur la case gagnante
            self.enter(RESULT, now)
            return
        self.buzzer.play(sound.TICK)
        # La bille ralentit : l'attente grandit comme le carre du numero du pas
        self.next_tick = ticks_add(now, spin_interval(self.spin_done - 1, self.spin_total))

    def _do_result(self, now):
        """RESULT : apres RESULT_SHOW_MS (ou un clic), retour a la mise, ou GAME OVER si ruine."""
        clicked = any(event == EV_CLICK for _, event in self.events)
        if clicked or ticks_diff(now, self.state_start) >= config.RESULT_SHOW_MS:
            if self.game.is_broke():
                self.enter(GAMEOVER, now)
            else:
                self.enter(BET, now)

    def _do_gameover(self, now):
        """GAMEOVER : SPIN maintenu = nouvelle partie ; sinon veille apres 60 s sans activite."""
        for name, event in self.events:
            if name == BTN_SPIN and event == EV_LONG:
                self._new_game(now)
                return
        if ticks_diff(now, self.last_activity) >= config.SLEEP_TIMEOUT_MS:
            self.enter(SLEEP, now)                       # personne : veille, comme en BET

    def _do_error(self, now):
        """Ecran absent : on signale (anneau rouge, DEL, bips) et on reessaie."""
        retry_now = any(name == BTN_SPIN and event == EV_CLICK for name, event in self.events)
        if retry_now or ticks_diff(now, self.next_retry) >= 0:
            if self._try_init_screen():
                self.enter(BOOT, now)
            else:
                self.next_retry = ticks_add(now, config.ERROR_RETRY_MS)
                self.buzzer.play(sound.ERROR)

    # ------------------------------------------------------------------
    # Boucle
    # ------------------------------------------------------------------
    def step(self):
        """Un tour de boucle : lire, decider, mettre a jour les sorties."""
        now = ticks_ms()
        self._read_inputs(now)
        self._update_environment(now)
        handlers = (self._do_boot, self._do_sleep, self._do_bet, self._do_spin,
                    self._do_result, self._do_gameover, self._do_error)
        handlers[self.state](now)
        self.buzzer.update(now)
        self.ring.update(now)
        self.led.update(now)

    def recover(self, error):
        """Erreur imprevue : on rembourse la mise et on passe en mode sur (ERROR)."""
        try:
            sys.print_exception(error)
        except AttributeError:
            print("Erreur:", error)
        if self.state == SPIN:
            self.game.cancel_spin()
        self.screen = None
        self.faults.update(FAULT_SCREEN, True)
        self.enter(ERROR)

    def safe_step(self):
        """Un tour de boucle protege : une erreur imprevue ne plante pas le jeu."""
        try:
            self.step()
        except Exception as e:                          # Ctrl-C reste possible (pas une Exception)
            self.recover(e)

    def run(self):
        """Boucle infinie du programme."""
        while True:
            self.safe_step()
            sleep_ms(5)                                  # petit repos : pas une attente de tache


def main():
    """Point d'entree : cree l'application et la fait tourner."""
    App().run()


if __name__ == "__main__":
    main()
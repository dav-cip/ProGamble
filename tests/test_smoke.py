"""
Test de fumee : fait tourner main.py sur PC avec un faux materiel (tests/mocks)
et une fausse horloge. Il verifie les etats, les pannes et la reprise.
Lancer :  python3 tests/test_smoke.py
"""
import sys, os, time
HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "mocks"))
sys.path.insert(0, os.path.join(HERE, "..", "src"))

# ----- fausse horloge MicroPython -----
CLOCK = [1000]
time.ticks_ms = lambda: CLOCK[0]
time.ticks_diff = lambda a, b: a - b
time.ticks_add = lambda a, b: a + b
def _sleep_ms(ms):
    CLOCK[0] += ms
time.sleep_ms = _sleep_ms

import config
import machine
import main as M
import leds
import roulette
from roulette import color_of

Pin, ADC, SPI = machine.Pin, machine.ADC, machine.SPI


def run(app, ms):
    end = CLOCK[0] + ms
    while CLOCK[0] < end:
        app.safe_step()
        CLOCK[0] += 5


def press(app, name, hold=100):
    gpio = {"prev": config.PIN_BTN_PREV, "next": config.PIN_BTN_NEXT,
            "select": config.PIN_BTN_SELECT, "spin": config.PIN_BTN_SPIN}[name]
    Pin.levels[gpio] = 0
    run(app, hold)
    Pin.levels[gpio] = 1
    run(app, 100)


def fresh():
    ADC.reading = 30000
    SPI.present = True
    Pin.levels.clear()
    return M.App()


def test_boot_and_spin():
    app = fresh()
    assert app.state == M.BOOT
    run(app, 2000)
    assert app.state == M.BET
    press(app, "spin")
    assert app.state == M.SPIN and app.game.balance == 490
    run(app, roulette.max_spin_ms() + 300)
    assert app.state == M.RESULT and len(app.game.history) == 1
    run(app, config.RESULT_SHOW_MS + 300)
    assert app.state == M.BET


def test_ring_draws_wheel():
    ring = leds.Ring(config.PIN_RING)
    ring.set_brightness(1.0)
    ring.set_ball(5)                                # position de la bille
    ring.set_mode(leds.SPIN, 0)
    ring.update(0)
    for i in range(config.RING_COUNT):
        expected = ring._scaled(leds.GOLD if i == 5 else leds.WHEEL_COLORS[color_of(i)])
        assert ring.np[i] == expected
    # les trois couleurs de la roue sont bien distinctes entre elles
    assert len({leds.WHEEL_COLORS[c] for c in ("red", "black", "green")}) == 3


def test_ball_stops_on_result():
    app = fresh()
    run(app, 2000)
    app.game.draw_number = lambda: 13
    start = app.ball_pos
    press(app, "spin")
    assert app.state == M.SPIN
    assert app.spin_total == roulette.spin_steps(start, 13)
    run(app, roulette.max_spin_ms() + 300)
    assert app.state == M.RESULT
    assert app.ball_pos == 13 and app.screen.ball == 13 and app.ring.ball == 13
    # tour suivant : la bille repart de la ou elle s'est arretee
    run(app, config.RESULT_SHOW_MS + 300)
    assert app.state == M.BET
    app.game.draw_number = lambda: 5
    press(app, "spin")
    assert app.spin_total == roulette.spin_steps(13, 5)


def test_screen_and_ring_ball_always_together():
    app = fresh()
    run(app, 2000)
    press(app, "spin")
    seen = 0
    while app.state == M.SPIN:
        run(app, 5)
        if app.state == M.SPIN:
            assert app.screen.ball == app.ring.ball == app.ball_pos
            seen += 1
    assert seen > 10
    assert app.screen.ball == app.ring.ball == app.ball_pos == app.result


def test_ring_result_animation():
    config.RING_BLINK_MS = 200                      # valeur connue pour le test
    win_color = leds.WHEEL_COLORS[color_of(13)]
    ring = leds.Ring(config.PIN_RING)
    ring.set_brightness(1.0)
    ring.set_ball(13)                               # case gagnante
    ring.set_mode(leds.RESULT, 0, win_color, True)  # le joueur a gagne

    def wheel_with_ball(on):
        out = []
        for i in range(config.RING_COUNT):
            if i == 13:
                out.append(ring._scaled(leds.GOLD if on else leds.WHEEL_COLORS[color_of(13)]))
            else:
                out.append(ring._scaled(leds.WHEEL_COLORS[color_of(i)]))
        return out

    def pixels():
        return [ring.np[i] for i in range(config.RING_COUNT)]

    ring.update(0)
    assert pixels() == wheel_with_ball(True)        # la case gagnante est doree
    ring.update(200)
    assert pixels() == wheel_with_ball(False)       # puis reprend sa couleur : elle clignote
    ring.update(800)                                # gain : tout l'anneau clignote
    assert pixels() == [ring._scaled(win_color)] * config.RING_COUNT
    ring.update(1000)
    assert pixels() == [(0, 0, 0)] * config.RING_COUNT
    ring.update(3200)                               # ensuite la roue reste
    assert pixels() == wheel_with_ball(True)
    # defaite : pas de clignotement de tout l'anneau
    ring.set_mode(leds.RESULT, 0, win_color, False)
    ring.update(1000)
    assert pixels() == wheel_with_ball(False)


def test_menu_navigation():
    app = fresh()
    run(app, 2000)
    press(app, "next")
    assert app.game.chip == 25
    press(app, "select")
    assert app.active_row == M.ROW_BET
    press(app, "next")
    assert app.game.bet_name() == "BLACK"
    press(app, "prev", hold=1500)        # maintenu : repetition automatique
    assert app.game.bet_index != 1


def test_cannot_overbet():
    app = fresh()
    run(app, 2000)
    app.game.balance = 5
    press(app, "spin")
    assert app.state == M.BET and app.game.balance == 5


def test_light_fault_and_recovery():
    app = fresh()
    run(app, 2000)
    ADC.reading = 0
    run(app, config.LIGHT_FAULT_MS + 500)
    assert app.faults.has("LIGHT")
    ADC.reading = 30000
    run(app, config.LIGHT_RECOVER_MS + 800)
    assert not app.faults.has("LIGHT")


def test_screen_absent_then_recovers():
    SPI.present = False
    Pin.levels.clear()
    app = M.App()
    assert app.state == M.ERROR and app.faults.has("SCREEN")
    SPI.present = True
    run(app, config.ERROR_RETRY_MS + 500)
    assert app.state in (M.BOOT, M.BET) and not app.faults.has("SCREEN")
    run(app, 2500)
    assert app.state == M.BET


def test_screen_id_read_slow_then_full_speed():
    SPI.read_baudrates.clear()
    app = fresh()
    assert app.state == M.BOOT                 # l'ecran a bien ete reconnu
    assert SPI.read_baudrates and max(SPI.read_baudrates) <= 6_000_000
    assert app.screen.tft.spi.baudrate == config.TFT_BAUDRATE


def test_sleep_and_wake():
    app = fresh()
    run(app, config.PIR_WARMUP_MS + 1000)      # le PIR est pret
    assert app.state in (M.BET, M.SLEEP)
    run(app, config.SLEEP_TIMEOUT_MS + 2000)
    assert app.state == M.SLEEP
    Pin.levels[config.PIN_PIR] = 1             # quelqu'un s'approche
    run(app, 300)
    assert app.state == M.BET


def test_wake_with_spin_does_not_bet():
    app = fresh()
    run(app, 2000 + config.SLEEP_TIMEOUT_MS + 1000)
    assert app.state == M.SLEEP
    press(app, "spin")                         # ce bouton sert seulement a reveiller
    assert app.state == M.BET and app.game.balance == config.START_BALANCE
    press(app, "spin")                         # le prochain appui lance bien le tour
    assert app.state == M.SPIN


def test_exception_recovery_refunds():
    app = fresh()
    run(app, 2000)
    press(app, "spin")
    assert app.state == M.SPIN
    app.screen.set_ball = lambda n: 1 / 0      # on simule une panne en plein tour
    run(app, 1000)
    assert app.state == M.ERROR and app.game.balance == 500
    run(app, config.ERROR_RETRY_MS + 3000)
    assert app.state == M.BET


def test_game_over_and_new_game():
    app = fresh()
    run(app, 2000)
    app.game.balance = 10
    app.game.draw_number = lambda: 0           # le zero fait perdre le ROUGE
    press(app, "spin")
    run(app, roulette.max_spin_ms() + config.RESULT_SHOW_MS + 500)
    assert app.state == M.GAMEOVER and app.game.balance == 0
    press(app, "spin", hold=config.LONG_PRESS_MS + 200)
    assert app.state == M.BET and app.game.balance == config.START_BALANCE


def test_game_over_sleeps_and_wakes_to_game_over():
    app = fresh()
    run(app, 2000)
    app.game.balance = 10
    app.game.draw_number = lambda: 0
    press(app, "spin")
    run(app, roulette.max_spin_ms() + config.RESULT_SHOW_MS + 500)
    assert app.state == M.GAMEOVER
    run(app, config.SLEEP_TIMEOUT_MS)
    assert app.state == M.SLEEP
    press(app, "next")                         # reveil : on retrouve l'ecran GAME OVER
    assert app.state == M.GAMEOVER
    press(app, "spin", hold=config.LONG_PRESS_MS + 200)
    assert app.state == M.BET and app.game.balance == config.START_BALANCE


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK ", name)

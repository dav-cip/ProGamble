"""Tests de la logique du jeu (a lancer sur PC : python3 tests/test_roulette.py)."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import config
from roulette import Game, BETS, WHEEL, WHEEL_SIZE, color_of, label_of, wheel_index


def bet_of_number(label):
    """Position dans le menu de la mise 'numero' dont l'etiquette est label."""
    return BETS.index(("number", wheel_index(label)))


def test_wheel_table():
    assert WHEEL_SIZE == 24 == config.RING_COUNT
    labels = [label for label, _ in WHEEL]
    assert len(set(labels)) == 24
    assert set(labels) == {"0", "00"} | {str(n) for n in range(1, 23)}
    colors = [color for _, color in WHEEL]
    assert colors.count("red") == 11 and colors.count("black") == 11 and colors.count("green") == 2
    for label, color in WHEEL:
        if label in ("0", "00"):
            assert color == "green"
        else:
            assert color == ("red" if int(label) % 2 == 1 else "black")


def test_wheel_layout():
    zero, double_zero = wheel_index("0"), wheel_index("00")
    assert abs(zero - double_zero) == 12            # face a face sur l'anneau
    lo, hi = sorted((zero, double_zero))
    # entre les deux verts, les couleurs alternent (dans les deux moities de la roue)
    for i in list(range(lo + 1, hi - 1)) + list(range(hi + 1, WHEEL_SIZE - 1)):
        assert color_of(i) != color_of(i + 1)


def test_colors_and_labels():
    assert color_of(wheel_index("0")) == "green" and color_of(wheel_index("00")) == "green"
    assert color_of(wheel_index("1")) == "red" and color_of(wheel_index("2")) == "black"
    assert color_of(wheel_index("21")) == "red" and color_of(wheel_index("22")) == "black"
    assert label_of(0) == "0" and label_of(12) == "00"


def test_payouts():
    g = Game()
    g.bet_index = 0                                      # ROUGE
    assert g.start_spin() and g.balance == 490
    won, net = g.finish_spin(wheel_index("1"))           # 1 est rouge
    assert won and net == 10 and g.balance == 510
    g.bet_index = 1                                      # NOIR
    g.start_spin()
    won, net = g.finish_spin(wheel_index("1"))
    assert not won and net == -10 and g.balance == 500
    g.bet_index = bet_of_number("17")                    # un numero : x22
    g.start_spin()
    won, net = g.finish_spin(wheel_index("17"))
    assert won and net == 210 and g.balance == 710
    g.bet_index = 2                                      # VERT : x11
    g.start_spin()
    won, net = g.finish_spin(wheel_index("00"))
    assert won and net == 100 and g.balance == 810


def test_zero_and_double_zero():
    g = Game()
    for label in ("0", "00"):
        g.bet_index = 0                                  # ROUGE perd sur le vert
        assert not g.wins(wheel_index(label))
        g.bet_index = 1                                  # NOIR perd sur le vert
        assert not g.wins(wheel_index(label))
        g.bet_index = 2                                  # VERT gagne sur les deux
        assert g.wins(wheel_index(label))
    assert not g.wins(wheel_index("5"))                  # VERT perd sur un numero
    g.bet_index = 0
    assert not g.wins(wheel_index("2"))                  # ROUGE perd sur un noir
    assert g.wins(wheel_index("3"))


def test_number_bet_only_exact():
    g = Game()
    g.bet_index = bet_of_number("00")
    assert g.wins(wheel_index("00")) and not g.wins(wheel_index("0"))
    g.bet_index = bet_of_number("7")
    assert g.wins(wheel_index("7")) and not g.wins(wheel_index("8"))


def test_equal_expected_return():
    g = Game()
    for i in range(len(BETS)):
        g.bet_index = i
        assert len(g.bet_cells()) * g.multiplier() == 22        # 22/24 = 91,7 % pour toutes


def test_bet_names():
    g = Game()
    names = []
    for i in range(len(BETS)):
        g.bet_index = i
        names.append(g.bet_name())
    assert names[:5] == ["RED", "BLACK", "GREEN", "NUMBER 0", "NUMBER 00"]
    assert names[5] == "NUMBER 1" and names[-1] == "NUMBER 22"


def test_cannot_overbet():
    g = Game()
    g.balance = 5
    assert g.is_broke() and not g.can_afford()
    assert not g.start_spin() and g.balance == 5         # rien n'est retire
    g.balance = 15
    g.change_chip(1)                                     # jeton 25
    assert not g.start_spin()
    g.change_chip(-1)                                    # jeton 10
    assert g.start_spin() and g.balance == 5


def test_history_and_cancel():
    g = Game()
    for n in range(20):
        g.start_spin()
        g.finish_spin(n % WHEEL_SIZE)
    assert len(g.history) == config.HISTORY_SIZE and g.history[0] == 19
    g.start_spin()
    before = g.balance
    g.cancel_spin()
    assert g.balance == before + 10


def test_random_distribution():
    g = Game()
    seen = set()
    for _ in range(20000):
        n = g.draw_number()
        assert 0 <= n < WHEEL_SIZE
        seen.add(n)
    assert seen == set(range(WHEEL_SIZE))                # toutes les cases sortent


def test_bet_cells():
    g = Game()
    g.bet_index = 0
    assert len(g.bet_cells()) == 11
    g.bet_index = 1
    assert len(g.bet_cells()) == 11
    g.bet_index = 2
    assert g.bet_cells() == {wheel_index("0"), wheel_index("00")}
    g.bet_index = bet_of_number("17")
    assert g.bet_cells() == {wheel_index("17")}


def test_menu():
    assert len(BETS) == 27                               # 3 groupes + 24 numeros
    g = Game()
    g.bet_index = 26
    g.change_bet(1)
    assert g.bet_index == 0                              # revient au debut
    g.change_bet(-1)
    assert g.bet_index == 26


def test_spin_steps_stop_on_target():
    from roulette import spin_steps
    for start in range(WHEEL_SIZE):
        for target in range(WHEEL_SIZE):
            steps = spin_steps(start, target)
            assert (start + steps) % WHEEL_SIZE == target       # la bille s'arrete sur le resultat
            assert WHEEL_SIZE <= steps < 2 * WHEEL_SIZE         # au moins un tour complet


def test_spin_interval_slows_down():
    from roulette import spin_interval, spin_duration_ms, max_spin_ms
    for total in (24, 30, 47):
        waits = [spin_interval(i, total) for i in range(total)]
        assert waits[0] == config.SPIN_MIN_INTERVAL_MS
        assert waits == sorted(waits)                           # ne fait que ralentir
        assert waits[-1] <= config.SPIN_MAX_INTERVAL_MS
    assert 2000 <= spin_duration_ms(24) <= max_spin_ms() <= 8000   # duree du tour : quelques secondes


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK ", name)
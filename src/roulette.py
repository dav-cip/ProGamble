"""
roulette.py - Logique du jeu (aucun materiel ici, donc testable sur PC).

REGLES (roue de 24 cases : 0, 00 et les numeros 1 a 22) :
  - ROUGE / NOIR : 11 cases chacune, mise x2 (la mise est rendue + 1 fois la mise)
  - VERT         : les 2 cases 0 et 00, mise x11
  - Un NUMERO    : 1 case, mise x22
  - Le 0 et le 00 ne sont ni rouge ni noir : une mise ROUGE ou NOIR perd sur eux.
Toutes les mises ont le meme retour moyen : 11/24 x 2 = 2/24 x 11 = 1/24 x 22 = 91,7 %.

La roue est NOTRE propre roue de 24 cases : on ne peut pas copier l'ordre d'une vraie roulette
(il est fait pour 37 cases). On garde les memes regles de construction : couleurs en alternance
(impair = rouge, pair = noir), numeros voisins bien separes, 0 et 00 face a face (12 cases d'ecart).
La mise est retiree au debut du tour. Si on gagne, on recoit mise x multiplicateur.

Une case est identifiee par son INDEX de roue (0 a 23) : c'est aussi le numero de la DEL
de l'anneau. L'etiquette affichee ("0", "00", "17"...) vient de la table WHEEL.
"""
import random
import config

# La roue : l'index est la position sur l'anneau (numero de la DEL).
# Chaque case est (etiquette affichee, couleur). Une seule source de verite : l'ecran,
# l'anneau et le jeu lisent tous cette table.
WHEEL = (
    ("0", "green"), ("17", "red"), ("6", "black"), ("3", "red"), ("20", "black"), ("9", "red"),
    ("14", "black"), ("1", "red"), ("18", "black"), ("13", "red"), ("4", "black"), ("21", "red"),
    ("00", "green"), ("10", "black"), ("5", "red"), ("22", "black"), ("15", "red"), ("8", "black"),
    ("19", "red"), ("12", "black"), ("7", "red"), ("16", "black"), ("11", "red"), ("2", "black"),
)
WHEEL_SIZE = len(WHEEL)
_INDEX_OF = {WHEEL[i][0]: i for i in range(len(WHEEL))}

CHIPS = config.CHIPS

# Multiplicateurs totaux (mise comprise)
MULT_COLOR = 2          # rouge ou noir : 11 cases sur 24
MULT_GREEN = 11         # vert : 2 cases sur 24
MULT_NUMBER = 22        # un numero : 1 case sur 24


def color_of(index):
    """Retourne 'green', 'red' ou 'black' pour un index de roue (0 a 23)."""
    return WHEEL[index][1]


def label_of(index):
    """Retourne l'etiquette affichee ("0", "00", "17"...) d'un index de roue."""
    return WHEEL[index][0]


def wheel_index(label):
    """Retourne l'index de roue d'une etiquette ("00" -> 12)."""
    return _INDEX_OF[label]


# Liste de toutes les mises possibles, dans l'ordre du menu :
# ROUGE, NOIR, VERT puis 0, 00, 1, 2 ... 22 (ordre numerique, pas l'ordre de la roue).
# Pour une mise "number", le 2e element est l'INDEX de roue de la case.
_MENU_LABELS = ["0", "00"] + [str(n) for n in range(1, 23)]
BETS = [("red", None), ("black", None), ("green", None)] + [
    ("number", wheel_index(label)) for label in _MENU_LABELS]


# ----- animation de la bille : calculs purs (testables sur PC) -----
def spin_steps(start, target):
    """
    Nombre de pas pour que la bille parte de la case 'start' et s'arrete sur la case 'target',
    avec au moins config.SPIN_MIN_TURNS tour(s) complet(s). Verifie : (start + pas) % 24 == target.
    """
    return WHEEL_SIZE * config.SPIN_MIN_TURNS + (target - start) % WHEEL_SIZE


def spin_interval(step, total):
    """Attente (ms) apres le pas numero 'step' (0 a total-1) : elle grandit comme le carre de step / total."""
    ratio = step / total
    return config.SPIN_MIN_INTERVAL_MS + int(
        (config.SPIN_MAX_INTERVAL_MS - config.SPIN_MIN_INTERVAL_MS) * ratio * ratio)


def spin_duration_ms(total):
    """Duree (ms) entre le premier et le dernier pas d'un tour de 'total' pas."""
    return sum(spin_interval(i, total) for i in range(total - 1))


def max_spin_ms():
    """Duree du tour le plus long possible (sert aux tests)."""
    return max(spin_duration_ms(WHEEL_SIZE * config.SPIN_MIN_TURNS + k) for k in range(WHEEL_SIZE))


class Game:
    """Etat d'une partie : solde, jeton, mise choisie, historique. Aucun materiel ici."""

    def __init__(self):
        """Cree une partie neuve (voir reset())."""
        self.balance = 0
        self.chip_index = 0
        self.bet_index = 0
        self.history = []      # tirages (index de roue), le plus recent en premier
        self.stake = 0         # mise du tour en cours
        self.reset()

    def reset(self):
        """Nouvelle partie : 500 points, historique vide."""
        self.balance = config.START_BALANCE
        self.chip_index = 0
        self.bet_index = 0
        self.history = []
        self.stake = 0

    # ----- choix du jeton et de la mise -----
    @property
    def chip(self):
        """Valeur du jeton choisi (10, 25, 50 ou 100)."""
        return CHIPS[self.chip_index]

    def change_chip(self, step):
        """Jeton suivant (+1) ou precedent (-1), en boucle."""
        self.chip_index = (self.chip_index + step) % len(CHIPS)

    def change_bet(self, step):
        """Mise suivante (+1) ou precedente (-1) dans la liste BETS, en boucle."""
        self.bet_index = (self.bet_index + step) % len(BETS)

    @property
    def bet(self):
        """Mise choisie : (type, index de case) ex: ("red", None) ou ("number", 12)."""
        return BETS[self.bet_index]

    def bet_name(self):
        """Texte de la mise pour l'ecran : RED, BLACK, GREEN ou NUMBER 17."""
        kind, index = self.bet
        if kind == "red":
            return "RED"
        if kind == "black":
            return "BLACK"
        if kind == "green":
            return "GREEN"
        return "NUMBER %s" % label_of(index)

    def bet_color(self):
        """Couleur de la mise : 'red', 'black' ou 'green' (un numero a la couleur de sa case)."""
        kind, index = self.bet
        if kind == "number":
            return color_of(index)
        return kind

    def bet_cells(self):
        """Ensemble des index de roue concernes par la mise (pour les surligner)."""
        kind, index = self.bet
        if kind == "number":
            return {index}
        return {i for i in range(WHEEL_SIZE) if color_of(i) == kind}

    def multiplier(self):
        """Multiplicateur total (mise comprise) si la mise gagne."""
        kind, _ = self.bet
        if kind in ("red", "black"):
            return MULT_COLOR
        if kind == "green":
            return MULT_GREEN
        return MULT_NUMBER

    # ----- deroulement d'un tour -----
    def can_afford(self):
        """Vrai si le joueur a assez de points pour le jeton choisi."""
        return self.balance >= self.chip

    def is_broke(self):
        """Vrai si le joueur ne peut plus payer meme le plus petit jeton."""
        return self.balance < CHIPS[0]

    def start_spin(self):
        """Retire la mise. Retourne False (sans rien retirer) si le solde est insuffisant."""
        if not self.can_afford():
            return False
        self.stake = self.chip
        self.balance -= self.stake
        return True

    def cancel_spin(self):
        """Rembourse la mise (ex: erreur pendant le tour)."""
        self.balance += self.stake
        self.stake = 0

    def draw_number(self):
        """Tirage aleatoire d'une case : retourne un index de roue de 0 a 23."""
        return random.randrange(WHEEL_SIZE)

    def wins(self, index):
        """Vrai si la mise gagne quand la bille s'arrete sur la case 'index'."""
        kind, bet_index = self.bet
        if kind == "number":
            return index == bet_index
        return color_of(index) == kind          # rouge, noir ou vert (0 et 00)

    def finish_spin(self, index):
        """
        Calcule le resultat du tour (index = case sortie).
        Retourne (gagne, gain_net) : gain_net est positif si gagne, negatif sinon.
        """
        stake = self.stake
        won = self.wins(index)
        payout = stake * self.multiplier() if won else 0
        self.balance += payout
        self.stake = 0
        self.history.insert(0, index)
        del self.history[config.HISTORY_SIZE:]
        return won, payout - stake
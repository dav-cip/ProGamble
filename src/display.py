"""
display.py - Interface du jeu sur l'ecran 320 x 240 (paysage).

Disposition (en pixels, y = ligne du haut) :
    0-15   bandeau titre  (+ avertissement a droite en cas de panne)
   20-36   POINTS (solde) a gauche, lumiere et PIR a droite
   40-59   rangee des JETONS (10 / 25 / 50 / 100)
   63-81   rangee de la MISE choisie
   86-149  roue de 24 cases en U : 2 rangees de 12 (rouge / noir / vert)
  158-212  dernier tirage (gauche) et historique (droite)
  216-239  barre de message : SPINNING / WIN / LOSE ...
On ne redessine que la zone qui change (rapide, pas de scintillement).
"""
from machine import Pin, SPI, PWM
import config
from ili9341 import ILI9341, color565
from roulette import WHEEL_SIZE, color_of, label_of

# ----- couleurs -----
C_FELT = color565(0, 70, 36)        # tapis vert fonce
C_GOLD = color565(255, 205, 0)
C_HEADER = color565(212, 175, 55)
C_WHITE = color565(255, 255, 255)
C_BLACK = color565(15, 15, 15)
C_RED = color565(200, 25, 25)
C_GREEN = color565(0, 140, 70)
C_GREY = color565(170, 170, 170)
C_PANEL = color565(0, 45, 24)
C_BLUE = color565(30, 70, 200)
C_ORANGE = color565(255, 140, 0)

_CELL_COLORS = {"red": C_RED, "black": C_BLACK, "green": C_GREEN}

# Jetons : (couleur du jeton, couleur du texte)
_CHIP_STYLE = (
    (color565(190, 190, 190), C_BLACK),
    (C_RED, C_WHITE),
    (C_BLUE, C_WHITE),
    (C_BLACK, C_GOLD),
)

# Rangee active : celle que PREV / NEXT modifient (le jeton ou la mise)
ROW_CHIP, ROW_BET = "chip", "bet"

# Types de message de la barre du bas (le type choisit les couleurs)
MSG_INFO, MSG_SPIN, MSG_WIN, MSG_LOSE, MSG_WARN, MSG_ERROR = "info", "spin", "win", "lose", "warn", "error"

# Messages : (fond, texte)
_STATUS_STYLE = {
    MSG_INFO: (color565(60, 60, 60), C_WHITE),
    MSG_SPIN: (C_BLUE, C_WHITE),
    MSG_WIN: (color565(0, 170, 60), C_WHITE),
    MSG_LOSE: (C_RED, C_WHITE),
    MSG_WARN: (C_ORANGE, C_BLACK),
    MSG_ERROR: (color565(150, 0, 0), C_WHITE),
}

# ----- positions (en pixels) -----
SCREEN_W = 320
HEADER_H = 16                        # bandeau titre
WARN_X, WARN_W = 230, 90             # zone d'avertissement, a droite du bandeau

# Lignes (y du haut de chaque zone)
Y_POINTS, Y_CHIPS, Y_BET, Y_BOTTOM, Y_STATUS = 20, 40, 63, 158, 216
Y_SPLASH, SPLASH_H = 90, 60          # bande centrale de l'ecran de bienvenue

# Solde et capteurs
X_POINTS_LABEL, X_POINTS_VALUE = 6, 60
X_ENV = 236                          # LUM et PIR (alignes a droite)

# Rangees JETONS et MISE : etiquette a gauche, contenu a partir de X_ROW
X_ROW_LABEL = 2
X_ROW = 66
CHIP_W, CHIP_H, CHIP_STEP = 56, 20, 62   # un jeton et l'espacement entre deux jetons
BET_ROW_H = 20
SWATCH_W, SWATCH_H = 22, 16          # pastille de couleur de la mise
X_BET_NAME = 94
X_BET_PAYS = 252                     # "PAYS Xn", a droite

# Roue de 24 cases : 2 rangees de 12
GRID_Y = 86
GRID_X0 = 4                          # 12 colonnes x 26 px = 312 px (marge de 4 px de chaque cote)
GRID_COLS = 12
CELL_W, CELL_H = 26, 32

# Dernier tirage (grande case) et historique (petites cases)
X_LAST, Y_LAST_BOX = 6, 168
LAST_W, LAST_H = 72, 44
X_HISTORY, Y_HISTORY = 90, 170
HISTORY_COLS = 8
HIST_W, HIST_H = 26, 20
HIST_STEP_X, HIST_STEP_Y = 28, 22

STATUS_H = 24                        # barre de message du bas


class Backlight:
    """Retro-eclairage de l'ecran commande en PWM (sortie ANALOGIQUE/graduelle)."""

    def __init__(self, gpio):
        """gpio : broche du retro-eclairage, ou None s'il est branche directement sur 3V3."""
        self.pwm = None
        if gpio is not None:
            self.pwm = PWM(Pin(gpio), freq=5000, duty_u16=65535)

    def set_percent(self, pct):
        """Regle la luminosite de 0 a 100 % (rapport cyclique du PWM)."""
        if self.pwm is not None:
            pct = max(0, min(100, pct))
            self.pwm.duty_u16(int(pct * 65535 / 100))


class Screen:
    """Dessine toutes les parties de l'interface (une methode draw_xxx par zone de l'ecran)."""

    def __init__(self, tft):
        """tft : le pilote ILI9341 deja initialise."""
        self.tft = tft
        self.sel = set()       # cases surlignees en jaune (la mise)
        self.ball = None       # case surlignee en blanc (la bille)

    # ---------- outil commun ----------
    def _centered_text(self, text, x, y, w, h, fg, bg, scale=1):
        """Ecrit 'text' centre (horizontalement et verticalement) dans le rectangle x, y, w, h.
        Une lettre mesure 8 x scale pixels."""
        tw, th = len(text) * 8 * scale, 8 * scale
        self.tft.text(text, x + (w - tw) // 2, y + (h - th) // 2, fg, bg, scale)

    # ---------- ecrans complets ----------
    def draw_splash(self):
        """Ecran de bienvenue (etat BOOT)."""
        tft = self.tft
        tft.fill_screen(C_FELT)
        tft.fill_rect(0, Y_SPLASH, SCREEN_W, SPLASH_H, C_PANEL)
        tft.text("ESP32 ROULETTE", 48, 98, C_GOLD, C_PANEL, 2)
        tft.text("POINTS GAME", 80, 122, C_WHITE, C_PANEL, 2)
        tft.text("STARTING...", 120, 190, C_GREY, C_FELT, 1)

    def draw_sleep(self):
        """Ecran de veille (etat SLEEP)."""
        tft = self.tft
        tft.fill_screen(C_BLACK)
        tft.text("ESP32 ROULETTE", 48, 90, C_GOLD, C_BLACK, 2)
        tft.text("SLEEPING...", 80, 125, C_GREY, C_BLACK, 2)
        tft.text("MOVE OR PRESS A BUTTON", 68, 165, C_GREY, C_BLACK, 1)

    def draw_all(self, game, active_row, light_pct, pir_text, warning):
        """Redessine tout l'ecran de jeu."""
        tft = self.tft
        tft.fill_screen(C_FELT)
        self.draw_header(warning)
        self.draw_points(game.balance)
        self.draw_env(light_pct, pir_text)
        self.draw_chips(game.chip_index, active_row == ROW_CHIP)
        self.draw_bet(game, active_row == ROW_BET)
        self.sel = set()
        self.ball = None
        for n in range(WHEEL_SIZE):
            self.draw_cell(n)
        self.set_selection(game.bet_cells())
        self.draw_last_result(game.history[0] if game.history else None)
        self.draw_history(game.history)

    # ---------- bandeau ----------
    def draw_header(self, warning=""):
        """Bandeau du haut : titre et avertissement de panne eventuel."""
        tft = self.tft
        tft.fill_rect(0, 0, SCREEN_W, HEADER_H, C_HEADER)
        tft.text("ESP32 ROULETTE - POINTS GAME", 4, 4, C_BLACK, C_HEADER, 1)
        self.draw_warning(warning)

    def draw_warning(self, text):
        """Affiche (fond rouge) ou efface l'avertissement de panne a droite du bandeau."""
        tft = self.tft
        if text:
            tft.fill_rect(WARN_X, 0, WARN_W, HEADER_H, C_RED)
            tft.text(text, WARN_X + 2, 4, C_WHITE, C_RED, 1)
        else:
            tft.fill_rect(WARN_X, 0, WARN_W, HEADER_H, C_HEADER)

    # ---------- informations ----------
    def draw_points(self, balance):
        """Affiche le solde de points."""
        tft = self.tft
        tft.text("POINTS", X_POINTS_LABEL, Y_POINTS + 4, C_WHITE, C_FELT, 1)
        tft.text("%-6d" % balance, X_POINTS_VALUE, Y_POINTS, C_GOLD, C_FELT, 2)

    def draw_env(self, light_pct, pir_text):
        """Affiche les deux capteurs : LUM (photoresistance, %) et PIR (WAIT/BAD/ON/OFF)."""
        tft = self.tft
        lum = "--" if light_pct is None else "%d" % light_pct
        tft.text("LUM %3s%%" % lum, X_ENV, Y_POINTS, C_GREY, C_FELT, 1)
        tft.text("PIR %-4s" % pir_text, X_ENV, Y_POINTS + 9, C_GREY, C_FELT, 1)

    # ---------- jetons et mise ----------
    def draw_chips(self, chip_index, active):
        """Rangee des 4 jetons ; le jeton choisi est encadre, '>' marque la rangee active."""
        tft = self.tft
        label_color = C_GOLD if active else C_GREY
        tft.text(">CHIP" if active else " CHIP", X_ROW_LABEL, Y_CHIPS + 6, label_color, C_FELT, 1)
        for i, value in enumerate(config.CHIPS):
            x = X_ROW + i * CHIP_STEP
            bg, fg = _CHIP_STYLE[i]
            tft.fill_rect(x - 2, Y_CHIPS - 1, CHIP_W + 4, CHIP_H + 2, C_FELT)   # efface l'ancien cadre
            tft.fill_rect(x, Y_CHIPS, CHIP_W, CHIP_H, bg)
            self._centered_text(str(value), x, Y_CHIPS, CHIP_W, CHIP_H, fg, bg, 2)
            if i == chip_index:
                tft.rect(x - 2, Y_CHIPS - 1, CHIP_W + 4, CHIP_H + 2, C_GOLD if active else C_WHITE, 2)

    def draw_bet(self, game, active):
        """Rangee de la mise : pastille de couleur, nom de la mise et multiplicateur."""
        tft = self.tft
        tft.fill_rect(0, Y_BET, SCREEN_W, BET_ROW_H, C_FELT)
        tft.text(">BET" if active else " BET", X_ROW_LABEL, Y_BET + 6, C_GOLD if active else C_GREY, C_FELT, 1)
        swatch = _CELL_COLORS[game.bet_color()]
        tft.fill_rect(X_ROW, Y_BET + 1, SWATCH_W, SWATCH_H, swatch)
        tft.rect(X_ROW, Y_BET + 1, SWATCH_W, SWATCH_H, C_WHITE, 1)
        tft.text(game.bet_name(), X_BET_NAME, Y_BET + 1, C_WHITE, C_FELT, 2)
        tft.text("PAYS X%d" % game.multiplier(), X_BET_PAYS, Y_BET + 6, C_GREY, C_FELT, 1)

    # ---------- grille ----------
    def _geometry(self, i):
        """Case i (0 a 23) -> (x, y, largeur, hauteur). Roue en U : rangee du haut de gauche a
        droite (DEL 0 a 11), rangee du bas de droite a gauche (DEL 12 a 23). La DEL 23 est sous la DEL 0."""
        if i < GRID_COLS:
            col, row = i, 0
        else:
            col, row = 2 * GRID_COLS - 1 - i, 1
        return GRID_X0 + col * CELL_W, GRID_Y + row * CELL_H, CELL_W, CELL_H

    def draw_cell(self, n):
        """Dessine la case n de la roue (couleur, etiquette, cadre blanc = bille, jaune = mise)."""
        tft = self.tft
        x, y, w, h = self._geometry(n)
        color = _CELL_COLORS[color_of(n)]
        tft.fill_rect(x, y, w, h, C_FELT)
        tft.fill_rect(x + 1, y + 1, w - 2, h - 2, color)
        self._centered_text(label_of(n), x, y, w, h, C_WHITE, color)
        if n == self.ball:
            tft.rect(x, y, w, h, C_WHITE, 2)
        elif n in self.sel:
            tft.rect(x, y, w, h, C_GOLD, 2)

    def set_selection(self, cells):
        """Surligne en jaune les cases de la mise."""
        new = set(cells)
        changed = self.sel ^ new
        self.sel = new
        for n in changed:
            self.draw_cell(n)

    def set_ball(self, n):
        """Surligne en blanc la case de la 'bille' (None pour l'enlever)."""
        old = self.ball
        self.ball = n
        if old is not None and old != n:
            self.draw_cell(old)
        if n is not None:
            self.draw_cell(n)

    # ---------- resultat et historique ----------
    def draw_last_result(self, number):
        """Grande case du dernier tirage (None = pas encore de tirage)."""
        tft = self.tft
        tft.text("LAST", X_LAST, Y_BOTTOM, C_WHITE, C_FELT, 1)
        if number is None:
            tft.fill_rect(X_LAST, Y_LAST_BOX, LAST_W, LAST_H, C_PANEL)
            tft.text("--", X_LAST + 12, Y_LAST_BOX + 10, C_GREY, C_PANEL, 3)
            return
        color = _CELL_COLORS[color_of(number)]
        tft.fill_rect(X_LAST, Y_LAST_BOX, LAST_W, LAST_H, color)
        self._centered_text(label_of(number), X_LAST, Y_LAST_BOX, LAST_W, LAST_H, C_WHITE, color, 3)

    def draw_history(self, history):
        """Petites cases des derniers tirages (le plus recent en premier, 8 par rangee)."""
        tft = self.tft
        tft.text("HISTORY", X_HISTORY, Y_BOTTOM, C_WHITE, C_FELT, 1)
        for i in range(config.HISTORY_SIZE):
            x = X_HISTORY + (i % HISTORY_COLS) * HIST_STEP_X
            y = Y_HISTORY + (i // HISTORY_COLS) * HIST_STEP_Y
            if i < len(history):
                n = history[i]
                color = _CELL_COLORS[color_of(n)]
                tft.fill_rect(x, y, HIST_W, HIST_H, color)
                self._centered_text(label_of(n), x, y, HIST_W, HIST_H, C_WHITE, color)
            else:
                tft.fill_rect(x, y, HIST_W, HIST_H, C_PANEL)

    # ---------- message ----------
    def draw_status(self, text, kind=MSG_INFO):
        """Barre de message du bas (20 caracteres max) ; 'kind' (MSG_xxx) choisit les couleurs."""
        bg, fg = _STATUS_STYLE[kind]
        self.tft.fill_rect(0, Y_STATUS, SCREEN_W, STATUS_H, bg)
        self._centered_text(text[:20], 0, Y_STATUS, SCREEN_W, STATUS_H, fg, bg, 2)


def create_screen():
    """Construit le SPI, le pilote et l'interface. Leve OSError si l'ecran est absent."""
    spi = None
    for bus_id in (1, 2):
        try:
            spi = SPI(bus_id, baudrate=config.TFT_INIT_BAUDRATE, polarity=0, phase=0,
                      sck=Pin(config.PIN_TFT_SCK), mosi=Pin(config.PIN_TFT_MOSI),
                      miso=Pin(config.PIN_TFT_MISO))
            break
        except (ValueError, OSError):
            spi = None
    if spi is None:
        raise OSError("SPI indisponible")
    try:
        tft = ILI9341(spi, Pin(config.PIN_TFT_CS, Pin.OUT), Pin(config.PIN_TFT_DC, Pin.OUT),
                      Pin(config.PIN_TFT_RST, Pin.OUT), madctl=config.TFT_MADCTL,
                      check_id=config.TFT_CHECK_ID)
    except Exception:
        spi.deinit()                      # on libere le bus avant la prochaine tentative
        raise
    spi.init(baudrate=config.TFT_BAUDRATE)    # ecran pret : on dessine a pleine vitesse
    return Screen(tft)

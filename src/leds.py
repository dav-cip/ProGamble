"""
leds.py - Anneau WS2812B (RING_COUNT DEL, 24 sur notre anneau) et DEL d'etat, animations non bloquantes.

Anneau : on choisit un MODE avec set_mode(), puis update(now) dessine les images
au bon rythme. L'intensite globale suit la lumiere ambiante et ne depasse jamais
RING_MAX_LEVEL (pour limiter le courant tire sur le 5 V).
"""
from machine import Pin
import neopixel
from time import ticks_diff, ticks_add
import config
from roulette import color_of

# Modes de l'anneau
OFF, BOOT, IDLE, READY, SPIN, RESULT, ERROR = range(7)

GOLD = (255, 170, 0)
# Couleurs de la roue : chaque DEL de l'anneau prend la couleur de sa case
WHEEL_COLORS = {"red": (255, 0, 0), "black": config.RING_BLACK_COLOR, "green": (0, 255, 0)}
_BOOT_COLORS = ((255, 0, 0), (0, 255, 0), (0, 0, 255))
_BLACK = (0, 0, 0)                  # DEL eteinte


class Ring:
    """Anneau de 24 DEL WS2812B. Un MODE (set_mode) decide de l'animation ; update() la joue."""

    def __init__(self, gpio):
        """gpio : broche DIN de l'anneau. L'anneau demarre eteint (mode OFF)."""
        self.np = neopixel.NeoPixel(Pin(gpio, Pin.OUT), config.RING_COUNT)
        self.n = config.RING_COUNT
        self.brightness = 1.0
        self.mode = OFF
        self.color = GOLD
        self.won = False
        self.ball = 0              # position de la bille doree (donnee par main.py)
        self._idx = 0
        self._start = 0
        self._next = 0
        self._dirty = True

    def _scaled(self, color, k=1.0):
        """Couleur (r, g, b) reduite par le plafond RING_MAX_LEVEL, la luminosite ambiante et k."""
        f = config.RING_MAX_LEVEL * self.brightness * k
        return (int(color[0] * f), int(color[1] * f), int(color[2] * f))

    def _fill(self, color):
        """Met toutes les DEL a la meme couleur (pas encore envoye : voir np.write())."""
        for i in range(self.n):
            self.np[i] = color

    def _wheel(self, ball=None):
        """Dessine la roue (chaque DEL a la couleur de sa case) et, si ball n'est pas None, la bille doree."""
        for i in range(self.n):
            self.np[i] = self._scaled(WHEEL_COLORS[color_of(i)])
        if ball is not None:
            self.np[ball % self.n] = self._scaled(GOLD)

    def set_brightness(self, value):
        """Regle l'intensite de l'anneau (0.1 a 1.0), selon la lumiere ambiante."""
        value = max(0.1, min(1.0, value))
        if abs(value - self.brightness) > 0.02:
            self.brightness = value
            self._dirty = True

    def set_mode(self, mode, now, color=None, won=False):
        """Choisit l'animation (OFF, BOOT, IDLE, READY, SPIN, RESULT, ERROR) et la repart a zero."""
        self.mode = mode
        self.color = color if color else GOLD
        self.won = won
        self._start = now
        self._next = now
        self._idx = 0
        self._dirty = True

    def set_ball(self, pos):
        """Place la bille doree sur la case pos (appele par main.py a chaque pas)."""
        self.ball = pos % self.n
        self._dirty = True

    # ----- une methode par mode : dessine UNE image et retourne l'attente (ms) avant la suivante -----
    def _frame_off(self, now):
        """Eteint : toutes les DEL noires."""
        self._fill(_BLACK)
        return 1000

    def _frame_boot(self, now):
        """Demarrage : tout l'anneau change de couleur (rouge, vert, bleu, ...)."""
        self._fill(self._scaled(_BOOT_COLORS[self._idx % 3]))
        self._idx += 1
        return 200

    def _frame_idle(self, now):
        """Veille : un seul point dore qui tourne lentement."""
        self._fill(_BLACK)
        self.np[self._idx % self.n] = self._scaled(GOLD, 0.5)
        self._idx += 1
        return 300

    def _frame_ready(self, now):
        """Mise : deux points dores opposes qui tournent."""
        self._fill(_BLACK)
        self.np[self._idx % self.n] = self._scaled(GOLD, 0.5)
        self.np[(self._idx + self.n // 2) % self.n] = self._scaled(GOLD, 0.5)
        self._idx += 1
        return 150

    def _frame_spin(self, now):
        """Rotation : la roue coloree et la bille doree (position donnee par set_ball())."""
        self._wheel(self.ball)
        return 1000                                      # redessine seulement quand set_ball() bouge

    def _frame_result(self, now):
        """Resultat : la case gagnante clignote ; en cas de gain, tout l'anneau clignote un moment."""
        elapsed = ticks_diff(now, self._start)
        on = (elapsed // config.RING_BLINK_MS) % 2 == 0
        if self.won and 700 <= elapsed < 3000:
            self._fill(self._scaled(self.color) if on else _BLACK)
        else:
            self._wheel()
            self.np[self.ball] = self._scaled(GOLD if on else WHEEL_COLORS[color_of(self.ball)])
        return 100

    def _frame_error(self, now):
        """Erreur : tout l'anneau clignote en rouge."""
        on = self._idx % 2 == 0
        self._fill(self._scaled((255, 0, 0)) if on else _BLACK)
        self._idx += 1
        return 400

    def update(self, now):
        """Appele a chaque tour de boucle : dessine l'image suivante seulement quand il est temps
        (ou si quelque chose a change). Ne bloque jamais."""
        if not self._dirty and ticks_diff(now, self._next) < 0:
            return
        # Meme ordre que OFF, BOOT, IDLE, READY, SPIN, RESULT, ERROR (voir range(7) plus haut)
        frames = (self._frame_off, self._frame_boot, self._frame_idle, self._frame_ready,
                  self._frame_spin, self._frame_result, self._frame_error)
        interval = frames[self.mode](now)
        self.np.write()                                  # envoie les couleurs aux DEL
        self._dirty = False
        self._next = ticks_add(now, interval)


class StatusLed:
    """DEL d'etat : sortie NUMERIQUE tout ou rien (allumee, eteinte ou clignotante)."""

    def __init__(self, gpio):
        """gpio : broche de la DEL. Elle demarre eteinte."""
        self.pin = Pin(gpio, Pin.OUT, value=0)
        self._period = 0           # 0 = pas de clignotement
        self._until = None         # fin d'un allumage temporaire
        self._next = 0
        self._state = 0

    def off(self):
        """Eteint la DEL et annule tout clignotement."""
        self._period = 0
        self._until = None
        self._set(0)

    def on(self, duration_ms=None, now=None):
        """Allume (pour 'duration_ms' ms si precise, avec 'now')."""
        self._period = 0
        self._until = ticks_add(now, duration_ms) if duration_ms else None
        self._set(1)

    def blink(self, period_ms):
        """Fait clignoter la DEL (periode complete en ms)."""
        self._period = period_ms
        self._until = None

    def _set(self, value):
        """Ecrit 0 ou 1 sur la broche et garde l'etat en memoire."""
        self._state = value
        self.pin.value(value)

    def update(self, now):
        """Appele a chaque tour : termine un allumage temporaire ou fait avancer le clignotement."""
        if self._until is not None and ticks_diff(now, self._until) >= 0:
            self.off()
        elif self._period and ticks_diff(now, self._next) >= 0:
            self._set(1 - self._state)
            self._next = ticks_add(now, self._period // 2)

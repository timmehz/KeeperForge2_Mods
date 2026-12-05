"""Makes the Void Orb mod's own art, from scratch: the orb, its trail, its burst, the ring on the floor, a spark and the spell's
picture (PNG).

Run it with any Python 3 (standard library only):  python make_art.py
It writes ..\\data\\EngineTextures\\VoidOrb_*.png. Nothing here comes from the game's own files.

All but the spell's picture are drawn by adding their light to what is behind them, so black shows nothing. An animation is
<name>0.png on, 32 pictures at most; 255 pixels a side at most.
"""
import math
import os
import struct
import zlib

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEXTURE_DIR = os.path.join(MOD, "data", "EngineTextures")
FRAMES = 16

VIOLET = (138, 44, 255)
MAGENTA = (255, 60, 214)
CYAN = (70, 226, 255)
WHITE = (255, 244, 255)


def noise(x, y, seed, period):
    """Smooth noise in 0..1 that repeats every `period` cells in x."""
    def h(ix, iy):
        n = ((ix % period) * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = h(x0, y0) * (1 - fx) + h(x0 + 1, y0) * fx
    b = h(x0, y0 + 1) * (1 - fx) + h(x0 + 1, y0 + 1) * fx
    return a * (1 - fy) + b * fy


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def lit(*parts):
    """Colors added together, each (color, amount)."""
    return tuple(sum(color[i] * amount for color, amount in parts) for i in range(3))


def bump(x, middle, width):
    return math.exp(-((x - middle) / width) ** 2)


def edge(r):
    """1 inside, fading to 0 at the picture's edge, so no square shows."""
    return max(0.0, min(1.0, (1.0 - r) / 0.18))


def write_texture(name, size, shade):
    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            u, v = (x + 0.5) / size * 2 - 1, (y + 0.5) / size * 2 - 1
            raw += bytes(max(0, min(255, round(c))) for c in shade(u, v))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(os.path.join(TEXTURE_DIR, name + ".png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def orb(u, v, t):
    """A hole with a burning rim, three arms of light falling into it. t goes round from 0 to 1."""
    r = math.hypot(u, v)
    a = math.atan2(v, u)
    turn = a / math.tau
    # The rim, uneven and going round.
    flicker = noise((turn + t) * 8, 3.5, 1, 8) * 0.6 + noise((turn - 2 * t) * 16, 7.5, 2, 16) * 0.4
    rim = bump(r, 0.56 + 0.07 * (flicker - 0.5), 0.035 + 0.035 * flicker) * (0.25 + 1.2 * flicker)
    halo = bump(r, 0.56, 0.19) * (0.4 + 0.3 * flicker)
    # The arms: a third of a turn in the whole animation, so it goes on without a jump.
    winding = math.cos(3 * a + 7.5 * math.log(r + 0.05) + math.tau * t)
    arms = max(0.0, winding) ** 3 * max(0.0, min(1.0, (r - 0.16) / 0.14)) * max(0.0, min(1.0, (0.60 - r) / 0.12))
    # Tongues licking outwards.
    tongue = max(0.0, noise((turn - t) * 12, r * 5, 5, 12) - 0.45) * 1.8 * max(0.0, min(1.0, (r - 0.54) / 0.1))
    pulse = 0.85 + 0.15 * math.cos(math.tau * 2 * t)
    core = bump(r, 0.0, 0.075) * pulse
    color = lit((VIOLET, halo + 0.75 * arms + 0.8 * tongue * edge(r) ** 2), (MAGENTA, 0.55 * arms + 0.35 * rim), (CYAN, 0.95 * rim + 0.5 * core),
                (WHITE, 0.55 * rim * rim + 0.8 * core))
    return tuple(c * edge(r) for c in color)


def wisp(u, v, t):
    """A curl of smoke-like light that thins out from the first picture to the last."""
    r = math.hypot(u, v)
    a = math.atan2(v, u) + 2.6 * r + 1.8 * t
    turn = a / math.tau
    cloud = 0.6 * noise(turn * 4, r * 3.2 + t * 1.6, 11, 4) + 0.4 * noise(turn * 8, r * 6 - t * 2, 12, 8)
    body = max(0.0, cloud - 0.15 - 0.38 * t) * 3.2
    shape = math.exp(-(r / (0.42 + 0.30 * t)) ** 2)
    glow = body * shape * (1 - t) ** 0.6
    heart = bump(r, 0, 0.16) * (1 - t) ** 3
    color = lit((mix(MAGENTA, VIOLET, t * 1.5), 1.3 * glow), (CYAN, 0.55 * glow * (1 - t) + 0.6 * heart), (WHITE, 0.5 * heart))
    return tuple(c * edge(r) for c in color)


def burst(u, v, t):
    """Light rushing out from a flash, torn into threads as it goes."""
    r = math.hypot(u, v)
    turn = math.atan2(v, u) / math.tau
    front = 0.10 + 0.76 * (1 - (1 - t) ** 2.2)
    threads = 0.5 * noise(turn * 12, 2.5 + t, 21, 12) + 0.5 * noise(turn * 28, 5.5 + 2 * t, 22, 28)
    wave = bump(r, front * (0.92 + 0.16 * threads), 0.06 + 0.10 * t) * (0.3 + 1.5 * threads)
    inside = max(0.0, 1 - r / max(front, 0.01)) ** 0.6 * max(0.0, noise(turn * 10, r * 5 - 3 * t, 23, 10) - 0.35) * 1.8
    flash = math.exp(-(r / (0.34 - 0.2 * t)) ** 2) * max(0.0, 1 - 2.6 * t) ** 1.3
    fade = (1 - t) ** 1.15
    color = lit((VIOLET, (1.9 * inside + 0.9 * wave) * fade), (MAGENTA, (0.8 * inside + 0.7 * wave) * fade), (CYAN, 0.75 * wave * fade * (1 - 0.6 * t) + 0.5 * flash), (WHITE, 1.3 * flash))
    return tuple(c * edge(r) for c in color)


def ring(u, v):
    """A circle of signs, for the floor."""
    r = math.hypot(u, v)
    a = math.atan2(v, u)
    lines = bump(r, 0.88, 0.018) + bump(r, 0.62, 0.014) + 0.5 * bump(r, 0.57, 0.010)
    # Twelve signs between the lines, each of strokes on a grid of its own.
    place = (a / math.tau * 12) % 12
    sign = int(place)
    x, y = (place - sign) * 2 - 1, (r - 0.75) / 0.10
    strokes = 0.0
    if abs(y) < 1.0 and abs(x) < 0.72:
        bits = (sign * 2654435761 >> 7) & 0xFF
        for i, (ax, ay, bx, by) in enumerate(((-.5, -.8, -.5, .8), (.5, -.8, .5, .8), (-.5, -.8, .5, .8), (-.5, .8, .5, -.8),
                                              (-.5, 0, .5, 0), (-.5, .8, .5, .8), (0, -.8, 0, .8), (-.5, -.8, .5, -.8))):
            if bits >> i & 1 or i == sign % 8:
                dx, dy = bx - ax, by - ay
                along = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
                strokes = max(strokes, bump(math.hypot(x - ax - along * dx, y - ay - along * dy), 0, 0.15))
    # A star of seven points inside.
    star = 0.0
    for k in range(7):
        ta = math.tau * k / 7 + math.pi / 2
        star = max(star, bump(u * math.cos(ta) + v * math.sin(ta), 0.57 * math.cos(3 * math.pi / 7), 0.012) if r < 0.57 else 0.0)
    glow = 0.35 * bump(r, 0.75, 0.16)
    bright = lines + strokes + 0.7 * star
    color = lit((VIOLET, glow + 0.9 * bright), (CYAN, 0.65 * bright), (WHITE, 0.2 * bright * bright))
    return tuple(c * edge(r) for c in color)


def spark(u, v):
    """A star of four points."""
    r = math.hypot(u, v)
    points = math.exp(-abs(u) * 5 - abs(v) * 34) + math.exp(-abs(v) * 5 - abs(u) * 34)
    color = lit((VIOLET, 0.7 * math.exp(-(r / 0.34) ** 2)), (CYAN, 1.0 * points), (WHITE, 1.1 * math.exp(-(r / 0.09) ** 2) + 0.5 * points * points))
    return tuple(c * edge(r) for c in color)


def icon(u, v):
    """The spell's picture: the orb before a torn night sky, in a frame."""
    r = math.hypot(u, v)
    border = max(abs(u), abs(v))
    if border > 0.93:
        return mix((120, 92, 40), (214, 178, 96), 0.5 - 0.5 * v)
    if border > 0.89:
        return (26, 12, 34)
    a = math.atan2(v, u)
    rays = max(0.0, math.cos(a * 9 + 5 * r)) ** 4 * max(0.0, r - 0.4)
    sky = mix((24, 6, 48), (6, 2, 16), r)
    cloud = noise(u * 3 + 20, v * 3 + 20, 31, 64)
    shine = orb(u / 1.25, v / 1.25, 0.1)
    return tuple(sky[i] + VIOLET[i] * (0.35 * rays + 0.22 * max(0.0, cloud - 0.45)) + 1.1 * shine[i] for i in range(3))


if __name__ == "__main__":
    os.makedirs(TEXTURE_DIR, exist_ok=True)
    for frame in range(FRAMES):
        write_texture("VoidOrb_Orb%d" % frame, 128, lambda u, v: orb(u, v, frame / FRAMES))
        write_texture("VoidOrb_Wisp%d" % frame, 64, lambda u, v: wisp(u, v, frame / (FRAMES - 1)))
        write_texture("VoidOrb_Burst%d" % frame, 128, lambda u, v: burst(u, v, frame / (FRAMES - 1)))
    write_texture("VoidOrb_Ring", 128, ring)
    write_texture("VoidOrb_Spark", 64, spark)
    write_texture("VoidOrb_Icon", 128, icon)

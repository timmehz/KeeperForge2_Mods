"""Makes the Christmas mod's own art, from scratch: the textures of the Santa hats, the snowman, the Christmas lights and the
snow, the ice, the Firepit and Santa (PNG), and the snowman, the snow drifts, the ice and the Firepit (KMF).

Run it with any Python 3 (standard library only):  python make_art.py
It writes ..\\data\\EngineTextures\\Christmas_*.png and ..\\data\\Meshes\\Christmas_*.kmf, which go into the mod's
folder with its DLL. Nothing here comes from the game's own files. The mesh format is in docs/game/room-meshes.md.

A tile is 1.0 wide, up is -z, an object stands on z = 0 and faces +y.
"""
import itertools
import math
import os
import struct
import zlib

MOD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESH_DIR = os.path.join(MOD, "data", "Meshes")
TEXTURE_DIR = os.path.join(MOD, "data", "EngineTextures")
LODS = 16


# ---- Textures ------------------------------------------------------------------------------------------------------

def noise(x, y, seed, period):
    """Smooth noise in 0..1 that repeats every `period` cells."""
    def h(ix, iy):
        n = ((ix % period) * 374761393 + (iy % period) * 668265263 + seed * 2147483647) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = h(x0, y0) * (1 - fx) + h(x0 + 1, y0) * fx
    b = h(x0, y0 + 1) * (1 - fx) + h(x0 + 1, y0 + 1) * fx
    return a * (1 - fy) + b * fy


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * max(0.0, min(1.0, t)) for i in range(3))


def write_texture(name, size, shade):
    # At most 255 pixels a side (docs/game/room-meshes.md). Colors of four numbers have transparency.
    raw = bytearray()
    channels = len(shade(0.5, 0.5))
    for y in range(size):
        raw.append(0)
        for x in range(size):
            raw += bytes(max(0, min(255, round(c))) for c in shade((x + 0.5) / size, (y + 0.5) / size))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    with open(os.path.join(TEXTURE_DIR, name + ".png"), "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6 if channels == 4 else 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def fur(u, v):
    n = 0.6 * noise(u * 16, v * 16, 3, 16) + 0.4 * noise(u * 32, v * 32, 4, 32)
    return mix((196, 200, 212), (255, 255, 255), n * 1.3)


def santa_hat(u, v):
    """The upper half red felt, the lower half white fur."""
    if v >= 0.5:
        return fur(u, v)
    n = 0.5 * noise(u * 8, v * 8, 1, 8) + 0.5 * noise(u * 32, v * 32, 2, 32)
    return mix((150, 10, 14), (222, 30, 34), n)


def snowman(u, v):
    """Four squares: snow, carrot / coal over twig, scarf."""
    if v < 0.5 and u < 0.5:
        n = 0.6 * noise(u * 8, v * 8, 5, 8) + 0.4 * noise(u * 32, v * 32, 6, 32)
        return mix((206, 218, 238), (255, 255, 255), n * 1.2)
    if v < 0.5:
        return mix((206, 84, 12), (255, 138, 34), noise(u * 4, v * 40, 7, 64))
    if u < 0.5 and v < 0.75:
        return mix((14, 14, 18), (52, 52, 60), noise(u * 24, v * 24, 8, 32))
    if u < 0.5:
        return mix((62, 38, 20), (118, 78, 44), noise(u * 8, v * 48, 9, 64))
    stripe = int((u - 0.5) * 2 * 8) % 2
    base = (196, 22, 28) if stripe else (24, 128, 48)
    return mix(tuple(c * 0.7 for c in base), base, noise(u * 32, v * 32, 10, 32) * 1.4)


# ---- The Christmas lights (ChristmasLights.cpp builds them; these numbers are in both) ------------------------------------

BULBS = 6        # a wall tile, red and green in turn
SAG = 0.07       # how far each of its two swags hangs
BULB_DROP = 0.05  # from the wire to a bulb's middle
GLOW_ABOVE = 0.25  # the wall's glow reaches this far above the wire's ends, and a tile below
RED_LIGHT = (255, 36, 22)
GREEN_LIGHT = (30, 255, 62)


def light_bulb(u, v):
    """Wire, cap, then glass: red on the left, green on the right."""
    if v < 0.15:
        return mix((6, 30, 10), (14, 52, 20), noise(u * 24, v * 24, 11, 24))
    if v < 0.30:
        return mix((120, 92, 34), (220, 180, 84), noise(u * 12, v * 24, 12, 24))
    colour = RED_LIGHT if u < 0.5 else GREEN_LIGHT
    down = (v - 0.30) / 0.70
    return mix(colour, (255, 235, 215), 0.50 * math.exp(-((down - 0.35) / 0.22) ** 2))


def add_light(total, colour, amount):
    return tuple(total[i] + colour[i] * amount for i in range(3))


def across(u, centre):
    """The distance between two places across a tile, which goes on into the next one."""
    d = abs(u - centre) % 1.0
    return min(d, 1.0 - d)


def wall_glow(strength):
    def shade(u, v):
        below = v * (1.0 + GLOW_ABOVE) - GLOW_ABOVE
        c = (0.0, 0.0, 0.0)
        for k in range(BULBS):
            centre = (k + 0.5) / BULBS
            p = (centre * 2.0) % 1.0
            d = math.hypot(across(u, centre), below - SAG * 4 * p * (1 - p) - BULB_DROP)
            colour = RED_LIGHT if k % 2 == 0 else GREEN_LIGHT
            c = add_light(c, colour, 0.60 * math.exp(-(d / 0.065) ** 2) + 0.16 * math.exp(-(d / 0.15) ** 2))
        # Softer light down the wall, in broad patches so the two colors do not run together.
        for centre, colour in ((0.25, RED_LIGHT), (0.75, GREEN_LIGHT)):
            c = add_light(c, colour, 0.17 * math.exp(-(across(u, centre) / 0.24) ** 2 - (below / 0.55) ** 2))
        # Nothing at the top and bottom edges, so it has no edge to see.
        fade = min(1.0, v / 0.08) * min(1.0, (1.0 - v) / 0.10)
        return tuple(x * strength * fade for x in c)
    return shade


def floor_glow(strength):
    """v = 0 at the foot of the wall."""
    def shade(u, v):
        c = (0.0, 0.0, 0.0)
        for centre, colour in ((0.25, RED_LIGHT), (0.75, GREEN_LIGHT)):
            c = add_light(c, colour, 0.30 * math.exp(-(across(u, centre) / 0.25) ** 2 - (v / 0.50) ** 2))
        return tuple(x * strength * min(1.0, (1.0 - v) / 0.15) for x in c)
    return shade


# The snowman texture's squares: left, top, right, bottom, a little inside so the smaller sizes do not mix them.
SNOW = (0.04, 0.04, 0.46, 0.46)
CARROT = (0.54, 0.04, 0.96, 0.46)
COAL = (0.04, 0.54, 0.46, 0.71)
TWIG = (0.04, 0.79, 0.46, 0.96)
SCARF = (0.52, 0.54, 0.98, 0.96)
RED = (0.02, 0.05, 0.98, 0.45)
WHITE = (0.02, 0.55, 0.98, 0.95)


# ---- The mesh ------------------------------------------------------------------------------------------------------

def sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def add(a, b): return tuple(a[i] + b[i] for i in range(3))
def scale(a, s): return tuple(c * s for c in a)
def dot(a, b): return sum(a[i] * b[i] for i in range(3))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(v):
    return scale(v, 1.0 / (math.sqrt(dot(v, v)) or 1.0))


class Part:
    """Triangles of one material: corners are (position, normal, (u, v))."""

    def __init__(self, material):
        self.material, self.corners, self.triangles = material, [], []
        # Fewer triangles for the lower half of the detail levels (seen from afar); None for the same ones.
        self.far = None

    def triangle(self, a, b, c):
        pa, pb, pc = (self.corners[i][0] for i in (a, b, c))
        turn = cross(sub(pb, pa), sub(pc, pa))
        if dot(turn, turn) < 1e-16:
            return
        facing = add(add(self.corners[a][1], self.corners[b][1]), self.corners[c][1])
        # The game wants a triangle's turn against its normals.
        self.triangles.append((a, c, b) if dot(turn, facing) > 0 else (a, b, c))

    def tube(self, rings, sides, area):
        """A skin over rings of (centre, radius x, radius y, axis x, axis y, normal's lean along the axis)."""
        first = len(self.corners)
        for i, (centre, rx, ry, ax, ay, lean) in enumerate(rings):
            along = unit(cross(ax, ay))
            for j in range(sides + 1):
                t = 2 * math.pi * j / sides
                c, s = math.cos(t), math.sin(t)
                position = add(centre, add(scale(ax, rx * c), scale(ay, ry * s)))
                normal = unit(add(unit(add(scale(ax, c), scale(ay, s))), scale(along, lean)))
                u = area[0] + (area[2] - area[0]) * j / sides
                v = area[1] + (area[3] - area[1]) * i / (len(rings) - 1)
                self.corners.append((position, normal, (u, v)))
        for i in range(len(rings) - 1):
            for j in range(sides):
                a = first + i * (sides + 1) + j
                b = a + sides + 1
                self.triangle(a, a + 1, b)
                self.triangle(a + 1, b + 1, b)

    def ball(self, centre, radius, sides, steps, area, squash=1.0, top=0.0, bottom=1.0):
        """A ball, squashed along z; top and bottom (0 to 1) cut it."""
        first = len(self.corners)
        for i in range(steps + 1):
            p = math.pi * (top + (bottom - top) * i / steps)
            for j in range(sides + 1):
                t = 2 * math.pi * j / sides
                n = (math.sin(p) * math.cos(t), math.sin(p) * math.sin(t), -math.cos(p))
                position = add(centre, (n[0] * radius, n[1] * radius, n[2] * radius * squash))
                uv = (area[0] + (area[2] - area[0]) * j / sides, area[1] + (area[3] - area[1]) * i / steps)
                self.corners.append((position, unit((n[0], n[1], n[2] / squash)), uv))
        for i in range(steps):
            for j in range(sides):
                a = first + i * (sides + 1) + j
                b = a + sides + 1
                self.triangle(a, a + 1, b)
                self.triangle(a + 1, b + 1, b)

    def stick(self, start, end, thick, thin, area, sides=5):
        along = unit(sub(end, start))
        ax = unit(cross(along, (0.0, 0.0, 1.0) if abs(along[2]) < 0.9 else (1.0, 0.0, 0.0)))
        ay = unit(cross(along, ax))
        self.tube([(start, thick, thick, ax, ay, 0.0), (end, thin, thin, ax, ay, 0.0)], sides, area)


def tag_chunk(tag, payload):
    return tag + struct.pack("<I", len(payload) + 8) + payload


def cstring(text):
    return text.encode("latin-1") + b"\0"


def write_kmf(path, mesh_name, parts, textures):
    """textures: names, or (name, material flags, brightness of its own) (docs/game/mod-meshes.md)."""
    looks = [t if isinstance(t, tuple) else (t, 0, 0.0) for t in textures]
    positions, numbers = [], {}
    for part in parts:
        for p, _, _ in part.corners:
            key = tuple(round(c, 5) for c in p)
            if key not in numbers:
                numbers[key] = len(positions)
                positions.append(key)
    low = [min(p[i] for p in positions) for i in range(3)]
    high = [max(p[i] for p in positions) for i in range(3)]
    centre = tuple((low[i] + high[i]) / 2 for i in range(3))
    radius = max(math.dist(centre, p) for p in positions) * 1.001
    # The game finds a material it has by its name alone, so another look needs another name.
    materials = b"".join(tag_chunk(b"MAT2", cstring("KF2 " + t + (f" {flags} {glow}" if flags or glow else "")) + struct.pack("<I", 1) + cstring(t)
                                   + struct.pack("<Iff", flags, glow, 0.0) + cstring("DefaultEnvMap")) for t, flags, glow in looks)
    heads, bodies = b"", b""
    for part in parts:
        assert len(part.corners) <= 256 and 0 < len(part.triangles) <= 255, (len(part.corners), len(part.triangles))
        # How much texture a unit of the model shows, over the mesh's radius (as the stock files have it).
        density = []
        for t in part.triangles:
            (pa, _, ua), (pb, _, ub), (pc, _, uc) = (part.corners[i] for i in t)
            turn = cross(sub(pb, pa), sub(pc, pa))
            shown = abs((ub[0] - ua[0]) * (uc[1] - ua[1]) - (uc[0] - ua[0]) * (ub[1] - ua[1]))
            density.append(math.sqrt(shown / math.sqrt(dot(turn, turn))))
        detail = max(sum(density) / len(density), 0.1) / radius
        levels = [part.triangles if level < LODS // 2 or part.far is None else part.far for level in range(LODS)]
        heads += tag_chunk(b"SPHD", struct.pack(f"<{LODS}I", *(len(t) for t in levels)) + struct.pack("<If", len(part.corners), detail))
        body = struct.pack("<I", part.material) + b"".join(struct.pack("<3B", *t) for level in levels for t in level)
        for p, n, (u, v) in part.corners:
            body += struct.pack("<3H3f", numbers[tuple(round(c, 5) for c in p)], round(u * 32768), round(v * 32768), *n)
        bodies += tag_chunk(b"SPRS", body)
    head = tag_chunk(b"HEAD", cstring(mesh_name) + struct.pack("<II", len(parts), len(positions)) + struct.pack("<4f", *centre, radius)
                     + struct.pack("<I", LODS))
    mesh = tag_chunk(b"MESH", head + tag_chunk(b"CTRL", struct.pack("<I", 0)) + tag_chunk(b"SPRS", heads + bodies)
                     + tag_chunk(b"GEOM", b"".join(struct.pack("<3f", *p) for p in positions)))
    body = tag_chunk(b"HEAD", struct.pack("<II", 1, 1)) + tag_chunk(b"MATL", struct.pack("<I", len(textures)) + materials) + mesh
    with open(path, "wb") as f:
        f.write(b"KMSH" + struct.pack("<II", len(body) + 12, 17) + body)


def snowman_parts():
    x, y = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    # Three balls of snow, the lowest cut off at the floor.
    body = Part(0)
    body.ball((0, 0, -0.125), 0.175, 12, 7, SNOW, squash=0.9, top=0.0, bottom=0.79)
    upper = Part(0)
    upper.ball((0, 0, -0.335), 0.125, 12, 6, SNOW, squash=0.92)
    head = Part(0)
    head.ball((0, 0, -0.490), 0.088, 12, 6, SNOW)

    details = Part(0)
    for ex in (-0.033, 0.033):
        details.ball((ex, 0.076, -0.515), 0.013, 5, 3, COAL)
    for k in range(5):  # a smile
        a = (k - 2) * 0.42
        mx, mz = math.sin(a) * 0.046, 0.012 + math.cos(a) * 0.016
        details.ball((mx, math.sqrt(0.088 ** 2 - mx * mx - mz * mz) - 0.001, -0.490 + mz), 0.008, 4, 2, COAL)
    for z, d in ((-0.385, 0.114), (-0.335, 0.125), (-0.285, 0.114)):  # buttons
        details.ball((0, d, z), 0.014, 5, 3, COAL)
    details.stick((0, 0.080, -0.490), (0.006, 0.172, -0.482), 0.017, 0.002, CARROT, 6)

    arms = Part(0)
    for s in (-1, 1):
        hand = (s * 0.245, 0.030, -0.440)
        arms.stick((s * 0.105, 0.010, -0.355), hand, 0.010, 0.007, TWIG)
        for finger in ((0.045, 0.012, -0.030), (0.050, -0.010, 0.004), (0.018, 0.020, -0.052)):
            arms.stick(hand, add(hand, (s * finger[0], finger[1], finger[2])), 0.006, 0.002, TWIG, 4)
    # The scarf: a band around the neck and an end hanging down the front.
    scarf = Part(0)
    scarf.tube([((0, 0, z), r, r, x, y, 0.0) for z, r in ((-0.442, 0.078), (-0.436, 0.101), (-0.414, 0.106), (-0.398, 0.088))], 12, SCARF)
    scarf.tube([((0.052, 0.094, -0.415), 0.022, 0.010, x, y, 0.0), ((0.058, 0.128, -0.360), 0.022, 0.009, x, y, 0.0),
                ((0.060, 0.137, -0.300), 0.026, 0.009, x, y, 0.0)], 6, SCARF)
    # Its Santa hat, the same as the creatures' (SantaHats.cpp), worn askew.
    hat = Part(1)
    lean = unit((0.16, -0.10, -1.0))
    ax = unit(cross((0.0, 1.0, 0.0), lean))
    ay = cross(lean, ax)
    rim, r, h = add((0, 0, -0.490), scale(lean, 0.042)), 0.080, 0.165

    def ring(up, size, flop):
        return (add(add(rim, scale(lean, up)), scale(unit((0.8, -0.6, 0.0)), flop * h)), r * size, r * size, ax, ay, 0.0)
    f = h * 0.16
    hat.tube([ring(-0.5 * f, 0.93, 0), ring(-0.55 * f, 1.14, 0), ring(0.55 * f, 1.16, 0), ring(0.75 * f, 0.93, 0)], 10, WHITE)
    hat.tube([ring(0.6 * f, 0.96, 0), ring(0.34 * h, 0.80, 0), ring(0.62 * h, 0.54, 0.10), ring(0.80 * h, 0.36, 0.30), ring(0.78 * h, 0.20, 0.56)], 10, RED)
    hat.ball(ring(0.73 * h, 0, 0.63)[0], h * 0.15, 7, 4, WHITE)
    return [body, upper, head, details, arms, scarf, hat]


# ---- Snow drifts on dirt paths (SnowDrifts.cpp lays them) -------------------------------------------------------------------
#
# One piece is a tile of snow, higher or lower at each of its corners: bare (under the floor, which hides it), some or deep.
# Every tile around a corner of the map uses the same height there, and along an edge the height depends on that edge's two
# corners alone, so any pieces put together by their corners join without a step.

DRIFT_CELLS = 6
DRIFT_HEIGHTS = (-0.030, 0.014, 0.050)
DRIFT_VARIANTS = "ab"


def drift_height(corners, variant, u, v):
    """Above the floor, in tiles. corners: the heights at (0, 0), (1, 0), (0, 1) and (1, 1)."""
    su, sv = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    top = corners[0] * (1 - su) + corners[1] * su
    bottom = corners[2] * (1 - su) + corners[3] * su
    # Small lumps, the same on opposite edges.
    lumps = 0.65 * noise(u * 3, v * 3, 21, 3) + 0.35 * noise(u * 6, v * 6, 22, 6) - 0.5
    # A piece's own hills and hollows, gone (and level) at its edges.
    inside = (16 * u * (1 - u) * v * (1 - v)) ** 2
    own = noise(u * 3 + 0.5, v * 3 + 0.5, 31 + variant * 7 + sum((i + 2) * round(c * 1000) for i, c in enumerate(corners)), 64) - 0.5
    return top * (1 - sv) + bottom * sv + lumps * 0.026 + own * inside * 0.055


def drift_part(corners, variant):
    part = Part(0)
    n = DRIFT_CELLS
    height = lambda u, v: drift_height(corners, variant, u, v)
    for j in range(n + 1):
        for i in range(n + 1):
            u, v = i / n, j / n
            e = 0.02
            # The slope is made steeper for the light, so low drifts show. Edges use the same sums from either side.
            du = (height(min(u + e, 1), v) - height(max(u - e, 0), v)) / (min(u + e, 1) - max(u - e, 0))
            dv = (height(u, min(v + e, 1)) - height(u, max(v - e, 0))) / (min(v + e, 1) - max(v - e, 0))
            du, dv = (0.0 if u in (0, 1) else du), (0.0 if v in (0, 1) else dv)
            part.corners.append(((u - 0.5, v - 0.5, -1.0 - height(u, v)), unit((-du * 2.5, -dv * 2.5, -1.0)), (0.02 + 0.96 * u, 0.02 + 0.96 * v)))

    def grid(step):
        part.triangles = []
        for j in range(0, n, step):
            for i in range(0, n, step):
                a, b, c, d = j * (n + 1) + i, j * (n + 1) + i + step, (j + step) * (n + 1) + i, (j + step) * (n + 1) + i + step
                # The split goes one way and the other in turn, so the rows do not show.
                for t in ((a, b, c), (b, d, c)) if (i + j) // step % 2 else ((a, b, d), (a, d, c)):
                    # Nothing that is wholly under the floor.
                    if max(-1.0 - part.corners[k][0][2] for k in t) > 0.001:
                        part.triangle(*t)
        return part.triangles

    part.far = grid(2)
    grid(1)
    return part


def deep_snow(u, v):
    n = 0.55 * noise(u * 8, v * 8, 25, 8) + 0.45 * noise(u * 32, v * 32, 26, 32)
    c = mix((198, 212, 236), (250, 252, 255), n * 1.25)
    return (255, 255, 255) if noise(round(u * 64), round(v * 64), 27, 64) > 0.985 else c


def make_drifts():
    count = 0
    for levels in itertools.product(range(3), repeat=4):
        if not any(levels):
            continue
        for variant, letter in enumerate(DRIFT_VARIANTS):
            name = "Christmas_Drift" + "".join(map(str, levels)) + letter
            write_kmf(os.path.join(MESH_DIR, name + ".kmf"), name, [drift_part([DRIFT_HEIGHTS[k] for k in levels], variant)], ["Christmas_Snow"])
            count += 1
    return count


# ---- Ice (Ice.cpp): the blocks' sides and tops in place of the rock's, and the sheet left on the floor -------------------------

SEE_THROUGH, ADDED_LIGHT, OWN_LIGHT = 1, 4, 0x80


def cracks(u, v, seed, period):
    """Thin lines, 1 on a line and 0 off it, that repeat over the texture."""
    bend = 0.35 * (noise(u * period * 2, v * period * 2, seed + 5, period * 2) - 0.5)
    ridge = abs(noise(u * period + bend, v * period + bend, seed, period) - 0.5) * 2
    return max(0.0, 1.0 - ridge * 16)


def ice(u, v, seed):
    """The color of thick ice: pale blue with clouds in it, cracks and a few bubbles."""
    cloud = 0.5 * noise(u * 3, v * 3, seed, 3) + 0.3 * noise(u * 8, v * 8, seed + 1, 8) + 0.2 * noise(u * 24, v * 24, seed + 2, 24)
    c = mix((84, 148, 196), (206, 236, 250), cloud * 1.5 - 0.25)
    line = max(cracks(u, v, seed + 3, 3), 0.6 * cracks(u, v, seed + 9, 6))
    c = mix(c, (246, 252, 255), line * 0.85)
    # The dark side of a crack.
    c = mix(c, (52, 108, 162), 0.35 * max(cracks(u + 0.010, v + 0.012, seed + 3, 3) - line, 0.0))
    return (255, 255, 255) if noise(round(u * 48), round(v * 48), seed + 4, 48) > 0.992 else c


def ice_wall(u, v):
    c = ice(u, v, 61)
    # Frost along the top, and darker toward the floor.
    rim = 0.10 + 0.07 * noise(u * 8, 0.5, 62, 8) + 0.04 * noise(u * 24, 0.5, 63, 24)
    c = mix(c, (248, 252, 255), (1.0 - v / rim) * 1.6 if v < rim else 0.0)
    return mix(c, (38, 78, 126), max(0.0, v - 0.45) * 0.75)


def ice_top(u, v):
    return mix(ice(u, v, 71), (244, 250, 255), 1.5 * noise(u * 4, v * 4, 72, 4) - 0.75)


def ice_floor(u, v):
    c = mix(ice(u, v, 81), (232, 244, 252), 0.15)
    line = max(cracks(u, v, 84, 3), 0.6 * cracks(u, v, 90, 6))
    frost = 0.6 * noise(u * 4, v * 4, 82, 4) + 0.4 * noise(u * 16, v * 16, 83, 16)
    # The floor shows through, more where there is no frost, so a keeper's claimed floor is still known as theirs.
    return c + (255 * min(1.0, 0.42 + 0.42 * frost + 0.35 * line),)


def flat_part(place, normal, cells=4):
    """A tile's square, cut into cells for the light."""
    part = Part(0)
    for j in range(cells + 1):
        for i in range(cells + 1):
            u, v = i / cells, j / cells
            part.corners.append((place(u, v), normal, (u, v)))
    for j in range(cells):
        for i in range(cells):
            a = j * (cells + 1) + i
            part.triangle(a, a + 1, a + cells + 1)
            part.triangle(a + 1, a + cells + 2, a + cells + 1)
    return part


def make_ice():
    write_texture("Christmas_IceWall", 128, ice_wall)
    write_texture("Christmas_IceTop", 128, ice_top)
    write_texture("Christmas_IceFloor", 128, ice_floor)
    up = (0.0, 0.0, -1.0)

    def mesh(name, part, look):
        write_kmf(os.path.join(MESH_DIR, name + ".kmf"), name, [part], [look])
    # As the rock's own: a side's face is at y = -0.5, from z = -2 down to the floor at -1, its texture from x = 0.5 to -0.5.
    mesh("Christmas_IceWall", flat_part(lambda u, v: (0.5 - u, -0.5, -2.0 + v), (0.0, -1.0, 0.0)), ("Christmas_IceWall", OWN_LIGHT, 0.22))
    mesh("Christmas_IceTop", flat_part(lambda u, v: (u - 0.5, v - 0.5, -2.0), up), ("Christmas_IceTop", OWN_LIGHT, 0.18))
    # An object, so it stands on z = 0: a sheet just above the floor.
    mesh("Christmas_IceFloor", flat_part(lambda u, v: (u - 0.5, v - 0.5, -0.016), up), ("Christmas_IceFloor", SEE_THROUGH | OWN_LIGHT, 0.20))


# ---- The Firepit trap (Firepit.cpp) ---------------------------------------------------------------------------------------------

# Where things are in its texture: left, top, right, bottom.
STONE, LOG, ASH = (0.02, 0.02, 0.48, 0.48), (0.52, 0.02, 0.98, 0.48), (0.02, 0.52, 0.98, 0.98)


def firepit(u, v):
    if v >= 0.5:
        n = 0.6 * noise(u * 9, v * 9, 101, 64) + 0.4 * noise(u * 30, v * 30, 102, 64)
        c = mix((24, 20, 20), (92, 84, 80), n)
        return mix(c, (255, 120, 24), max(0.0, noise(u * 14, v * 14, 103, 64) - 0.55) * 3.2)
    if u < 0.5:
        n = 0.6 * noise(u * 14, v * 14, 104, 64) + 0.4 * noise(u * 50, v * 50, 105, 64)
        return mix((58, 56, 60), (150, 146, 146), n * 1.2)
    # Bark along the log, burnt at its end (the bottom).
    c = mix((58, 34, 18), (136, 88, 48), 0.7 * noise(u * 40, v * 5, 106, 64) + 0.3 * noise(u * 90, v * 20, 107, 128))
    return mix(c, (18, 12, 10), (v - 0.22) * 5)


def flame(u, v):
    """Added light: nothing at the edges, yellow low down and red above."""
    # v 0 the tip, 1 the foot. Its sides lean with the noise.
    lean = (noise(u * 4, v * 5, 111, 4) - 0.5) * 0.5 * (1 - v)
    body = max(0.0, 1.0 - v) ** 1.5
    strength = max(0.0, 0.35 + 0.8 * noise(u * 8, v * 4, 112, 8) + lean - body * 1.15) * min(1.0, (1.0 - v) * 6)
    return scale(mix((214, 46, 8), (255, 196, 84), v * 1.2 - 0.1), strength)


def warm_glow(u, v):
    d = math.hypot(u - 0.5, v - 0.5) * 2
    return scale((255, 116, 30), 0.55 * max(0.0, 1.0 - d) ** 2)


def firepit_icon(u, v):
    """Its picture on the Traps tab: flames over crossed logs on ice."""
    x, y = (u - 0.5) * 2, (v - 0.5) * 2
    c = mix((22, 26, 40), (8, 8, 14), math.hypot(x, y))
    if y > 0.45 + 0.05 * noise(u * 5, 0.5, 121, 64):
        c = mix(ice(u, v * 1.2, 61), (30, 50, 90), abs(x) * 0.6)
    c = add(c, scale((255, 110, 30), 0.45 * max(0.0, 1.0 - math.hypot(x, (y - 0.35) * 1.1)) ** 2))
    for way in (-1, 1):  # two logs crossed
        along, across_it = x * 0.94 + way * (y - 0.52) * 0.34, -way * x * 0.34 + (y - 0.52) * 0.94
        if abs(along) < 0.62 and abs(across_it) < 0.085:
            c = mix((150, 96, 52), (44, 24, 12), abs(across_it) / 0.085 * 0.8 + 0.3 * noise(along * 20, across_it * 60, 122, 512))
            if abs(along) > 0.57:
                c = mix(c, (206, 160, 104), 0.7)
    for centre, width, tip, inside in ((-0.24, 0.20, -0.18, 0), (0.25, 0.19, -0.26, 0), (0.0, 0.31, -0.74, 0), (0.0, 0.18, -0.30, 1)):  # flames
        foot = 0.50
        if tip < y < foot:
            t = (y - tip) / (foot - tip)
            half = width * math.sin(math.pi * min(1.0, 0.10 + t * 0.74)) * (0.25 + 0.75 * t)
            middle = centre + 0.07 * math.sin(t * 6.0 + centre * 9) * (1 - t)
            d = abs(x - middle) / max(half, 0.001)
            if d < 1:
                hot = (1 - d) * 0.9 + t * 0.3
                c = mix(c, mix((255, 214, 92), (255, 250, 210), hot) if inside else mix((226, 62, 12), (255, 176, 44), hot), min(1.0, (1 - d) * 5))
    edge = max(abs(x), abs(y))
    return mix(c, (70, 60, 52), (edge - 0.93) * 20)


def firepit_parts():
    x, y = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    stones = [Part(0), Part(0)]
    for k in range(9):
        a = 2 * math.pi * k / 9
        size = 0.058 + 0.016 * noise(k * 1.7, 3.3, 131, 64)
        stones[k % 2].ball((0.27 * math.cos(a), 0.27 * math.sin(a), -size * 0.45), size, 6, 4, STONE, squash=0.75)
    logs = Part(0)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        foot = (0.19 * math.cos(a), 0.19 * math.sin(a), -0.020)
        head = (0.035 * math.cos(a + 2.2), 0.035 * math.sin(a + 2.2), -0.215 - 0.02 * (k % 2))
        logs.stick(foot, head, 0.028, 0.022, LOG, 6)
    embers = Part(0)
    embers.tube([((0, 0, -0.012), 0.245, 0.245, x, y, -1.0), ((0, 0, -0.034), 0.13, 0.13, x, y, -2.0), ((0, 0, -0.044), 0.001, 0.001, x, y, -4.0)], 12, ASH)
    # Three tongues of fire, and the light on the ice around the pit.
    fire = Part(1)
    for cx, cy, wide, high in ((0.0, 0.0, 0.13, 0.46), (0.075, -0.05, 0.085, 0.32), (-0.07, 0.06, 0.080, 0.35)):
        fire.tube([((cx, cy, -0.030), wide, wide, x, y, 0.0), ((cx, cy, -0.030 - high * 0.35), wide * 0.95, wide * 0.95, x, y, 0.0),
                   ((cx + 0.02, cy, -0.030 - high * 0.70), wide * 0.55, wide * 0.55, x, y, 0.0), ((cx + 0.035, cy + 0.01, -0.030 - high), 0.004, 0.004, x, y, 0.0)],
                  8, (0.0, 1.0, 1.0, 0.0))
    glow = flat_part(lambda u, v: ((u - 0.5) * 0.98, (v - 0.5) * 0.98, -0.026), (0.0, 0.0, -1.0), 2)
    glow.material = 2
    return stones + [logs, embers, fire, glow]


def make_firepit():
    write_texture("Christmas_Firepit", 128, firepit)
    write_texture("Christmas_FirepitFlame", 64, flame)
    write_texture("Christmas_FirepitGlow", 64, warm_glow)
    write_texture("Christmas_FirepitIcon", 128, firepit_icon)
    parts = firepit_parts()
    write_kmf(os.path.join(MESH_DIR, "Christmas_Firepit.kmf"), "Christmas_Firepit", parts,
              [("Christmas_Firepit", OWN_LIGHT, 0.45), ("Christmas_FirepitFlame", ADDED_LIGHT | 2, 1.0), ("Christmas_FirepitGlow", ADDED_LIGHT, 1.0)])
    print(f"Firepit: {len(parts)} parts, {sum(len(p.triangles) for p in parts)} triangles")


def main():
    os.makedirs(MESH_DIR, exist_ok=True)
    os.makedirs(TEXTURE_DIR, exist_ok=True)
    write_texture("Christmas_SantaHat", 64, santa_hat)
    write_texture("Christmas_Snowman", 128, snowman)
    write_texture("Christmas_LightBulb", 64, light_bulb)
    for name, strength in (("Low", 0.55), ("Medium", 1.0), ("High", 1.6)):
        write_texture("Christmas_WallGlow" + name, 128, wall_glow(strength))
        write_texture("Christmas_FloorGlow" + name, 64, floor_glow(strength))
    write_texture("Christmas_Snow", 128, deep_snow)
    make_ice()
    make_firepit()
    print(make_drifts(), "snow drifts")
    parts = snowman_parts()
    write_kmf(os.path.join(MESH_DIR, "Christmas_Snowman.kmf"), "Christmas_Snowman", parts, ["Christmas_Snowman", "Christmas_SantaHat"])
    print(f"{len(parts)} parts, {sum(len(p.triangles) for p in parts)} triangles")
    import santa   # It uses this file's tools.
    santa.make()


if __name__ == "__main__":
    main()

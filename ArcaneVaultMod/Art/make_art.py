"""Makes the Arcane Vault's own art: its 10 room meshes (KMF) and their textures (PNG), from scratch.

Run it with any Python 3 (standard library only):  python make_art.py
It writes ..\\data\\Meshes\\ArcaneVault0.kmf .. ArcaneVault9.kmf and ..\\data\\EngineTextures\\ArcaneVault_*.png, the
files the mod folder's data\\ folder gives the game (docs/api/mods.md, "Game data"; docs/game/room-meshes.md).

Nothing here comes from the game's own files: the shapes are built in code and the textures are drawn in code.

The pieces of a room of tile construction 5 (the Library's kind), as the game loads them (<name>0 .. <name>9):
  0  a quarter floor on the room's edge (the edge on its -y side)
  1  a quarter floor on an outside corner (edges on -y and +x)
  2  a quarter floor on an inside corner (the open corner at -x, +y)
  3  a quarter floor inside the room
  4, 5  the two halves of a wall's end (a half tile wide)
  6  the half beside a wall's end
  7, 8  the middle of a wall, taken in turn (a tile wide)
  9  a whole floor tile with room all around it
A tile is 1.0 wide; floors are at z = -1 and up is -z (walls reach z = -2). Quarter pieces are centred on their
quarter, wall halves stand at y = -0.25 and middle walls at y = -0.5, all facing +y.
"""
import math
import os
import struct
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.dirname(HERE)
MESH_DIR = os.path.join(MOD, "data", "Meshes")
TEXTURE_DIR = os.path.join(MOD, "data", "EngineTextures")
NAME = "ArcaneVault"


# ---------------------------------------------------------------------------------------------------------------------
# Textures
# ---------------------------------------------------------------------------------------------------------------------

def write_png(path, width, height, pixels):
    """pixels: rows of (r, g, b) tuples, top row first. 8-bit RGB, no interlace."""
    raw = bytearray()
    for row in pixels:
        raw.append(0)
        for r, g, b in row:
            raw += bytes((r, g, b))

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def hash2(x, y, seed):
    n = (x * 374761393 + y * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def value_noise(x, y, seed, period):
    """Smooth noise in 0..1 that repeats every `period` cells, so textures tile."""
    x0, y0 = math.floor(x), math.floor(y)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def h(ix, iy):
        return hash2(ix % period, iy % period, seed)

    a = h(x0, y0) + (h(x0 + 1, y0) - h(x0, y0)) * fx
    b = h(x0, y0 + 1) + (h(x0 + 1, y0 + 1) - h(x0, y0 + 1)) * fx
    return a + (b - a) * fy


def fractal(u, v, seed, octaves=4, base=4):
    total, amp, norm = 0.0, 1.0, 0.0
    for o in range(octaves):
        p = base * (2 ** o)
        total += amp * value_noise(u * p, v * p, seed + o, p)
        norm += amp
        amp *= 0.5
    return total / norm


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def to_bytes(c):
    return tuple(max(0, min(255, int(round(x)))) for x in c)


STONE_DARK = (24, 20, 38)
STONE_LIGHT = (70, 60, 98)
GROUT = (14, 10, 24)
GLOW = (90, 230, 255)
GLOW_CORE = (225, 255, 255)
VIOLET = (170, 90, 255)
GOLD = (214, 170, 80)


def stone(u, v, seed):
    n = fractal(u, v, seed)
    vein = abs(fractal(u * 0.7 + 3.1, v * 0.7 + 1.7, seed + 9, 3, 3) - 0.5)
    c = mix(STONE_DARK, STONE_LIGHT, n * 1.1 - 0.1)
    return mix(c, (110, 80, 160), max(0.0, 0.06 - vein) * 6)


def glow_at(distance, width):
    """Light of a glowing line `distance` away from it (0..1 per channel blend)."""
    core = max(0.0, 1.0 - distance / width)
    halo = math.exp(-(distance / (width * 3.0)) ** 2) * 0.55
    return core, halo


def add_glow(c, distance, width, colour=GLOW):
    core, halo = glow_at(distance, width)
    c = mix(c, colour, halo)
    return mix(c, GLOW_CORE, core)


def flagstone(u, v, seed, grout=0.035):
    """One flagstone filling the square, grout on all four sides (the same under any quarter turn)."""
    c = stone(u, v, seed)
    edge = min(u, v, 1 - u, 1 - v)
    if edge < grout:
        c = mix(GROUT, c, edge / grout * 0.5)
    else:
        # A soft bevel just inside the grout.
        c = mix(c, (0, 0, 0), max(0.0, 0.08 - (edge - grout)) * 3)
    return c


def segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


# A few rune glyphs of our own, each a list of strokes in a unit box.
RUNES = [
    [(0.5, 0.0, 0.5, 1.0), (0.15, 0.3, 0.85, 0.7)],
    [(0.2, 0.0, 0.2, 1.0), (0.2, 0.2, 0.8, 0.5), (0.8, 0.5, 0.2, 0.8)],
    [(0.5, 0.0, 0.1, 1.0), (0.5, 0.0, 0.9, 1.0), (0.25, 0.6, 0.75, 0.6)],
    [(0.1, 0.1, 0.9, 0.9), (0.9, 0.1, 0.1, 0.9), (0.5, 0.0, 0.5, 1.0)],
    [(0.2, 1.0, 0.5, 0.0), (0.5, 0.0, 0.8, 1.0), (0.2, 0.35, 0.8, 0.35)],
    [(0.3, 0.0, 0.3, 1.0), (0.3, 0.5, 0.8, 0.1), (0.3, 0.5, 0.8, 0.9)],
]


def rune_distance(px, py, rune, cx, cy, size, angle=0.0):
    """Distance from (px, py) to a rune drawn in a box of `size` centred on (cx, cy), turned by `angle`."""
    ca, sa = math.cos(-angle), math.sin(-angle)
    lx, ly = px - cx, py - cy
    lx, ly = lx * ca - ly * sa, lx * sa + ly * ca
    lx, ly = lx / size + 0.5, ly / size + 0.5
    return min(segment_distance(lx, ly, *s) for s in RUNES[rune]) * size


def texture(name, size, shade):
    # The game keeps a texture's width and height in one byte each: 128 is the largest square it can take (a 256 pixel
    # texture overran the game's memory and crashed it).
    assert size <= 128, (name, size)
    rows = []
    for y in range(size):
        v = (y + 0.5) / size
        rows.append([to_bytes(shade(u=(x + 0.5) / size, v=v)) for x in range(size)])
    # The game opens a material's texture as its name with ".png" after it (no frame number).
    path = os.path.join(TEXTURE_DIR, f"{NAME}_{name}.png")
    write_png(path, size, size, rows)
    return f"{NAME}_{name}"


# The glowing band that follows the room's edge, inset from the wall (in a quarter's 0..1).
BAND_IN, BAND_OUT = 0.10, 0.16


def band_distance_edge(u, v):
    centre = (BAND_IN + BAND_OUT) / 2
    return abs(v - centre)


def band_distance_outer(u, v):
    centre = (BAND_IN + BAND_OUT) / 2
    # Top band up to the corner, then down the right side.
    a = segment_distance(u, v, 0.0, centre, 1.0 - centre, centre)
    b = segment_distance(u, v, 1.0 - centre, centre, 1.0 - centre, 1.0)
    return min(a, b)


def band_distance_inner(u, v):
    centre = (BAND_IN + BAND_OUT) / 2
    # The open corner is at u = 0, v = 1: the bands of the two neighbouring edges meet here.
    a = segment_distance(u, v, centre, 1.0, centre, 1.0 - centre)
    b = segment_distance(u, v, 0.0, 1.0 - centre, centre, 1.0 - centre)
    return min(a, b)


def make_textures():
    os.makedirs(TEXTURE_DIR, exist_ok=True)
    band_width = (BAND_OUT - BAND_IN) / 2
    names = {}

    def floor_with(band):
        def shade(u, v):
            c = flagstone(u, v, 11)
            if band is not None:
                c = add_glow(c, band(u, v), band_width)
            return c
        return shade

    names["floor"] = texture("Floor", 128, floor_with(None))
    names["edge"] = texture("FloorEdge", 128, floor_with(band_distance_edge))
    names["outer"] = texture("FloorOuter", 128, floor_with(band_distance_outer))
    names["inner"] = texture("FloorInner", 128, floor_with(band_distance_inner))

    def centre(u, v):
        # Four flagstones under a magic circle.
        c = flagstone((u * 2) % 1.0, (v * 2) % 1.0, 11)
        x, y = u - 0.5, v - 0.5
        r = math.hypot(x, y)
        a = math.atan2(y, x)
        d = min(abs(r - 0.44), abs(r - 0.36))
        # A six-pointed star inside the circle.
        star = min(
            segment_distance(x, y, 0.36 * math.cos(k * math.pi / 3), 0.36 * math.sin(k * math.pi / 3),
                             0.36 * math.cos((k + 2) * math.pi / 3), 0.36 * math.sin((k + 2) * math.pi / 3))
            for k in range(6))
        d = min(d, star, abs(r - 0.08))
        # Runes in the ring between the two circles.
        for k in range(8):
            ang = k * math.pi / 4 + math.pi / 8
            d = min(d, rune_distance(x, y, k % len(RUNES), 0.40 * math.cos(ang), 0.40 * math.sin(ang),
                                     0.055, ang + math.pi / 2))
        c = mix(c, (40, 20, 70), max(0.0, 0.47 - r) * 1.4)
        c = add_glow(c, d, 0.006)
        # A soft violet light in the middle.
        return mix(c, VIOLET, math.exp(-(r / 0.12) ** 2) * 0.5)

    names["centre"] = texture("FloorCentre", 128, centre)

    def blocks(u, v, seed, rows=4, cols=2):
        """Stone blocks in courses, each course shifted by half a block."""
        row = int(v * rows)
        shift = 0.5 if row % 2 else 0.0
        bu = (u * cols + shift) % 1.0
        bv = (v * rows) % 1.0
        c = stone(u * 1.3, v * 1.3, seed + row)
        edge = min(bu, 1 - bu, bv, 1 - bv)
        if edge < 0.05:
            c = mix(GROUT, c, edge / 0.05 * 0.6)
        return c

    def wall(u, v):
        c = blocks(u, v, 31)
        # A rune strip running up the middle, fading towards the top.
        d = abs(u - 0.5)
        c = add_glow(c, d, 0.012, VIOLET) if v > 0.12 else c
        return mix(c, (0, 0, 0), max(0.0, 0.2 - v) * 1.5)

    names["wall"] = texture("Wall", 128, wall)

    def wall_side(u, v):
        # The half beside a wall's end: an arched niche painted in deep shadow, a rune glowing in it.
        c = blocks(u, v, 37)
        x, y = u - 0.5, v - 0.55
        inside = (abs(x) < 0.28 and y > -0.1 and y < 0.35) or (y <= -0.1 and math.hypot(x, y + 0.1) < 0.28)
        if inside:
            c = mix(c, (10, 6, 22), 0.75)
        d = rune_distance(u, v, 2, 0.5, 0.58, 0.22)
        return add_glow(c, d, 0.01)

    names["wall_side"] = texture("WallNiche", 128, wall_side)

    def wall_rune(u, v):
        c = blocks(u, v, 41, rows=4, cols=4)
        x, y = u - 0.5, v - 0.48
        r = math.hypot(x, y)
        d = min(abs(r - 0.3), abs(r - 0.24))
        for k in range(6):
            ang = k * math.pi / 3
            d = min(d, rune_distance(x, y, k % len(RUNES), 0.27 * math.cos(ang), 0.27 * math.sin(ang), 0.05,
                                     ang + math.pi / 2))
        d = min(d, rune_distance(u, v, 3, 0.5, 0.48, 0.18))
        c = mix(c, (30, 14, 56), max(0.0, 0.33 - r) * 1.6)
        return add_glow(c, d, 0.006)

    names["wall_rune"] = texture("WallRune", 128, wall_rune)

    def wall_shelf(u, v):
        c = blocks(u, v, 43, rows=4, cols=4)
        # Light from the crystals on the ledge falls on the wall above it.
        return mix(c, GLOW, math.exp(-((v - 0.5) / 0.18) ** 2) * 0.25 * (0.6 + 0.4 * math.sin(u * math.pi)))

    names["wall_shelf"] = texture("WallShelf", 128, wall_shelf)

    def crystal(u, v):
        t = 0.5 + 0.5 * math.sin((u * 3 + v * 2) * math.pi)
        c = mix((40, 150, 230), (180, 250, 255), t)
        return mix(c, (255, 255, 255), max(0.0, 0.25 - abs(u - v)) * 2)

    names["crystal"] = texture("Crystal", 64, crystal)

    def trim(u, v):
        c = mix((36, 28, 54), (60, 48, 86), fractal(u, v, 51, 3, 4))
        edge = min(u, 1 - u, v, 1 - v)
        return mix(c, GOLD, max(0.0, 0.12 - edge) * 6)

    names["trim"] = texture("Trim", 64, trim)

    def icon(u, v):
        """The room's picture on the side panel's Rooms tab (its first art resource): a crystal over a rune circle in a
        gold-rimmed stone frame."""
        x, y = u - 0.5, v - 0.5
        r = math.hypot(x, y)
        # Frame: a square of dark stone with a gold rim, the picture inside it.
        edge = min(u, v, 1 - u, 1 - v)
        if edge < 0.03:
            return mix((40, 30, 20), GOLD, edge / 0.03)
        if edge < 0.08:
            c = stone(u * 2, v * 2, 61)
            return mix(c, GOLD, max(0.0, 0.05 - abs(edge - 0.055)) * 25)
        c = mix((52, 22, 92), (8, 4, 18), min(1.0, r / 0.5))
        # The rune circle, with a few runes.
        d = min(abs(r - 0.32), abs(r - 0.26))
        for k in range(6):
            ang = k * math.pi / 3 + math.pi / 6
            d = min(d, rune_distance(x, y, k % len(RUNES), 0.29 * math.cos(ang), 0.29 * math.sin(ang), 0.045,
                                     ang + math.pi / 2))
        c = add_glow(c, d, 0.008)
        # A tall crystal in the middle: a diamond, lit from the upper left.
        cx, cy = x / 0.13, (y + 0.02) / 0.27
        inside = abs(cx) + abs(cy) < 1.0
        if inside:
            facet = 0.55 + 0.45 * (1 if cx < 0 else 0.5) * (1 if cy < 0 else 0.7)
            c = mix((30, 120, 200), (210, 250, 255), facet)
            c = mix(c, (255, 255, 255), max(0.0, 0.12 - abs(cx + 0.35 * cy)) * 6)
        else:
            # Its light around it.
            c = mix(c, GLOW, math.exp(-((abs(cx) + abs(cy) - 1.0) / 0.6) ** 2) * 0.45)
        return c

    names["icon"] = texture("Icon", 128, icon)
    return names


# ---------------------------------------------------------------------------------------------------------------------
# Meshes
# ---------------------------------------------------------------------------------------------------------------------

class Part:
    """Triangles of one material: vertices are (position, normal, uv)."""

    def __init__(self, material):
        self.material = material
        self.vertices = []
        self.triangles = []

    def quad(self, corners, uvs):
        """A flat face; corners in order around it. Its normal is worked out from the corners, facing the way the
        corners turn (counter-clockwise seen from the front)."""
        a, b, c = corners[0], corners[1], corners[2]
        n = cross(sub(b, a), sub(c, a))
        n = normalize(n)
        base = len(self.vertices)
        for p, uv in zip(corners, uvs):
            self.vertices.append((p, n, uv))
        for i in range(1, len(corners) - 1):
            # The game wants the turn the other way round from the normal (see docs/game/room-meshes.md).
            self.triangles.append((base, base + i + 1, base + i))

    def box(self, lo, hi, uv_scale=1.0, skip_bottom=True):
        """An axis-aligned box from lo to hi; up is -z, so lo[2] is its top when lo[2] < hi[2]."""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        top, bottom = min(z0, z1), max(z0, z1)
        u = lambda w: w * uv_scale
        # Top (facing -z).
        self.quad([(x0, y0, top), (x0, y1, top), (x1, y1, top), (x1, y0, top)],
                  [(0, 0), (0, u(y1 - y0)), (u(x1 - x0), u(y1 - y0)), (u(x1 - x0), 0)])
        h = bottom - top
        # Sides: +y, -y, +x, -x.
        self.quad([(x0, y1, top), (x0, y1, bottom), (x1, y1, bottom), (x1, y1, top)],
                  [(0, 0), (0, u(h)), (u(x1 - x0), u(h)), (u(x1 - x0), 0)])
        self.quad([(x1, y0, top), (x1, y0, bottom), (x0, y0, bottom), (x0, y0, top)],
                  [(0, 0), (0, u(h)), (u(x1 - x0), u(h)), (u(x1 - x0), 0)])
        self.quad([(x1, y1, top), (x1, y1, bottom), (x1, y0, bottom), (x1, y0, top)],
                  [(0, 0), (0, u(h)), (u(y1 - y0), u(h)), (u(y1 - y0), 0)])
        self.quad([(x0, y0, top), (x0, y0, bottom), (x0, y1, bottom), (x0, y1, top)],
                  [(0, 0), (0, u(h)), (u(y1 - y0), u(h)), (u(y1 - y0), 0)])

    def crystal(self, cx, cy, top, bottom, radius, sides=6):
        """A pointed crystal standing from `bottom` up to `top` (z values, up is -z)."""
        mid = bottom + (top - bottom) * 0.35
        ring = [(cx + radius * math.cos(2 * math.pi * k / sides), cy + radius * math.sin(2 * math.pi * k / sides), mid)
                for k in range(sides)]
        tip, foot = (cx, cy, top), (cx, cy, bottom)
        for k in range(sides):
            a, b = ring[k], ring[(k + 1) % sides]
            self.quad([tip, b, a], [(0.5, 0), (1, 1), (0, 1)])
            self.quad([foot, a, b], [(0.5, 1), (0, 0), (1, 0)])


def sub(a, b):
    return tuple(a[i] - b[i] for i in range(3))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def normalize(v):
    length = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / length for c in v)


FLOOR = -1.0
CEILING = -2.0
LODS = 16


def tag_chunk(tag, payload):
    """A chunk: its tag, its size (the whole chunk, these 8 bytes included), then its payload."""
    return tag + struct.pack("<I", len(payload) + 8) + payload


def cstring(text):
    return text.encode("latin-1") + b"\0"


def write_kmf(path, mesh_name, parts, materials):
    """materials: list of (name, texture name). parts: Part list, each naming its material's index."""
    parts = [p for p in parts if p.triangles]
    # Shared positions (GEOM), each vertex pointing at one.
    geom, geom_index = [], {}
    for p in parts:
        for pos, _, _ in p.vertices:
            key = tuple(round(c, 5) for c in pos)
            if key not in geom_index:
                geom_index[key] = len(geom)
                geom.append(key)
    xs = [g[0] for g in geom]; ys = [g[1] for g in geom]; zs = [g[2] for g in geom]
    centre = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2)
    radius = max(math.dist(centre, g) for g in geom)

    mat = b""
    for name, tex in materials:
        mat += tag_chunk(b"MAT2", cstring(name) + struct.pack("<I", 1) + cstring(tex)
                         + struct.pack("<Iff", 0, 0.0, 0.0) + cstring("DefaultEnvMap"))
    matl = tag_chunk(b"MATL", struct.pack("<I", len(materials)) + mat)

    head = tag_chunk(b"HEAD", cstring(mesh_name) + struct.pack("<II", len(parts), len(geom))
                     + struct.pack("<4f", *centre, radius) + struct.pack("<I", LODS))
    ctrl = tag_chunk(b"CTRL", struct.pack("<I", 0))
    heads, datas = b"", b""
    for p in parts:
        assert len(p.vertices) < 256, (mesh_name, len(p.vertices))
        pxs = [v[0] for v in p.vertices]
        c = tuple(sum(q[i] for q in pxs) / len(pxs) for i in range(3))
        r = max(math.dist(c, q) for q in pxs) or 1.0
        # Every level of detail has every triangle (the shapes are small).
        heads += tag_chunk(b"SPHD", struct.pack(f"<{LODS}I", *([len(p.triangles)] * LODS))
                           + struct.pack("<If", len(p.vertices), 1.0 / r))
        tri = b"".join(struct.pack("<3B", *t) for t in p.triangles) * LODS
        verts = b""
        for pos, n, (u, v) in p.vertices:
            gi = geom_index[tuple(round(c, 5) for c in pos)]
            uu = max(0, min(65535, int(round(u * 32768))))
            vv = max(0, min(65535, int(round(v * 32768))))
            verts += struct.pack("<3H3f", gi, uu, vv, *n)
        datas += tag_chunk(b"SPRS", struct.pack("<I", p.material) + tri + verts)
    sprs = tag_chunk(b"SPRS", heads + datas)
    geom_chunk = tag_chunk(b"GEOM", b"".join(struct.pack("<3f", *g) for g in geom))
    mesh = tag_chunk(b"MESH", head + ctrl + sprs + geom_chunk)
    body = tag_chunk(b"HEAD", struct.pack("<II", 1, 1)) + matl + mesh
    # KMSH: its size is the whole file; the version the game's own meshes have.
    data = b"KMSH" + struct.pack("<II", len(body) + 12, 17) + body
    with open(path, "wb") as f:
        f.write(data)


def floor_quarter(part):
    q = 0.25
    part.quad([(-q, -q, FLOOR), (-q, q, FLOOR), (q, q, FLOOR), (q, -q, FLOOR)],
              [(0, 0), (0, 1), (1, 1), (1, 0)])


def make_meshes(tex):
    os.makedirs(MESH_DIR, exist_ok=True)
    mats = {
        "floor": (f"{NAME} Floor", tex["floor"]),
        "edge": (f"{NAME} Floor Edge", tex["edge"]),
        "outer": (f"{NAME} Floor Outer", tex["outer"]),
        "inner": (f"{NAME} Floor Inner", tex["inner"]),
        "centre": (f"{NAME} Floor Centre", tex["centre"]),
        "wall": (f"{NAME} Wall", tex["wall"]),
        "wall_side": (f"{NAME} Wall Niche", tex["wall_side"]),
        "wall_rune": (f"{NAME} Wall Rune", tex["wall_rune"]),
        "wall_shelf": (f"{NAME} Wall Shelf", tex["wall_shelf"]),
        "crystal": (f"{NAME} Crystal", tex["crystal"]),
        "trim": (f"{NAME} Trim", tex["trim"]),
    }

    def build(index, recipe):
        used = []
        parts = {}

        def part(key):
            if key not in parts:
                used.append(key)
                parts[key] = Part(len(used) - 1)
            return parts[key]

        recipe(part)
        write_kmf(os.path.join(MESH_DIR, f"{NAME}{index}.kmf"), f"{NAME}{index}",
                  [parts[k] for k in used], [mats[k] for k in used])

    q = 0.25

    # 0-3: quarter floors. The glowing band is in the texture; the edge pieces also get a low gold-trimmed curb.
    def edge(part):
        floor_quarter(part("edge"))
        part("trim").box((-q, -q, FLOOR - 0.04), (q, -q + 0.06, FLOOR))

    def outer(part):
        floor_quarter(part("outer"))
        part("trim").box((-q, -q, FLOOR - 0.04), (q, -q + 0.06, FLOOR))
        part("trim").box((q - 0.06, -q + 0.06, FLOOR - 0.04), (q, q, FLOOR))

    def inner(part):
        floor_quarter(part("inner"))

    def inside(part):
        floor_quarter(part("floor"))

    build(0, edge)
    build(1, outer)
    build(2, inner)
    build(3, inside)

    # 4, 5: the halves of a wall's end: a stone face with a gold-trimmed pilaster.
    def wall_end(part):
        part("wall").quad([(-q, -q, CEILING), (-q, -q, FLOOR), (q, -q, FLOOR), (q, -q, CEILING)],
                          [(0, 0), (0, 1), (1, 1), (1, 0)])
        part("trim").box((-0.07, -q, CEILING), (0.07, -q + 0.06, FLOOR), uv_scale=2.0)

    build(4, wall_end)
    build(5, wall_end)

    # 6: the half beside a wall's end, with its painted niche and a small crystal in it.
    def wall_side(part):
        part("wall_side").quad([(-q, -q, CEILING), (-q, -q, FLOOR), (q, -q, FLOOR), (q, -q, CEILING)],
                               [(0, 0), (0, 1), (1, 1), (1, 0)])
        part("trim").box((-0.12, -q, FLOOR - 0.36), (0.12, -q + 0.07, FLOOR - 0.33))
        part("crystal").crystal(0.0, -q + 0.035, FLOOR - 0.52, FLOOR - 0.36, 0.025)

    build(6, wall_side)

    # 7: a middle wall with the rune circle and two stone ribs.
    h = 0.5

    def wall_rune(part):
        part("wall_rune").quad([(-h, -h, CEILING), (-h, -h, FLOOR), (h, -h, FLOOR), (h, -h, CEILING)],
                               [(0, 0), (0, 1), (1, 1), (1, 0)])
        for x in (-0.42, 0.42):
            part("trim").box((x - 0.04, -h, CEILING), (x + 0.04, -h + 0.07, FLOOR), uv_scale=2.0)

    build(7, wall_rune)

    # 8: a middle wall with a ledge of glowing crystals.
    def wall_shelf(part):
        part("wall_shelf").quad([(-h, -h, CEILING), (-h, -h, FLOOR), (h, -h, FLOOR), (h, -h, CEILING)],
                                [(0, 0), (0, 1), (1, 1), (1, 0)])
        part("trim").box((-0.36, -h, FLOOR - 0.48), (0.36, -h + 0.12, FLOOR - 0.44))
        for x, height, r in ((-0.22, 0.2, 0.03), (-0.08, 0.3, 0.04), (0.07, 0.24, 0.035), (0.22, 0.16, 0.028)):
            part("crystal").crystal(x, -h + 0.06, FLOOR - 0.48 - height, FLOOR - 0.48, r)

    build(8, wall_shelf)

    # 9: a whole tile inside the room: the magic circle, a low dais and a floating crystal.
    def centre(part):
        part("centre").quad([(-h, -h, FLOOR), (-h, h, FLOOR), (h, h, FLOOR), (h, -h, FLOOR)],
                            [(0, 0), (0, 1), (1, 1), (1, 0)])
        part("trim").box((-0.09, -0.09, FLOOR - 0.03), (0.09, 0.09, FLOOR))
        part("crystal").crystal(0.0, 0.0, FLOOR - 0.62, FLOOR - 0.22, 0.06)

    build(9, centre)


if __name__ == "__main__":
    textures = make_textures()
    make_meshes(textures)
    print("Arcane Vault art written to", os.path.join(MOD, "data"))

"""Santa Claus (Santa.cpp): the model that takes Horny's place, made from scratch, and its textures.

make_art.py runs this. It writes ..\\data\\EngineTextures\\Christmas_Santa*.png and ..\\SantaModel.h: the model as numbers. Nothing here
comes from the game's files; the model is only made to fit the size and stance of the creature it stands in for. Each corner
says which of the creature's bones it moves with, and Santa.cpp works out where those are in every frame of its animations.

A tile is 1.0 wide, up is -z, he faces +y and his right side is at -x.
"""
import math
import os

import make_art as m

# In Santa.cpp's order.
BONES = ("pelvis", "belly", "chest", "head", "upperArmR", "foreArmR", "handR", "upperArmL", "foreArmL", "handL",
         "thighR", "shinR", "footR", "thighL", "shinL", "footL")
# A fat man's arms hang further out than a thin one's: how far each arm, and the candy cane, is moved away from the body.
ARM_OUT = 0.072
# Where the arms begin. The creature's shoulders slide about on its chest; under a coat that would show, so this much of the
# sliding is taken back, for the arm and the hand and all.
SHOULDERS = {-1: (-0.098, 0.004, -0.535), 1: (0.112, 0.004, -0.535)}
HELD_BACK = 0.9
MOST_CORNERS, MOST_TRIANGLES = 256, 255
X, Y, Z = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)


def smooth(a, b, v):
    t = max(0.0, min(1.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Skin(m.Part):
    """A part whose corners also have bones: skin(position) gives {bone: weight}. out: -1 or 1 for the side of an arm, else 0."""

    def __init__(self, texture, skin, out=0):
        super().__init__(texture)
        self.skin, self.out = skin, out

    def grid(self, rows, columns, place, normal, area):
        """rows + 1 by columns + 1 corners. place and normal take (row, column) from 0 to 1."""
        first = len(self.corners)
        for i in range(rows + 1):
            for j in range(columns + 1):
                r, c = i / rows, j / columns
                self.corners.append((place(r, c), m.unit(normal(r, c)), (area[0] + (area[2] - area[0]) * c, area[1] + (area[3] - area[1]) * r)))
        for i in range(rows):
            for j in range(columns):
                a = first + i * (columns + 1) + j
                b = a + columns + 1
                self.triangle(a, a + 1, b)
                self.triangle(a + 1, b + 1, b)

    def blob(self, centre, size, sides, steps, area, turn=(X, Y, Z)):
        """An egg: size is its three radii along the axes in turn."""
        def at(r, c):
            p, t = math.pi * r, 2 * math.pi * c
            return (math.sin(p) * math.sin(t), math.sin(p) * math.cos(t), -math.cos(p))

        def along(v):
            return m.add(m.add(m.scale(turn[0], v[0]), m.scale(turn[1], v[1])), m.scale(turn[2], v[2]))
        self.grid(steps, sides, lambda r, c: m.add(centre, along([a * b for a, b in zip(at(r, c), size)])),
                  lambda r, c: along([a / b for a, b in zip(at(r, c), size)]), area)

    def pipe(self, path, sides, area, squash=1.0):
        """A skin along a path of (point, radius)."""
        points = [p for p, _ in path]
        ahead = [m.unit(m.sub(points[min(i + 1, len(points) - 1)], points[max(i - 1, 0)])) for i in range(len(points))]
        side = m.unit(m.cross(ahead[0], (0.31, 0.95, 0.02) if abs(ahead[0][1]) < 0.8 else X))
        rings = []
        for i, (point, radius) in enumerate(path):
            side = m.unit(m.sub(side, m.scale(ahead[i], m.dot(side, ahead[i]))))
            other = m.cross(ahead[i], side)
            before, after = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
            lean = (before[1] - after[1]) / max(math.dist(before[0], after[0]), 1e-6)
            rings.append((point, radius, side, other, m.scale(ahead[i], lean)))
        first = len(self.corners)
        for i, (point, radius, side, other, lean) in enumerate(rings):
            for j in range(sides + 1):
                t = 2 * math.pi * j / sides
                out = m.add(m.scale(side, math.cos(t)), m.scale(other, math.sin(t) * squash))
                self.corners.append((m.add(point, m.scale(out, radius)), m.unit(m.add(m.unit(out), lean)),
                                     (area[0] + (area[2] - area[0]) * j / sides, area[1] + (area[3] - area[1]) * i / (len(rings) - 1))))
        for i in range(len(rings) - 1):
            for j in range(sides):
                a = first + i * (sides + 1) + j
                b = a + sides + 1
                self.triangle(a, a + 1, b)
                self.triangle(a + 1, b + 1, b)

    def lathe(self, rings, sides, area):
        """Rings lying flat: (z, middle y, radius x, radius to the front, radius to the back). u = 0.5 is the front."""
        def ring(r):
            s = r * (len(rings) - 1)
            k = min(int(s), len(rings) - 2)
            return [a + (b - a) * (s - k) for a, b in zip(rings[k], rings[k + 1])]

        def place(r, c):
            z, middle, rx, front, back = ring(r)
            t = 2 * math.pi * (c - 0.5)
            return (math.sin(t) * rx, middle + math.cos(t) * (front if math.cos(t) > 0 else back), z)

        def normal(r, c):
            e = 0.5 / (len(rings) - 1)
            down = m.sub(place(min(r + e, 1), c), place(max(r - e, 0), c))
            around = m.sub(place(r, c + 0.01), place(r, c - 0.01))
            n = m.cross(around, down)
            p = place(r, c)
            return n if m.dot(n, (p[0], p[1] - ring(r)[1], 0.0)) >= 0 else m.scale(n, -1)
        self.grid(len(rings) - 1, sides, place, normal, area)


# ---- Bones by place -----------------------------------------------------------------------------------------------------

def only(bone):
    return lambda p: {bone: 1.0}


def trunk(p):
    """Coat: chest, belly and pelvis from the top down, and the skirt also with the legs, each side more with its own."""
    up, down = smooth(-0.49, -0.555, p[2]), smooth(-0.43, -0.345, p[2])
    legs = 0.55 * smooth(-0.335, -0.23, p[2])
    left = smooth(-0.10, 0.10, p[0])
    weights = {"chest": up, "pelvis": down * (1 - legs), "belly": (1 - up) * (1 - down), "thighL": down * legs * left, "thighR": down * legs * (1 - left)}
    return {bone: w for bone, w in weights.items() if w > 0.004}


def between(joints):
    """Along a limb: [(bone, point where the next one starts)...]; each joint is bent over a short way."""
    def skin(p):
        weights, left = {}, 1.0
        for bone, joint, ahead in joints:
            passed = 1.0 if joint is None else 1 - smooth(-0.026, 0.026, m.dot(m.sub(p, joint), ahead))
            if left * passed > 0.004:
                weights[bone] = weights.get(bone, 0) + left * passed
            left *= 1 - passed
        return weights
    return skin


# ---- The model ----------------------------------------------------------------------------------------------------------

# Where things are in the trim texture: left, top, right, bottom.
FUR, LEATHER, RED, GOLD = (0.02, 0.02, 0.98, 0.23), (0.02, 0.27, 0.98, 0.48), (0.02, 0.52, 0.98, 0.73), (0.02, 0.77, 0.23, 0.98)
COAL = (0.29, 0.79, 0.45, 0.96)
WHOLE = (0.0, 0.0, 1.0, 1.0)
COAT, TRIM, FACE, BEARD, CANE, HAT = "Christmas_SantaCoat", "Christmas_SantaTrim", "Christmas_SantaFace", "Christmas_SantaBeard", "Christmas_SantaCane", "Christmas_SantaHat"


def ring_rope(part, z, middle, rx, front, back, thick, sides, around=6, area=FUR):
    """A rope of fur lying around the body."""
    def flat(c):
        t = 2 * math.pi * (c - 0.5)
        return (math.sin(t) * rx, middle + math.cos(t) * (front if math.cos(t) > 0 else back), z)

    def out(c):
        d = m.sub(flat(c + 0.005), flat(c - 0.005))
        return m.unit((-d[1], d[0], 0.0)) if m.dot((-d[1], d[0], 0.0), m.sub(flat(c), (0, middle, z))) > 0 else m.unit((d[1], -d[0], 0.0))

    def normal(r, c):
        t = 2 * math.pi * r
        return m.add(m.scale(out(c), math.cos(t)), (0, 0, math.sin(t)))
    part.grid(around, sides, lambda r, c: m.add(flat(c), m.scale(normal(r, c), thick)), normal, area)


def make_coat():
    # From the collar down to the hem: a round belly over the belt. Texture v follows the rings.
    rings = [(-0.602, 0.050, 0.050, 0.045, 0.048), (-0.585, 0.035, 0.085, 0.066, 0.066), (-0.560, 0.018, 0.125, 0.096, 0.082),
             (-0.525, 0.008, 0.143, 0.126, 0.098), (-0.480, 0.004, 0.160, 0.168, 0.108), (-0.435, 0.000, 0.177, 0.200, 0.112),
             (-0.395, -0.004, 0.184, 0.209, 0.113), (-0.360, -0.010, 0.179, 0.200, 0.110), (-0.325, -0.016, 0.171, 0.180, 0.110),
             (-0.285, -0.020, 0.168, 0.164, 0.114), (-0.235, -0.022, 0.176, 0.168, 0.122)]
    coat = Skin(COAT, trunk)
    coat.lathe(rings, 20, WHOLE)
    inside = Skin(TRIM, trunk)   # The skirt's lining, seen from below.
    z, middle, rx, front, back = rings[-1]
    inside.grid(1, 20, lambda r, c: (math.sin(2 * math.pi * c) * rx * (1 - r), middle + math.cos(2 * math.pi * c) * (front if math.cos(2 * math.pi * c) > 0 else back) * (1 - r), z - 0.045 * r),
                lambda r, c: (0.0, 0.0, 1.0), LEATHER)
    fur = Skin(TRIM, trunk)
    ring_rope(fur, z, middle, rx, front, back, 0.021, 20)
    collar = Skin(TRIM, trunk)
    ring_rope(collar, -0.588, 0.042, 0.078, 0.066, 0.062, 0.021, 14)
    belt = Skin(TRIM, trunk)
    belt.lathe([(-0.383, -0.007, 0.1830, 0.2070, 0.1140), (-0.381, -0.007, 0.1900, 0.2145, 0.1215), (-0.344, -0.013, 0.1840, 0.2010, 0.1185),
                (-0.342, -0.013, 0.1740, 0.1910, 0.1090)], 20, LEATHER)
    # The buckle: a gold frame on the belt, with the belt's leather showing in it.
    buckle = Skin(TRIM, trunk)

    def frame(r, c):
        corner = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
        k = min(int(c * 4), 3)
        a, b = corner[k], corner[k + 1]
        t = c * 4 - k
        x, z_ = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        size, lift = ((0.040, 0.0), (0.040, 0.007), (0.026, 0.007), (0.026, 0.0))[round(r * 3)]
        return (x * size, 0.195 + lift - 0.36 * (z_ * size), -0.3625 + z_ * size)
    buckle.grid(3, 4, frame, lambda r, c: m.add((0.0, 1.0, -0.1), m.scale(m.sub(frame(r, c), (0, 0.195, -0.3625)), (12, 3, -3, -10)[round(r * 3)])), GOLD)
    buttons = Skin(TRIM, trunk)
    for z_, y in ((-0.520, 0.140), (-0.478, 0.173), (-0.435, 0.201)):
        buttons.blob((0.0, y, z_), (0.012, 0.007, 0.012), 6, 4, COAL)
    return [coat, inside, fur, collar, belt, buckle, buttons]


def make_arm(side):
    right = side < 0
    name = "R" if right else "L"
    shoulder, elbow, wrist, hand = ((SHOULDERS[-1], (-0.108, 0.020, -0.425), (-0.114, 0.058, -0.338), (-0.126, 0.080, -0.286)) if right else
                                    (SHOULDERS[1], (0.132, -0.018, -0.430), (0.120, 0.016, -0.362), (0.113, 0.038, -0.318)))
    upper, fore = "upperArm" + name, "foreArm" + name

    def skin(p):
        bent = between([(upper, elbow, m.unit(m.sub(wrist, shoulder))), (fore, None, None)])(p)
        body = 0.55 * (1 - smooth(0.0, 0.05, m.dot(m.sub(p, shoulder), m.unit(m.sub(elbow, shoulder)))))
        weights = {bone: w * (1 - body) for bone, w in bent.items()}
        if body > 0.004:
            weights["chest"] = body
        return weights
    mid = lambda a, b, t: m.add(a, m.scale(m.sub(b, a), t))
    sleeve = Skin(TRIM, skin, side)
    top = m.add(shoulder, (side * -0.060, -0.002, -0.004))
    sleeve.pipe([(top, 0.040), (mid(top, shoulder, 0.5), 0.053), (m.add(shoulder, (side * 0.004, 0.0, 0.010)), 0.056), (mid(shoulder, elbow, 0.45), 0.057), (elbow, 0.052),
                 (mid(elbow, wrist, 0.5), 0.047), (mid(elbow, wrist, 0.92), 0.043)], 10, RED)
    # The cuff, and a black mitten: a fist with a thumb.
    ahead = m.unit(m.sub(hand, wrist))
    cuff = Skin(TRIM, only(fore), side)
    start = mid(elbow, wrist, 0.86)
    cuff.pipe([(start, 0.030), (m.add(start, m.scale(ahead, 0.002)), 0.054), (m.add(start, m.scale(ahead, 0.016)), 0.060), (m.add(start, m.scale(ahead, 0.030)), 0.054),
               (m.add(start, m.scale(ahead, 0.033)), 0.026)], 10, FUR)
    mitten = Skin(TRIM, only("hand" + name), side)
    across = m.unit(m.cross(ahead, X))
    mitten.blob(hand, (0.033, 0.036, 0.040), 9, 6, LEATHER, (X, m.unit(m.cross(m.scale(ahead, -1), X)), m.scale(ahead, -1)))
    mitten.blob(m.add(hand, m.add(m.scale(across, -0.030), m.scale(ahead, -0.004))), (0.015, 0.015, 0.024), 6, 4, LEATHER, (X, across, ahead))
    return [sleeve, cuff, mitten]


def make_leg(side):
    name = "L" if side > 0 else "R"
    hip, knee, ankle = (side * 0.062, -0.045, -0.345), (side * 0.064, 0.000, -0.200), (side * 0.076, -0.026, -0.078)
    skin = between([("thigh" + name, knee, m.unit(m.sub(ankle, hip))), ("shin" + name, None, None)])
    mid = lambda a, b, t: m.add(a, m.scale(m.sub(b, a), t))
    trousers = Skin(TRIM, skin)
    trousers.pipe([(hip, 0.070), (mid(hip, knee, 0.5), 0.066), (knee, 0.058), (mid(knee, ankle, 0.45), 0.052)], 9, RED)
    boot = Skin(TRIM, between([("shin" + name, ankle, Z), ("foot" + name, None, None)]))
    boot.pipe([(mid(knee, ankle, 0.28), 0.049), (mid(knee, ankle, 0.75), 0.047), (m.add(ankle, (0, 0.004, 0.024)), 0.047), (m.add(ankle, (0, 0.010, 0.058)), 0.046)], 9, LEATHER)
    boot.blob((side * 0.083, 0.024, -0.037), (0.046, 0.080, 0.037), 10, 6, LEATHER)
    cuff = Skin(TRIM, only("shin" + name))
    top = mid(knee, ankle, 0.22)
    down = m.unit(m.sub(ankle, knee))
    cuff.pipe([(m.add(top, m.scale(down, -0.004)), 0.030), (top, 0.058), (m.add(top, m.scale(down, 0.015)), 0.064), (m.add(top, m.scale(down, 0.030)), 0.058),
               (m.add(top, m.scale(down, 0.034)), 0.034)], 10, FUR)
    return [trousers, boot, cuff]


def make_head():
    head = only("head")
    middle = (0.0, 0.096, -0.648)
    face = Skin(FACE, head)
    face.blob(middle, (0.062, 0.062, 0.066), 14, 9, WHOLE)
    face.blob((0.0, 0.164, -0.640), (0.0150, 0.0165, 0.0140), 8, 5, (0.02, 0.86, 0.14, 0.98))   # The nose, red with cold.
    eyes = Skin(TRIM, head)
    for s in (-1, 1):
        eyes.blob((s * 0.0235, 0.1500, -0.6620), (0.0080, 0.0055, 0.0095), 6, 4, COAL)
        face.blob((s * 0.064, 0.094, -0.647), (0.010, 0.014, 0.019), 6, 4, (0.02, 0.86, 0.14, 0.98))   # An ear.
    hair = Skin(BEARD, head)
    # The beard: from ear to ear, full, down onto the chest, coming to a soft point.
    beard = [(-0.645, 0.100, 0.066, 0.052), (-0.622, 0.108, 0.073, 0.062), (-0.595, 0.118, 0.075, 0.070), (-0.565, 0.128, 0.068, 0.071),
             (-0.532, 0.138, 0.055, 0.064), (-0.500, 0.148, 0.037, 0.049), (-0.474, 0.156, 0.016, 0.027), (-0.464, 0.158, 0.002, 0.004)]

    def ring(r):
        s = r * (len(beard) - 1)
        k = min(int(s), len(beard) - 2)
        return [a + (b - a) * (s - k) for a, b in zip(beard[k], beard[k + 1])]

    def place(r, c):
        z, y, rx, ry = ring(r)
        t = 2 * math.pi * (c - 0.5)
        locks = 1 + 0.055 * math.cos(t * 7 + r * 5) * min(1.0, r * 3)
        # Open at the mouth's height, where the face is: the top edge dips there.
        dip = 0.030 * max(0.0, 1 - r * 5) * max(0.0, math.cos(t)) ** 3
        return (math.sin(t) * rx * locks, y + math.cos(t) * (ry if math.cos(t) > 0 else ry * 0.55) * locks - dip * 0.6, z + dip)

    def normal(r, c):
        n = m.cross(m.sub(place(r, c + 0.01), place(r, c - 0.01)), m.sub(place(min(r + 0.06, 1), c), place(max(r - 0.06, 0), c)))
        p = place(r, c)
        return n if m.dot(n, (p[0], p[1] - 0.10, 0.25 * (r - 0.5))) >= 0 else m.scale(n, -1)
    hair.grid(len(beard) - 1, 16, place, normal, WHOLE)
    tash = Skin(BEARD, head)
    for s in (-1, 1):
        out = m.unit((s * 0.90, -0.28, 0.42))
        ahead = m.unit(m.cross(out, (0.0, 0.3, 1.0)))
        tash.blob((s * 0.0265, 0.162, -0.6205), (0.0320, 0.0135, 0.0130), 8, 5, (0.1, 0.1, 0.6, 0.6), (out, ahead, m.cross(out, ahead)))
        brow = m.unit((s * 0.95, -0.24, 0.10))
        tash.blob((s * 0.0250, 0.1535, -0.6790), (0.0185, 0.0075, 0.0070), 7, 4, (0.1, 0.1, 0.6, 0.6), (brow, m.unit(m.cross(Z, brow)), Z))
    back = Skin(BEARD, head)   # Hair at the sides and back, under the hat.
    back.lathe([(-0.700, 0.086, 0.060, 0.020, 0.062), (-0.670, 0.086, 0.070, 0.030, 0.072), (-0.635, 0.088, 0.074, 0.030, 0.076), (-0.600, 0.090, 0.064, 0.020, 0.068),
                (-0.585, 0.090, 0.040, 0.010, 0.046)], 12, WHOLE)
    # His neck, for when he throws his head back: hair and collar meet on it.
    neck = Skin(BEARD, lambda p: {b: w for b, w in (("head", smooth(-0.580, -0.625, p[2])), ("chest", 1 - smooth(-0.580, -0.625, p[2]))) if w > 0.004})
    neck.pipe([((0.0, 0.030, -0.555), 0.092), ((0.0, 0.040, -0.585), 0.070), ((0.0, 0.062, -0.605), 0.050), ((0.0, 0.085, -0.635), 0.046)], 10, WHOLE)
    return [face, eyes, hair, tash, back, neck] + make_hat((0.0, 0.088, -0.690), m.unit((0.06, -0.20, -1.0)), 0.175, 0.066)


def make_hat(rim, up, h, r, flop=(0.86, -0.50, 0.06)):
    """A fur rim, and the felt falling over. up: which way it stands, h its height, r its width, flop where it falls."""
    head = only("head")
    felt = Skin(HAT, head)
    flop = m.unit(flop)

    def along(t, over, size):
        return (m.add(rim, m.add(m.scale(up, t * h), m.scale(flop, over * h))), r * size)
    felt.pipe([along(0.02, 0, 1.02), along(0.18, 0.00, 1.04), along(0.38, 0.03, 0.92), along(0.58, 0.14, 0.72), along(0.70, 0.36, 0.50), along(0.66, 0.60, 0.34),
               along(0.50, 0.78, 0.20)], 12, (0.02, 0.05, 0.98, 0.45))
    fur = Skin(HAT, head)
    fur.pipe([along(-0.07, 0, 0.90), along(-0.08, 0, 1.12), along(0.00, 0, 1.24), along(0.09, 0, 1.20), along(0.13, 0, 0.98)], 12, (0.02, 0.55, 0.98, 0.95))
    bobble = 0.027 * h / 0.175
    fur.blob(along(0.42, 0.84, 1)[0], (bobble, bobble, bobble), 8, 6, (0.02, 0.55, 0.98, 0.95))
    return [felt, fur]


def make_cane(thick=0.0215, hook=0.072, out=-1):
    """A candy cane as tall as he is, held as the hand holds it: straight, then bent over in a hook."""
    foot, top, toward = (-0.050, -0.178, -0.158), (-0.212, 0.392, -0.428), (-0.300, 0.449, -0.110)
    ahead = m.unit(m.sub(top, foot))
    bend = m.sub(toward, top)
    bend = m.unit(m.sub(bend, m.scale(ahead, m.dot(bend, ahead))))
    path = [(m.add(foot, m.scale(ahead, -0.003)), 0.004), (foot, thick * 0.75), (m.add(foot, m.scale(ahead, 0.010)), thick)]
    long = math.dist(foot, top)
    path += [(m.add(foot, m.scale(ahead, long * t)), thick) for t in (0.2, 0.4, 0.6, 0.8, 1.0)]
    centre = m.add(top, m.scale(bend, hook))
    for k in range(1, 9):
        t = math.pi * 1.08 * k / 8
        path.append((m.add(centre, m.add(m.scale(bend, -hook * math.cos(t)), m.scale(ahead, hook * math.sin(t)))), thick))
    last, before = path[-1][0], path[-2][0]
    tip = m.unit(m.sub(last, before))
    path += [(m.add(last, m.scale(tip, 0.009)), thick * 0.75), (m.add(last, m.scale(tip, 0.012)), 0.004)]
    cane = Skin(CANE, only("handR"), out)
    cane.pipe(path, 8, (0.0, 0.0, 1.0, 1.0))
    # The stripes go by how far along the cane a corner is, not by its ring.
    lengths = [0.0]
    for a, b in zip(path, path[1:]):
        lengths.append(lengths[-1] + math.dist(a[0], b[0]))
    cane.corners = [(p, n, (uv[0], 1.9 * lengths[i // 9] / lengths[-1])) for i, (p, n, uv) in enumerate(cane.corners)]
    return [cane]


# ---- Horny himself, dressed up -------------------------------------------------------------------------------------------
#
# These sit on his own body, so they are made to its measures: in his standing pose his waist and ribs are about this far from
# a line through them at y = -0.02, by height, in 16 directions from the front around by his left.

BODY = ((-0.485, (62, 67, 83, 88, 95, 87, 76, 68, 65, 63, 70, 74, 78, 73, 78, 67)), (-0.460, (52, 55, 63, 66, 69, 72, 72, 64, 61, 59, 62, 56, 53, 50, 57, 51)),
        (-0.440, (34, 37, 45, 52, 54, 63, 63, 60, 57, 54, 52, 45, 36, 35, 39, 35)), (-0.420, (19, 20, 27, 39, 40, 51, 54, 56, 54, 44, 42, 28, 21, 21, 24, 20)),
        (-0.395, (14, 15, 20, 34, 41, 54, 58, 56, 54, 46, 47, 29, 22, 19, 18, 15)))
BULB = "Christmas_LightBulb"
WIRE_AREA, CAP_AREA, RED_AREA, GREEN_AREA = (0.02, 0.02, 0.98, 0.12), (0.02, 0.17, 0.98, 0.28), (0.04, 0.32, 0.46, 0.98), (0.54, 0.32, 0.96, 0.98)


def body_at(z, turn):
    """A point on his skin. turn: 0 the front, a quarter his left side."""
    below = next((i for i in range(1, len(BODY)) if z <= BODY[i][0]), len(BODY) - 1)
    (za, a), (zb, b) = BODY[below - 1], BODY[below]
    t = max(0.0, min(1.0, (z - za) / (zb - za)))
    at = turn % 1.0 * 16
    k, f = int(at) % 16, at % 1.0
    ring = [x + (y - x) * t for x, y in zip(a, b)]
    far = (ring[k] + (ring[(k + 1) % 16] - ring[k]) * f) / 1000
    return (math.sin(2 * math.pi * turn) * far, -0.02 + math.cos(2 * math.pi * turn) * far, z)


def lights(path, apart, size, skin):
    """A wire along [(point, outward)...] with bulbs standing out from it, red and green in turn."""
    wire = Skin(BULB, skin)
    wire.pipe([(m.add(p, m.scale(o, 0.004)), 0.0030) for p, o in path], 4, WIRE_AREA)
    bulbs = Skin(BULB, skin)
    gone, count = apart * 0.6, 0
    for (a, oa), (b, ob) in zip(path, path[1:]):
        step = math.dist(a, b)
        while gone <= step:
            t = gone / step
            p, o = m.add(a, m.scale(m.sub(b, a), t)), m.unit(m.add(oa, m.scale(m.sub(ob, oa), t)))
            side = m.unit(m.cross(o, (0.2, 0.3, 1.0)))
            axes = (side, m.cross(o, side), m.scale(o, -1))
            bulbs.pipe([(m.add(p, m.scale(o, 0.003)), size * 0.55), (m.add(p, m.scale(o, 0.003 + size * 0.8)), size * 0.5)], 5, CAP_AREA)
            bulbs.blob(m.add(p, m.scale(o, 0.003 + size * 1.9)), (size * 0.85, size * 0.85, size * 1.35), 6, 5, GREEN_AREA if count % 2 else RED_AREA, axes)
            gone += apart
            count += 1
        gone -= step
    return [wire, bulbs]


def festive():
    """What Horny wears and holds when he stays himself."""
    parts = make_cane(0.0165, 0.064, 0)
    # Over the top of his skull; the horns come out under the rim.
    parts += make_hat((0.004, 0.103, -0.6570), m.unit((0.03, -0.16, -1.0)), 0.130, 0.0430, (0.30, -0.95, 0.06))

    def waist(p):
        up = smooth(-0.440, -0.500, p[2])
        return {b: w for b, w in (("chest", 0.5 * up), ("belly", 1 - 0.5 * up)) if w > 0.004}
    # Two and a half times around him, from the ribs down to the waist.
    around = []
    for i in range(51):
        t = i / 50
        z, turn = -0.470 + 0.076 * t, 0.06 + 2.5 * t
        # Over the hollows, as a tight wire runs.
        far = max(math.hypot(q[0], q[1] + 0.02) * math.cos(2 * math.pi * d) for d in (-0.07, -0.035, 0, 0.035, 0.07) for q in (body_at(z, turn + d), body_at(z - 0.008, turn + d)))
        out = (math.sin(2 * math.pi * turn), math.cos(2 * math.pi * turn), 0.0)
        around.append((m.add((0.0, -0.02, z), m.scale(out, far + 0.001)), out))
    parts += lights(around, 0.048, 0.0095, waist)
    # And around each horn.
    for horn in (((0.044, 0.107, -0.650), (0.098, 0.129, -0.692), (0.140, 0.137, -0.733)), ((-0.034, 0.107, -0.650), (-0.089, 0.129, -0.692), (-0.130, 0.137, -0.732))):
        path = []
        for i in range(29):
            t = 0.18 + 0.72 * i / 28
            a, b, f = (horn[0], horn[1], t * 2) if t < 0.5 else (horn[1], horn[2], t * 2 - 1)
            along = m.unit(m.sub(b, a))
            side = m.unit(m.cross(along, Y))
            turn = 2 * math.pi * 3.2 * t
            out = m.add(m.scale(side, math.cos(turn)), m.scale(m.cross(along, side), math.sin(turn)))
            path.append((m.add(m.add(a, m.scale(m.sub(b, a), f)), m.scale(out, 0.0125 * (1 - t) + 0.002)), out))
        parts += lights(path, 0.034, 0.0070, only("head"))
    return joined_up(parts)


def model():
    return joined_up(make_coat() + make_arm(-1) + make_arm(1) + make_leg(-1) + make_leg(1) + make_head() + make_cane())


def joined_up(parts):
    # Those with the same texture and arm side together, as far as one part of a mesh can hold.
    joined = []
    for part in parts:
        for p, n, uv in part.corners:
            assert 0.0 <= min(uv) and max(uv) < 2.0
        corners = [(p, n, uv, part.skin(p), part.out) for p, n, uv in part.corners]
        home = next((j for j in joined if j[0] == part.material and len(j[1]) + len(corners) <= MOST_CORNERS and len(j[2]) + len(part.triangles) <= MOST_TRIANGLES), None)
        if home is None:
            joined.append(home := (part.material, [], []))
        first = len(home[1])
        home[1].extend(corners)
        home[2].extend(tuple(c + first for c in t) for t in part.triangles)
    split = []
    for texture, corners, triangles in joined:   # One too large for a part is cut up by its triangles.
        while triangles:
            numbers, kept, took = {}, [], []
            for t in triangles:
                new = [c for c in t if c not in numbers]
                if len(took) == MOST_TRIANGLES or len(numbers) + len(new) > MOST_CORNERS:
                    break
                for c in new:
                    numbers[c] = len(kept)
                    kept.append(corners[c])
                took.append(tuple(numbers[c] for c in t))
            split.append((texture, kept, took))
            triangles = triangles[len(took):]
    return split


# ---- Textures -----------------------------------------------------------------------------------------------------------

def felt_red(u, v, seed=41):
    n = 0.5 * m.noise(u * 24, v * 24, seed, 24) + 0.5 * m.noise(u * 64, v * 64, seed + 1, 64)
    return m.mix((132, 8, 14), (206, 26, 30), n * 1.15 + 0.05)


def coat(u, v):
    c = felt_red(u, v)
    # Soft folds in the skirt, and darker under the belt.
    if v > 0.72:
        c = m.scale(c, 0.86 + 0.16 * math.sin(u * math.pi * 2 * 11 + m.noise(u * 6, v * 3, 43, 6) * 3))
    c = m.scale(c, 1 - 0.35 * max(0.0, 1 - abs(v - 0.74) * 16))
    # The white fur down the front, from the collar to the hem.
    d = abs(u - 0.5) / 0.030 + 0.22 * (m.noise(u * 48, v * 26, 44, 64) - 0.5)
    if d < 1:
        return m.mix((176, 182, 198), (255, 255, 255), (1 - d) * 2.2 + 0.25 * m.noise(u * 64, v * 40, 45, 64))
    return m.scale(c, 0.72 + 0.28 * min(1.0, (d - 1) * 1.6))


def trim(u, v):
    if v < 0.25:
        return m.fur(u, v)
    if v < 0.5:
        n = 0.6 * m.noise(u * 10, v * 40, 51, 64) + 0.4 * m.noise(u * 60, v * 60, 52, 64)
        return m.mix((16, 15, 18), (62, 58, 62), n * n * 1.5)
    if v < 0.75:
        return felt_red(u, v, 53)
    if u < 0.25:
        return m.mix((176, 120, 24), (255, 226, 120), 0.5 + 0.5 * math.sin((u + v) * 60) * 0.6)
    return (14, 12, 14)


def face(u, v):
    if v > 0.84 and u < 0.16:
        return m.mix((214, 92, 80), (240, 132, 112), m.noise(u * 40, v * 40, 61, 64))
    c = m.mix((224, 164, 132), (246, 196, 164), 0.5 * m.noise(u * 12, v * 12, 62, 12) + 0.4)
    # The front of his face is at u 0 and 1 (the blob starts at +y). Rosy cheeks, and whites for the eyes.
    x = ((u + 0.5) % 1.0 - 0.5) * 2 * math.pi
    for s in (-1, 1):
        c = m.mix(c, (226, 84, 76), 0.85 * max(0.0, 1 - math.hypot((x - s * 0.56) / 0.42, (v - 0.545) / 0.10)))
        c = m.mix(c, (252, 250, 246), 5 * max(0.0, 1 - math.hypot((x - s * 0.40) / 0.21, (v - 0.435) / 0.062)))
    return c


def beard(u, v):
    strand = 0.6 * m.noise(u * 28 + 1.6 * m.noise(u * 4, v * 4, 71, 4), v * 5, 72, 28) + 0.4 * m.noise(u * 64, v * 10, 73, 64)
    return m.mix((184, 188, 200), (255, 255, 255), strand * 1.35)


def cane(u, v):
    # Four wide red stripes with a thin one between, winding once around.
    s = (u + v * 4) % 1.0
    edge = lambda a, b: max(0.0, min(1.0, (min(s - a, b - s)) * 26))
    red = max(edge(0.08, 0.52), edge(0.70, 0.79))
    return m.mix((250, 248, 246), (206, 14, 26), red)


# ---- His pictures in the panel and the menus: the model itself, drawn here ------------------------------------------------------

SHADES = {}


def draw(parts, size, turn, look_down, zoom, middle, background, light=(0.45, 0.75, -0.75)):
    """The parts seen from the front and turned by `turn`, over background(u, v). Drawn at twice the size and halved, for smooth
    edges. Returns a function of u and v for write_texture."""
    n = size * 2
    ct, st, cd, sd = math.cos(turn), math.sin(turn), math.cos(look_down), math.sin(look_down)
    light = m.unit(light)

    def rotate(p):
        return (p[0] * ct - p[1] * st, p[0] * st + p[1] * ct, p[2])
    pixels = [[background((x + 0.5) / n, (y + 0.5) / n) for x in range(n)] for y in range(n)]
    depth = [[1e9] * n for _ in range(n)]
    for texture, corners, triangles in parts:
        shade = SHADES[texture]
        seen = []
        for p, normal, uv, _, out in corners:
            q = rotate(m.sub(m.add(p, (out * ARM_OUT, 0.0, 0.0)), middle))
            seen.append((n / 2 - q[0] * zoom * n, n / 2 + (q[2] * cd + q[1] * sd) * zoom * n, q[2] * sd - q[1] * cd, rotate(normal), uv))
        for t in triangles:
            a, b, c = (seen[i] for i in t)
            area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(area) < 1e-9:
                continue
            for y in range(max(0, math.floor(min(a[1], b[1], c[1]))), min(n - 1, math.ceil(max(a[1], b[1], c[1]))) + 1):
                for x in range(max(0, math.floor(min(a[0], b[0], c[0]))), min(n - 1, math.ceil(max(a[0], b[0], c[0]))) + 1):
                    v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
                    w = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
                    u = 1 - v - w
                    if min(u, v, w) < -1e-6:
                        continue
                    z = u * a[2] + v * b[2] + w * c[2]
                    if z >= depth[y][x]:
                        continue
                    depth[y][x] = z
                    normal = m.unit(tuple(u * a[3][i] + v * b[3][i] + w * c[3][i] for i in range(3)))
                    tu, tv = (u * a[4][i] + v * b[4][i] + w * c[4][i] for i in (0, 1))
                    pixels[y][x] = m.scale(shade(tu % 1.0, tv % 1.0)[:3], 0.42 + 0.74 * max(0.0, m.dot(normal, light)))

    def halved(u, v):
        x, y = int(u * size) * 2, int(v * size) * 2
        four = (pixels[y][x], pixels[y][x + 1], pixels[y + 1][x], pixels[y + 1][x + 1])
        return tuple(sum(min(255, p[i]) for p in four) / 4 for i in range(3))
    return halved


def night(u, v):
    """A cold evening sky with snow falling, darker at the edges."""
    c = m.mix((20, 30, 66), (74, 104, 160), v * 0.9 + 0.15 * m.noise(u * 4, v * 4, 91, 8))
    for seed, cells, least in ((92, 8, 0.17), (93, 14, 0.20)):
        x, y = u * cells, v * cells
        cell = (math.floor(x), math.floor(y))
        if m.noise(cell[0], cell[1], seed + 9, 64) < 0.52:
            continue
        at = (0.2 + 0.6 * m.noise(cell[0], cell[1], seed, 64), 0.2 + 0.6 * m.noise(cell[0], cell[1], seed + 5, 64))
        d = math.hypot(x - cell[0] - at[0], y - cell[1] - at[1])
        c = m.mix(c, (246, 250, 255), (least - d) * 9)
    return m.scale(c, 1 - 0.55 * max(0.0, math.hypot(u - 0.5, v - 0.5) - 0.32) * 2)


def magic(u, v):
    """For the spell that calls him: rays of red and gold from the middle."""
    x, y = u - 0.5, v - 0.5
    d = math.hypot(x, y)
    ray = 0.5 + 0.5 * math.cos(math.atan2(y, x) * 12)
    return m.mix(m.mix((70, 4, 10), (214, 40, 24), ray), (255, 222, 130), 1.0 - d * 2.4)


def framed(picture):
    """With a thin gold edge, as the Firepit's picture has a dark one."""
    def shade(u, v):
        edge = min(u, v, 1 - u, 1 - v)
        return m.mix((122, 84, 26), (240, 200, 104), edge * 40) if edge < 0.024 else picture(u, v)
    return shade


def make_pictures(parts):
    SHADES.update({COAT: coat, TRIM: trim, FACE: face, BEARD: beard, CANE: cane, HAT: m.santa_hat})
    body = [p for p in parts if p[0] != CANE]
    face_middle, bust_middle = (0.005, 0.10, -0.690), (0.0, 0.05, -0.600)
    m.write_texture("Christmas_SantaIcon", 128, framed(draw(body, 128, 0.30, 0.04, 3.05, face_middle, night)))
    m.write_texture("Christmas_SantaSpell", 128, framed(draw(body, 128, 0.30, 0.04, 3.05, face_middle, magic)))
    m.write_texture("Christmas_SantaPortrait", 256, draw(parts, 256, 0.38, 0.06, 1.62, bust_middle, night))
    # His weapon, for when he is possessed: the cane's upper end, standing up.
    hook = [(t, [(p, n, uv, w, 0) for p, n, uv, w, _ in c], k) for t, c, k in parts if t == CANE]
    foot, top, toward = (-0.050, -0.178, -0.158), (-0.212, 0.392, -0.428), (-0.300, 0.449, -0.110)
    up = m.unit(m.sub(top, foot))
    side = m.sub(toward, top)
    side = m.unit(m.sub(side, m.scale(up, m.dot(side, up))))
    ahead = m.cross(side, up)
    stand = lambda v: (-m.dot(v, side), m.dot(v, ahead), -m.dot(v, up))
    hook = [(t, [(stand(m.sub(p, top)), stand(n), uv, w, o) for p, n, uv, w, o in c], k) for t, c, k in hook]
    m.write_texture("Christmas_SantaWeapon", 128, framed(draw(hook, 128, 0.0, 0.0, 2.9, (-0.072, 0.0, 0.045), lambda u, v: m.mix((58, 66, 96), (14, 16, 30), math.hypot(u - 0.5, v - 0.5) * 1.6))))


# ---- Writing ------------------------------------------------------------------------------------------------------------

def write_header(path, santa, dressed):
    """The model as whole numbers: 1/10000ths of a tile, 1/127ths of a normal, 1/4096ths of a texture, 1/255ths of a weight."""
    lines = ["#pragma once", "// Made by Art\\make_art.py (santa.py); change that, not this. What the numbers are: Santa.cpp.", "#include <cstdint>",
             "namespace SantaModel {", "\tstruct Corner {", "\t\tstd::int16_t position[3];", "\t\tstd::int8_t normal[3];", "\t\tstd::int16_t texture[2];",
             "\t\tstd::int8_t out;", "\t\tstd::uint8_t bones[4];", "\t\tstd::uint8_t weights[4];", "\t};",
             f"\tinline constexpr double ArmOut = {ARM_OUT};", f"\tinline constexpr double HeldBack = {HELD_BACK};",
             "\tinline constexpr double Shoulders[2][3] = { " + ", ".join("{ " + ", ".join(map(str, SHOULDERS[side])) + " }" for side in (-1, 1)) + " };"]
    for number, (texture, corners, triangles) in enumerate(santa + dressed):
        lines.append(f"\tinline constexpr Corner Corners{number}[] = {{")
        for p, n, uv, weights, out in corners:
            most = sorted(weights.items(), key=lambda w: -w[1])[:4]
            total = sum(w for _, w in most)
            whole = [round(255 * w / total) for _, w in most]
            whole[0] += 255 - sum(whole)
            bones = [BONES.index(b) for b, _ in most] + [0] * (4 - len(most))
            whole += [0] * (4 - len(whole))
            row = lambda values: "{" + ",".join(map(str, values)) + "}"
            lines.append("\t\t{" + ",".join((row(round(c * 10000) for c in p), row(round(c * 127) for c in n), row(round(c * 4096) for c in uv), str(out), row(bones), row(whole))) + "},")
        lines.append("\t};")
        lines.append(f"\tinline constexpr std::uint8_t Triangles{number}[] = {{")
        flat = [c for t in triangles for c in t]
        lines += ["\t\t" + ",".join(map(str, flat[i:i + 48])) + "," for i in range(0, len(flat), 48)]
        lines.append("\t};")
    lines += ["\tstruct Part {", "\t\tconst char* texture;", "\t\tconst Corner* corners;", "\t\tstd::size_t cornerCount;", "\t\tconst std::uint8_t* triangles;",
              "\t\tstd::size_t triangleCount;", "\t\t// Shines by itself.", "\t\tbool bright;", "\t};"]
    for name, what, first, some in (("Parts", "Santa.", 0, santa), ("DressedParts", "What Horny himself wears.", len(santa), dressed)):
        lines += [f"\t// {what}", f"\tinline constexpr Part {name}[] = {{"]
        lines += [f'\t\t{{ "{texture}", Corners{first + i}, {len(corners)}, Triangles{first + i}, {len(triangles)}, {"true" if texture == BULB else "false"} }},'
                  for i, (texture, corners, triangles) in enumerate(some)]
        lines.append("\t};")
    lines += ["}", ""]
    lines[2] = "#include <cstddef>\n#include <cstdint>"
    with open(path, "w", newline="\n") as f:
        f.write("\n".join(lines))


def make():
    for name, size, shade in ((COAT, 128, coat), (TRIM, 128, trim), (FACE, 128, face), (BEARD, 64, beard), (CANE, 64, cane)):
        m.write_texture(name, size, shade)
    parts = model()
    make_pictures(parts)
    write_header(os.path.join(m.MOD, "SantaModel.h"), parts, festive())
    print(f"Santa: {len(parts)} parts, {sum(len(c) for _, c, _ in parts)} corners, {sum(len(t) for _, _, t in parts)} triangles")

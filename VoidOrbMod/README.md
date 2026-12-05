# Void Orb

A new spell for the Warlock, with its own art and no code: everything is in `content.yml`. Copy from it to make your own spells,
projectiles and effects.

## What it does
- A burning hole of violet light flies at its target, follows it, and leaves wisps and sparks behind.
- Where it hits it collapses: a burst of light that also hurts everyone near, and a circle of signs on the floor for a moment.
- The Warlock has it from level 1. While possessing one, it is chosen with Shift and 1 (the first spell after the Warlock's own three).
  The computer's Warlocks and yours use it by themselves.
- Damage, speed and who casts it are lines in `content.yml`.

## What is in it
| File | What it is |
| --- | --- |
| `content.yml` | The particles, effects, shots and the spell, each a copy of one of the game's with its own values |
| `data\EngineTextures\VoidOrb_*.png` | Its pictures: the orb, the wisps and the burst are animations of 16 |
| `Art\make_art.py` | Made them, from scratch (Python 3, no other packages). Change it and run `python make_art.py` |

## Using it
1. Make the folder `KeeperForge2\mods\Void Orb\` in the game folder.
2. Put `content.yml` and the `data` folder in it. (Building KeeperForge2_Mods puts both together in
   `out\build\x86-release\mods\Void Orb`.)
3. Start the game. The log names the spell, its shots, effects and effect elements as they are added.

A creature has ten spells at most, so with other mods that give the Warlock many, this one may not fit: the log says so. Every player
in a multiplayer game needs the same mods, this one included.

## Where to read more
In KeeperForge2's source:
- docs/api/mods.md: every line of content.yml.
- docs/game/effects.md: how spells, shots, effects and elements hang together, and their records.

## License
Free, with its source code public, under the KeeperForge2 License: see [LICENSE.md](../LICENSE.md). Its art was made from scratch
by the scripts in `Art`.

# Christmas

Makes the dungeon festive, in single player and multiplayer (every player needs the same mods). Only the ice changes how it
plays; set `ice` to 0 to play as before.

## What it does
- **Snow drifts** on dirt paths: 3D snow, deep in some spots and thin or gone in others, different everywhere. Creatures walk
  through it, and it stops before claimed floors, rooms and water.
- **Snow** on claimed floors (a light dusting) and on the tops of rock: drifts with soft edges and blue
  shadows, a light frost between them, and a few sparkles. Gold and gems have none, so they are easy to find. Reinforced walls get only a little, and none on their
  trim, so each keeper's color still shows.
- **Christmas lights** on reinforced walls: red and green bulbs standing out from the wall on a wire hanging in swags, bright
  however dark it is. Their light falls on the wall around them and on the floor in front of it.
- **Santa hats** on Imps and Dwarves, in everything they do. The Dwarf's horns stick out of his.
- **Santa Claus** instead of Horny: a fat man in a red coat with white fur, with a beard, a hat and a candy cane for a scythe. He
  moves, fights and roars as Horny does. His pictures (the Creatures tab, his portrait, the spell that summons him) are Santa's
  too, and the game's texts call him Santa (in English; other languages as far as they use the name Horny). His voice and what
  others say about him are as they were.
  Or keep Horny himself and dress him up (`horny: dressed`): a Santa hat between his horns, Christmas lights around his horns and
  his body, and the candy cane.
- **Snowmen** beside walls about the dungeon, with a carrot, a scarf and a hat. A few stand there when a level starts and the
  rest turn up one a minute. Once there are as many as there may be, each new one takes the oldest one's place. They are
  only decoration.
- **Ice**: patches of the rock are ice. Dig a block out and it leaves a sheet of ice on the floor, which stays there, also in
  saved games. Ice cannot be reinforced, just as gold and gems cannot. With
  the hand over ice the game says so, and how to melt it. Creatures that walk onto it slip and glide until they get a hold again (not the ones that fly).
- **The Firepit**, a new trap that melts ice. It goes only on ice on your own claimed floor, costs 200 gold and is ready at once;
  you need a Workshop, but nobody has to work for it. After about 5 seconds the ice is gone, the pit has burnt out and you get
  150 gold back. Enemies that step in it burn for 6 seconds. Computer keepers build
  it too, on the ice in their own dungeons.

The snow is drawn in code over the game's own textures as the game loads them, and the hats and lights are added to the
game's own meshes at each start, so the mod holds none of the game's art. Its own art is in `data`, made from scratch by
`Art\make_art.py` (Python 3, no other packages), which also makes `SantaModel.h`, Santa's model as the code reads it
(`Art\santa.py`).

## Settings (its config.yml, made at the first start)
| Setting | Default | What it does |
| --- | --- | --- |
| `snow` | on | Snow at all: on or off. |
| `snow_floors` | 55 | How much snow lies on dirt paths, 0 to 100. |
| `snow_drifts` | on | 3D snow on dirt paths: on, or off to have it painted on (the same on every tile, lighter to draw). |
| `snow_claimed` | 30 | How much on claimed floors, 0 to 100. |
| `snow_tops` | 80 | How much on top of rock, 0 to 100 (none on gold and gems). |
| `snow_walls` | 20 | How much on top of reinforced walls, 0 to 100 (never on their keeper's color). |
| `lights` | on | The Christmas lights: on or off. |
| `lights_height` | 14 | How far down the wall the lights hang, 0 (top) to 100 (bottom). |
| `lights_glow` | medium | How much light they give off on the wall and the floor: off, low, medium or high. |
| `santa_hats` | on | The Santa hats: on or off. |
| `horny` | santa | `santa`: he is Santa Claus. `dressed`: himself with a Santa hat, lights and a candy cane. `normal`: as always. |
| `snowmen` | 24 | How many snowmen there are at most on a level, 0 to 40. In multiplayer the host's setting is used for everyone. |
| `snowmen_seconds` | 60 | How often a new snowman turns up, in seconds, 5 to 250 (lower is faster). In multiplayer the host's setting is used for everyone. |
| `ice` | 25 | How much of the rock is ice, 0 (none) to 100; 25 is about one block in twenty. In multiplayer the host's setting is used for everyone. |

A change takes effect at the next start.

## Building it
Open this folder in Visual Studio (File, Open, Folder), choose **x86 Release**, and build. The result is `Christmas.dll` and
the `data` folder beside it, in `out\build\x86-release`. It needs a KeeperForge2 built from the same source or newer
(`IModContent::Traps`).

## Installing it
Make a folder `KeeperForge2\mods\Christmas\` in the game folder, and put `Christmas.dll` **and** the `data` folder in it.
Without `data` there are no lights or hats, Horny is himself, and the snowmen, the ice and the Firepit cannot be seen; the log says so. Start the game: the log says
"Christmas: Merry Christmas!".

A game saved with the mod needs it to load again: keep it installed for those saves.

## License
Free, with its source code public, under the KeeperForge2 License: see [LICENSE.md](../LICENSE.md). Its art was made from scratch
by the scripts in `Art`.

# KeeperForge2 mods

The mods we make for [KeeperForge2](https://github.com/timmehz/KeeperForge2), each a project of its own that builds its own DLL (or, with no code, only a `content.yml`). They are also
here to learn from: copy the one closest to what you want and change it.

| Mod | What it does | Look here for |
| --- | --- | --- |
| [ArcaneVaultMod](ArcaneVaultMod/README.md) | A new room. The smallest, so start with this one. | A room with its own code, name, price and look; the same room with no code at all |
| [ChristmasMod](ChristmasMod/README.md) | Snow, Christmas lights, Santa hats, Horny as Santa Claus, snowmen, slippery ice and a Firepit to melt it. | Drawing over the game's textures, adding parts to its meshes, giving a creature a new model, meshes on the map's tiles, objects and a trap of your own, changing how creatures move, settings the host decides |
| [VoidOrbMod](VoidOrbMod/README.md) | A new spell for the Warlock: an orb that follows its target and bursts. | A mod with no code at all: a spell, projectiles, effects and particles with their own animated pictures |

## What is in a mod's folder
| File | What it is |
| --- | --- |
| `<Name>.cpp` (and others) | The mod's code |
| `CMakeLists.txt`, `CMakePresets.json` | How it is built |
| `data\` | Its own textures and meshes, installed beside the DLL |
| `Art\make_art.py` | The script that made them |
| `README.md` | What it does, its settings, building and installing |

## Building one
1. Have KeeperForge2's source in a folder named `KeeperForge2` beside this one, as the mods use its headers
   (`KeeperForge2\Runtime\Include`):
   ```
   <any folder>\
     KeeperForge2\
     KeeperForge2_Mods\
   ```
   If it is elsewhere, set `KEEPERFORGE2_SDK` in CMake to its `Runtime\Include`.
2. Open this folder (`KeeperForge2_Mods`) in Visual Studio: File, Open, Folder.
3. Choose **x86 Release** and Build, Build All. Mods must be 32-bit, like the game.

Every mod comes out ready to install, its DLL and `data` folder together, in `out\build\x86-release\mods\<Mod>\`. To build only
one, open its own folder instead; it is then in that folder's `out\build\x86-release`.

## Installing one
Copy its folder from `out\build\x86-release\mods\` into `KeeperForge2\mods\` in the game folder, so there is for example
`KeeperForge2\mods\Christmas\Christmas.dll`. In multiplayer every player needs the same mods.

## Making your own
1. Copy a mod's folder here and give it your name (in `CMakeLists.txt` too: the project, the target and `OUTPUT_NAME`). Add a line
   for it at the end of this folder's `CMakeLists.txt`.
2. Read `docs/api/mods.md` in KeeperForge2's source: everything a mod can do.
3. Make your own art. Never put the game's own files in a mod.

## License
These mods are free, with their full source code public, under the KeeperForge2 License (see [LICENSE.md](LICENSE.md)), the same
license as KeeperForge2. Copying one to start your own is welcome: yours must stay free and open too, with no paid features, and
must never include the game's own files.

They need [KeeperForge2](https://github.com/timmehz/KeeperForge2) and your own copy of Dungeon Keeper 2. They are fan-made and are
not made by, approved by, or connected to Electronic Arts or Bullfrog Productions. "Dungeon Keeper" is a trademark of Electronic Arts.

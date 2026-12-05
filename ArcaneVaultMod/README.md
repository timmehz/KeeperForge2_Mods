# Arcane Vault (sample mod)

A small KeeperForge2 mod that adds a room with code of its own. It is a sample to copy from.

## What it does
- Adds the **Arcane Vault**, a room of its own made from the Library: creatures study in it as they do in a Library, and
  keepers can build it wherever they can build a Library.
- The game shows it with its own name and description, and it costs 1200 gold a tile.
- About every 10 seconds of play (`every_turns`, 40 game turns; the game runs about 4 turns a second) each vault gives its keeper mana: `mana_per_tile` (25) for each
  of its tiles, up to the keeper's most mana. Both are in the mod's config.yml. It does this from the game's own turns, so
  every player in a multiplayer game sees the same.
- Its code returns true for every event, so the vault also does everything a Library does. Returning false skips the
  Library's own behavior for that event. At log_level debug the log names each vault's gift.
- It has a look of its own: dark violet stone, a glowing rune border along its edges, a magic circle with a floating
  crystal on its inner tiles, and walls with rune circles and crystal ledges. Candlesticks stand along its walls instead
  of bookcases (`room_object` in config.yml; 64 brings back the Library's Book Case). It has its own picture on the Rooms
  tab: a crystal over a rune circle (`data\EngineTextures\ArcaneVault_Icon.png`).
- The art is in the `data` folder: `data\Meshes\ArcaneVault0.kmf` to `ArcaneVault9.kmf` and
  `data\EngineTextures\ArcaneVault_*.png`. `Art\make_art.py` made them, from scratch in code (Python 3, no other
  packages): change it and run `python make_art.py` to make them again.

## Building it
1. Open this folder in Visual Studio (File, Open, Folder) and choose the **x86 Release** (or x86 Debug) configuration from
   this folder's CMakePresets.json. The mod must be 32-bit, like the game; a 64-bit configuration stops with a message.
   Elsewhere, run CMake on it with a 32-bit (x86) MSVC toolchain, the same compiler KeeperForge2 is built with.
2. Build. The result is `ArcaneVault.dll` and the `data` folder beside it, in `out\build\x86-release`.

## Using it
1. Make a folder for it: `KeeperForge2\mods\Arcane Vault\` in the game folder.
2. Put `ArcaneVault.dll` in it, and put the `data` folder next to it (`KeeperForge2\mods\Arcane Vault\data\`). Its `config.yml` is made there at the next start.
3. Start the game. The log says the Arcane Vault was added as a room type, and the in-game Rooms tab and the level editor
   list it.

Every player in a multiplayer game needs the same mods, this one included.

## The same room with no code
The `NoCode` folder inside this one holds a `content.yml` that makes the same room without any code: its name, description, price and look, but no mana, which needs code. Copy
it into a mod folder of its own, such as `KeeperForge2\mods\Arcane Vault (no code)\`, with the `data` folder beside it. Use one or the other, not both: two
rooms of the same name are not added twice.

## Where to read more
In KeeperForge2's source:
- docs/api/mods.md: the mod API, adding rooms and creature types, room code, content.yml.
- docs/game/room-types.md: what a room record and a terrain record hold, and how KeeperForge2 makes added rooms work.

## License
Free, with its source code public, under the KeeperForge2 License: see [LICENSE.md](../LICENSE.md). Its art was made from scratch
by the scripts in `Art`.

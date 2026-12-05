// Ice: some blocks of rock are ice, in patches about the level. When one is dug out it leaves a sheet of ice on the floor, and
// creatures that walk onto it slip and glide until they get a hold again. A Firepit (Firepit.cpp) melts a sheet.
//
// - A block is rock like any other, only drawn as ice (IModMeshes::ReplaceTile) and, like gold and gems, never reinforced
//   (IModEvents::OnReinforce), so it stays a problem until it is dug out. Which ones are ice is worked out from their
//   place, so nothing has to be kept for them.
// - A sheet is an object of the mod's own. The game saves it with the level like any object, and every machine has the same.
//
// All of it but the drawing runs in the game turns, with whole numbers and the shared random number, so it plays the same for
// everyone. How much ice there is comes from the host in multiplayer (IModSession).
#include "Christmas.h"
#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <string>
#include <vector>

namespace {
	using namespace KeeperForge2;
	using Christmas::api;

	// A plain object that nothing in the game treats specially, the Lavatory.
	constexpr std::uint8_t PlainObject = 51;
	constexpr std::uint8_t NeutralPlayer = 2;
	constexpr std::int32_t Tile = 4096;
	// The level has 4096 handles for everything in it, so no more sheets than this; blocks dug out after that leave plain floor.
	constexpr std::size_t MostSheets = 300;

	// Terrain ids (Terrain.kwd).
	constexpr std::uint8_t Rock = 2;
	constexpr std::uint8_t DirtPath = 3;
	constexpr std::uint8_t Water = 4;
	constexpr std::uint8_t Lava = 5;
	constexpr std::uint8_t ClaimedPath = 8;

	IObjectType* sheet = nullptr;
	std::size_t amountSetting = 0;

	// ---- The level as it was at the last game turn, by tile (y * width + x).
	std::uint32_t width = 0;
	std::uint32_t height = 0;
	std::uint32_t lastTurn = 0;
	bool known = false;
	std::vector<std::uint8_t> isBlock;
	std::vector<std::uint32_t> blocks;
	std::vector<std::uint8_t> isSheet;
	std::size_t sheetCount = 0;

	// ---- Which blocks are ice.
	std::uint32_t Scramble(std::uint32_t x, std::uint32_t y, std::uint32_t seed) {
		std::uint32_t h = x * 0x8DA6B343u ^ y * 0xD8163841u ^ seed * 0xCB1AB31Fu;
		h ^= h >> 15;
		h *= 0x2C1B3C6Du;
		h ^= h >> 12;
		h *= 0x297A2D39u;
		return h ^ h >> 15;
	}
	// Patches of up to 5 tiles across, with a tile missing here and there. The map is cut into squares, and `amount` in 100 of
	// them have a patch.
	bool InPatch(std::uint32_t x, std::uint32_t y, std::uint32_t amount) {
		constexpr std::uint32_t Square = 7;
		const std::uint32_t seed = width * 131 + height;
		if (Scramble(x, y, seed + 1) % 100 >= 85) return false;
		for (std::uint32_t squareY = y / Square > 0 ? y / Square - 1 : 0; squareY <= y / Square + 1; ++squareY) {
			for (std::uint32_t squareX = x / Square > 0 ? x / Square - 1 : 0; squareX <= x / Square + 1; ++squareX) {
				const auto patch = Scramble(squareX, squareY, seed);
				if (patch % 100 >= amount) continue;
				const auto dx = static_cast<std::int32_t>(squareX * Square + (patch >> 8) % Square) - static_cast<std::int32_t>(x);
				const auto dy = static_cast<std::int32_t>(squareY * Square + (patch >> 16) % Square) - static_cast<std::int32_t>(y);
				if (dx * dx + dy * dy <= static_cast<std::int32_t>(2 + (patch >> 24) % 4)) return true;
			}
		}
		return false;
	}

	// ---- Slipping.
	struct Motion {
		// Where it was, and at which turn.
		std::int32_t x = 0;
		std::int32_t y = 0;
		std::uint32_t turn = 0;
		// Its glide: how far a turn, and turns left. Turns it keeps its footing after one.
		std::int32_t glideX = 0;
		std::int32_t glideY = 0;
		std::uint32_t gliding = 0;
		std::uint32_t steady = 0;
	};
	// By creature tag.
	std::array<Motion, 4096> motions{};
	// In a turn: what counts as walking, the shortest glide, the longest, and a step too long to be walked (dropped, sent home).
	constexpr std::int32_t LeastStep = 60;
	constexpr std::int32_t LeastGlide = 420;
	constexpr std::int32_t MostGlide = 1400;
	constexpr std::int32_t MostStep = 2048;

	// About how long a step of x and y is, with whole numbers.
	std::int32_t LengthOf(std::int32_t x, std::int32_t y) {
		x = x < 0 ? -x : x;
		y = y < 0 ? -y : y;
		return (std::max)(x, y) + (std::min)(x, y) * 3 / 8;
	}
	// Nobody is sent into water or lava. Walls stop a glide by themselves.
	bool SafeToGlide(IModGame& game, const ModCreature& creature, const Motion& motion) {
		const auto x = creature.x + motion.glideX;
		const auto y = creature.y + motion.glideY;
		ModTile tile;
		if (x < 0 || y < 0 || !game.GetTile(static_cast<std::uint32_t>(x / Tile), static_cast<std::uint32_t>(y / Tile), tile)) return false;
		return tile.terrain != Water && tile.terrain != Lava;
	}
	void StopGlide(IModGame& game, Motion& motion) {
		motion.gliding = 0;
		motion.steady = 2 + game.Random(4);
	}
	void Slip(const ModCreature& creature, void* context) {
		if (creature.tag >= motions.size()) return;
		auto& game = api->Game();
		const auto turn = *static_cast<const std::uint32_t*>(context);
		auto& motion = motions[creature.tag];
		const bool sinceLast = motion.turn + 1 == turn;
		const auto stepX = creature.x - motion.x;
		const auto stepY = creature.y - motion.y;
		motion.x = creature.x;
		motion.y = creature.y;
		motion.turn = turn;
		const auto tileX = static_cast<std::uint32_t>(creature.x / Tile);
		const auto tileY = static_cast<std::uint32_t>(creature.y / Tile);
		if (!sinceLast || !Christmas::IsIceSheet(tileX, tileY) || !game.IsOnGround(creature.tag)) {
			motion.gliding = 0;
			motion.steady = 0;
			return;
		}
		const auto step = LengthOf(stepX, stepY);
		if (motion.gliding > 0) {
			// Less and less, until it is over or something stopped it.
			motion.glideX = motion.glideX * 7 / 8;
			motion.glideY = motion.glideY * 7 / 8;
			if (--motion.gliding == 0 || step < LeastStep || !SafeToGlide(game, creature, motion)) StopGlide(game, motion);
		}
		else if (motion.steady > 0) --motion.steady;
		else if (step >= LeastStep && step <= MostStep) {
			// The way it was going, half as fast again, and a little to one side.
			const auto aside = static_cast<std::int32_t>(game.Random(97)) - 48;
			const auto x = stepX * 3 / 2 - stepY * aside / 128;
			const auto y = stepY * 3 / 2 + stepX * aside / 128;
			const auto length = (std::max)(LengthOf(x, y), 1);
			const auto wanted = std::clamp(length, LeastGlide, MostGlide);
			motion.glideX = x * wanted / length;
			motion.glideY = y * wanted / length;
			motion.gliding = 3 + game.Random(4);
			if (!SafeToGlide(game, creature, motion)) StopGlide(game, motion);
		}
		if (motion.gliding > 0) game.SlideCreature(creature.tag, motion.glideX, motion.glideY);
	}

	// ---- The game turn.
	void FindSheet(const ModThing& object, void*) {
		const auto place = static_cast<std::size_t>(object.y / Tile) * width + static_cast<std::size_t>(object.x / Tile);
		if (object.x < 0 || object.y < 0 || place >= isSheet.size()) return;
		isSheet[place] = 1;
		++sheetCount;
	}
	void StartLevel(IModGame& game) {
		width = game.GetMapWidth();
		height = game.GetMapHeight();
		const auto tiles = static_cast<std::size_t>(width) * height;
		isBlock.assign(tiles, 0);
		isSheet.assign(tiles, 0);
		blocks.clear();
		motions.fill({});
		const std::uint32_t amount = api->Session().GetSetting(amountSetting);
		for (std::uint32_t y = 0; y < height; ++y) {
			for (std::uint32_t x = 0; x < width; ++x) {
				ModTile tile;
				if (!game.GetTile(x, y, tile) || tile.terrain != Rock || !InPatch(x, y, amount)) continue;
				isBlock[y * width + x] = 1;
				blocks.push_back(y * width + x);
			}
		}
		api->Log().Debug((std::to_string(blocks.size()) + " blocks of ice in the level.").c_str());
	}
	void OnTurn(void*) {
		auto& game = api->Game();
		const auto turn = game.GetGameTurn();
		if (known && turn == lastTurn) return;
		// A new level, or a saved game: the turns do not follow on.
		if (!known || turn != lastTurn + 1 || game.GetMapWidth() != width || game.GetMapHeight() != height) StartLevel(game);
		known = true;
		lastTurn = turn;
		const auto type = sheet != nullptr ? sheet->GetId() : std::uint8_t{ 0 };
		if (type == 0) return;

		std::fill(isSheet.begin(), isSheet.end(), std::uint8_t{ 0 });
		sheetCount = 0;
		game.ForEachObject(type, &FindSheet, nullptr);

		// Blocks that are rock no more: dug out to a floor, they leave a sheet. (A level's script may make them anything else.)
		std::erase_if(blocks, [&](std::uint32_t place) {
			const auto x = place % width;
			const auto y = place / width;
			ModTile tile;
			if (game.GetTile(x, y, tile) && tile.terrain == Rock) return false;
			isBlock[place] = 0;
			if ((tile.terrain == DirtPath || tile.terrain == ClaimedPath) && tile.roomType == 0 && isSheet[place] == 0 && sheetCount < MostSheets
				&& game.AddObject(type, NeutralPlayer, static_cast<std::int32_t>(x) * Tile + Tile / 2, static_cast<std::int32_t>(y) * Tile + Tile / 2, 0)) {
				isSheet[place] = 1;
				++sheetCount;
			}
			return true;
		});

		// Before the creatures, so nobody slips on a sheet that has just gone.
		Christmas::FirepitTurn(turn);
		if (sheetCount > 0) {
			std::uint32_t now = turn;
			game.ForEachCreature(0, &Slip, &now);
		}
	}

	// Nothing of the last level's is drawn while the next one starts.
	void OnLevelStart(void*) {
		known = false;
		std::fill(isBlock.begin(), isBlock.end(), std::uint8_t{ 0 });
		std::fill(isSheet.begin(), isSheet.end(), std::uint8_t{ 0 });
	}

	// ---- Drawing.
	bool IsBlockAt(std::uint32_t x, std::uint32_t y) { return x < width && y < height && isBlock[static_cast<std::size_t>(y) * width + x] != 0; }
	bool MayReinforce(std::uint32_t x, std::uint32_t y, void*) { return !IsBlockAt(x, y); }
	// What the game says with the hand over ice. The block is rock to the game, but nobody needs to know.
	void Describe(std::uint32_t x, std::uint32_t y, ModTileText& text, void*) {
		if (IsBlockAt(x, y)) {
			text.name = "Ice";
			text.description = "Ice: it can be dug out but never reinforced, and leaves slippery ice on the floor.";
		}
		else if (Christmas::IsIceSheet(x, y)) {
			ModTile tile;
			const auto& game = api->Game();
			const bool claimed = game.GetTile(x, y, tile) && tile.terrain == ClaimedPath && tile.owner == game.GetLocalPlayer();
			text.name = claimed ? "Ice: put a Firepit here to melt it" : "Ice: claim it, then melt it with a Firepit";
			text.description = claimed ? "There is ice here, and creatures slip on it. Put a Firepit on it to slowly melt it."
				: "There is ice here, and creatures slip on it. Once the tile is yours, a Firepit on it slowly melts it.";
		}
	}
	const char* SideFor(std::uint32_t x, std::uint32_t y, void*) { return IsBlockAt(x, y) ? "Christmas_IceWall" : nullptr; }
	const char* TopFor(std::uint32_t x, std::uint32_t y, void*) { return IsBlockAt(x, y) ? "Christmas_IceTop" : nullptr; }
}

void Christmas::RegisterIce(IModContent& content) {
	sheet = content.Objects().AddCopy(PlainObject, "Ice Sheet");
	if (sheet != nullptr) sheet->SetMesh("Christmas_IceFloor");
}

int Christmas::StartIce(int wanted) {
	const int amount = std::clamp(wanted, 0, 100);
	amountSetting = api->Session().ShareSetting("ice", static_cast<std::uint8_t>(amount), DefaultIce);
	// Also when none is wanted here: a saved game or another player's may have some.
	api->Events().OnLevelStart(&OnLevelStart, nullptr);
	api->Events().OnGameTurn(&OnTurn, nullptr);
	api->Events().OnReinforce(&MayReinforce, nullptr);
	api->Events().OnTileText(&Describe, nullptr);
	api->Meshes().ReplaceTile("ROCK WALL", &SideFor, nullptr);
	api->Meshes().ReplaceTile("ROCK TOP", &TopFor, nullptr);
	return amount;
}

bool Christmas::IsIceSheet(std::uint32_t x, std::uint32_t y) {
	return x < width && y < height && isSheet[static_cast<std::size_t>(y) * width + x] != 0;
}

std::vector<Christmas::Place> Christmas::IceSheetsOf(std::uint8_t owner) {
	std::vector<Place> places;
	for (std::uint32_t y = 0; y < height; ++y) {
		for (std::uint32_t x = 0; x < width; ++x) {
			ModTile tile;
			if (IsIceSheet(x, y) && api->Game().GetTile(x, y, tile) && tile.terrain == ClaimedPath && tile.roomType == 0 && tile.owner == owner) places.push_back({ x, y });
		}
	}
	return places;
}

void Christmas::MeltIceSheet(std::uint32_t x, std::uint32_t y) {
	const auto type = sheet != nullptr ? sheet->GetId() : std::uint8_t{ 0 };
	if (type == 0 || !IsIceSheet(x, y)) return;
	struct Search {
		std::uint32_t x;
		std::uint32_t y;
		std::vector<std::uint16_t> found;
	} search{ x, y, {} };
	auto& game = api->Game();
	game.ForEachObject(type, [](const ModThing& object, void* context) {
		auto& wanted = *static_cast<Search*>(context);
		if (static_cast<std::uint32_t>(object.x / Tile) == wanted.x && static_cast<std::uint32_t>(object.y / Tile) == wanted.y) wanted.found.push_back(object.tag);
	}, &search);
	for (const auto tag : search.found) game.RemoveObject(tag);
	isSheet[static_cast<std::size_t>(y) * width + x] = 0;
}

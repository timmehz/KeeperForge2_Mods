// Snowmen: an object type of the mod's own (IModContent::Objects), with its own mesh and textures from the mod's data folder
// (made by Art\make_art.py). A few stand about the level from the start and the rest turn up one at a time, beside walls. Once
// there are as many as there may be, each new one takes the oldest one's place.
// They are only decoration: creatures walk by them, and nothing can be done with them.
//
// Objects are part of the game's simulation, so where they go is decided in the game turns with the shared random number, and
// how many there are and how often they come must be the same for every player: in multiplayer the host's settings count
// (IModSession).
#include "Christmas.h"
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <string>

namespace {
	using namespace KeeperForge2;
	using Christmas::api;

	// A plain object that nothing in the game treats specially, the Lavatory.
	constexpr std::uint8_t PlainObject = 51;
	// The object record's height, in 1/4096ths of a tile.
	constexpr std::size_t HeightOffset = 0x32C;
	constexpr std::uint32_t SnowmanHeight = 2867;
	constexpr int MostSnowmen = 40;
	// The first ones come one a turn while the level starts, then one every so many seconds (4 turns each).
	constexpr std::uint32_t StartTurns = 12;
	constexpr std::uint32_t FirstSnowmen = 5;
	constexpr std::uint32_t TurnsPerSecond = 4;
	constexpr int LeastSeconds = 5;
	constexpr int MostSeconds = 250;
	constexpr int Tries = 150;
	constexpr std::uint8_t NeutralPlayer = 2;
	constexpr std::int32_t Tile = 4096;
	// From a tile's middle toward the wall beside it, out of the way of feet.
	constexpr std::int32_t TowardWall = 1200;

	IObjectType* snowman = nullptr;
	std::size_t mostSetting = 0;
	std::size_t secondsSetting = 0;

	// Terrain ids (Terrain.kwd).
	bool IsOpenFloor(const ModTile& tile) { return tile.roomType == 0 && (tile.terrain == 3 || tile.terrain == 8); }
	bool IsWall(const ModTile& tile) { return tile.terrain == 1 || tile.terrain == 2 || tile.terrain == 6 || tile.terrain == 7 || tile.terrain == 9; }

	// False if no place was found for it.
	bool PutOne(IModGame& game, std::uint8_t type) {
		const auto width = game.GetMapWidth();
		const auto height = game.GetMapHeight();
		if (width < 3 || height < 3) return false;
		constexpr int Sides[4][2] = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } };
		for (int i = 0; i < Tries; ++i) {
			const auto x = 1 + game.Random(width - 2);
			const auto y = 1 + game.Random(height - 2);
			const auto firstSide = game.Random(4);
			ModTile tile;
			if (!game.GetTile(x, y, tile) || !IsOpenFloor(tile)) continue;
			for (std::uint32_t s = 0; s < 4; ++s) {
				const auto& side = Sides[(firstSide + s) % 4];
				ModTile beside;
				if (!game.GetTile(x + side[0], y + side[1], beside) || !IsWall(beside)) continue;
				const auto atX = static_cast<std::int32_t>(x) * Tile + Tile / 2 + side[0] * TowardWall;
				const auto atY = static_cast<std::int32_t>(y) * Tile + Tile / 2 + side[1] * TowardWall;
				const auto angle = static_cast<std::uint16_t>(game.Random(2048));
				if (!game.AddObject(type, NeutralPlayer, atX, atY, angle)) return false;
				api->Log().Debug(("A snowman at " + std::to_string(x) + ", " + std::to_string(y) + ".").c_str());
				return true;
			}
		}
		return false;
	}

	void OnTurn(void*) {
		auto& game = api->Game();
		const auto turn = game.GetGameTurn();
		const bool starting = turn < StartTurns;
		const auto seconds = std::clamp<std::uint32_t>(api->Session().GetSetting(secondsSetting), LeastSeconds, MostSeconds);
		if (!starting && turn % (seconds * TurnsPerSecond) != 0) return;
		const auto type = snowman != nullptr ? snowman->GetId() : std::uint8_t{ 0 };
		if (type == 0) return;
		const std::uint32_t most = api->Session().GetSetting(mostSetting);
		const auto count = game.CountObjects(type);
		if (starting) {
			if (count < (std::min)(most, FirstSnowmen)) PutOne(game, type);
			return;
		}
		// More than there may be (a saved game from when the setting was higher): one less each time.
		if (count > most) {
			game.RemoveOldestObject(type);
			return;
		}
		if (most == 0 || !PutOne(game, type)) return;
		if (count == most && game.RemoveOldestObject(type)) api->Log().Debug("It took the oldest snowman's place.");
	}
}

void Christmas::RegisterSnowman(IModContent& content) {
	snowman = content.Objects().AddCopy(PlainObject, "Snowman");
	if (snowman == nullptr) return;
	snowman->SetMesh("Christmas_Snowman");
	if (snowman->GetRecordSize() >= HeightOffset + sizeof(SnowmanHeight)) std::memcpy(snowman->GetRecord() + HeightOffset, &SnowmanHeight, sizeof(SnowmanHeight));
}

int Christmas::StartSnowmen(int wanted, int seconds) {
	const int most = std::clamp(wanted, 0, MostSnowmen);
	mostSetting = api->Session().ShareSetting("snowmen", static_cast<std::uint8_t>(most), DefaultSnowmen);
	// Not a number, or none: the default.
	const int every = seconds <= 0 ? DefaultSnowmanSeconds : std::clamp(seconds, LeastSeconds, MostSeconds);
	secondsSetting = api->Session().ShareSetting("snowmen_seconds", static_cast<std::uint8_t>(every), DefaultSnowmanSeconds);
	// Also when none are wanted here: another player's game may have them.
	api->Events().OnGameTurn(&OnTurn, nullptr);
	return most;
}

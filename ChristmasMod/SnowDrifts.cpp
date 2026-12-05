// Snow drifts on dirt paths: a piece of 3D snow drawn on each tile (IModMeshes::OnTile), from the mod's data folder (made by
// Art\make_art.py). Only the look: nothing is in anyone's way.
//
// Snow has a level at each corner of the map's tiles: none, some or deep. A tile gets the piece with its four corners' levels,
// so it joins the pieces beside it, and the levels are worked out from the corner's place alone: the same every time, with no
// clock and no random state, and different all over the map.
#include "Christmas.h"
#include <array>
#include <cmath>
#include <cstdint>

namespace {
	using namespace KeeperForge2;
	using Christmas::api;

	float amount = 0.55f;

	// A number from 0 to 1 for a place, always the same one.
	float Hash(std::int32_t x, std::int32_t y, std::uint32_t seed) {
		std::uint32_t h = static_cast<std::uint32_t>(x) * 0x8DA6B343u ^ static_cast<std::uint32_t>(y) * 0xD8163841u ^ seed * 0xCB1AB31Fu;
		h ^= h >> 15;
		h *= 0x2C1B3C6Du;
		h ^= h >> 12;
		h *= 0x297A2D39u;
		h ^= h >> 15;
		return static_cast<float>(h & 0xFFFFFF) / static_cast<float>(0x1000000);
	}
	// It changes smoothly over whole numbers of x and y.
	float Noise(float x, float y, std::uint32_t seed) {
		const auto x0 = static_cast<std::int32_t>(std::floor(x));
		const auto y0 = static_cast<std::int32_t>(std::floor(y));
		float fx = x - static_cast<float>(x0);
		float fy = y - static_cast<float>(y0);
		fx = fx * fx * (3.0f - 2.0f * fx);
		fy = fy * fy * (3.0f - 2.0f * fy);
		const float top = Hash(x0, y0, seed) * (1.0f - fx) + Hash(x0 + 1, y0, seed) * fx;
		const float bottom = Hash(x0, y0 + 1, seed) * (1.0f - fx) + Hash(x0 + 1, y0 + 1, seed) * fx;
		return top * (1.0f - fy) + bottom * fy;
	}

	// Whether snow may lie up against this tile: more dirt path, or something solid. Not claimed floors, rooms, water and lava
	// (terrain ids, Terrain.kwd). Past the map's edge is solid.
	bool KeepsSnow(std::int32_t x, std::int32_t y) {
		ModTile tile;
		if (x < 0 || y < 0 || !api->Game().GetTile(static_cast<std::uint32_t>(x), static_cast<std::uint32_t>(y), tile)) return true;
		switch (tile.terrain) {
			case 1: case 2: case 3: case 6: case 7: case 9: return true;
			default: return false;
		}
	}
	// The level at the corner before tile x, y: 0 none, 1 some, 2 deep.
	int LevelAt(std::int32_t x, std::int32_t y) {
		// Stretches of much and little snow some tiles wide, and every corner a little different.
		const float value = 0.6f * Noise(static_cast<float>(x) / 3.5f, static_cast<float>(y) / 3.5f, 71) + 0.4f * Hash(x, y, 72);
		const float deep = 0.93f - amount * 0.60f;
		const float some = 0.78f - amount * 0.60f;
		if (value <= some) return 0;
		// Bare beside anything the snow must stop before, so it thins out on the way there.
		if (!KeepsSnow(x - 1, y - 1) || !KeepsSnow(x, y - 1) || !KeepsSnow(x - 1, y) || !KeepsSnow(x, y)) return 0;
		return value > deep ? 2 : 1;
	}

	const char* DriftFor(std::uint32_t tileX, std::uint32_t tileY, void*) {
		// Ice shows instead (Ice.cpp).
		if (Christmas::IsIceSheet(tileX, tileY)) return nullptr;
		const auto x = static_cast<std::int32_t>(tileX);
		const auto y = static_cast<std::int32_t>(tileY);
		const std::array<int, 4> levels = { LevelAt(x, y), LevelAt(x + 1, y), LevelAt(x, y + 1), LevelAt(x + 1, y + 1) };
		if (levels == std::array<int, 4>{}) return nullptr;
		// "Christmas_Drift", the four levels, and which of the two pieces with them. Good until the next call.
		static char name[] = "Christmas_Drift0000a";
		constexpr std::size_t Digits = sizeof("Christmas_Drift") - 1;
		for (std::size_t i = 0; i < levels.size(); ++i) name[Digits + i] = static_cast<char>('0' + levels[i]);
		name[Digits + levels.size()] = Hash(x, y, 73) < 0.5f ? 'a' : 'b';
		return name;
	}
}

void Christmas::AddSnowDrifts(float howMuch) {
	amount = howMuch;
	// The dirt path's floor.
	api->Meshes().OnTile("ROCK FLOOR", &DriftFor, nullptr);
}

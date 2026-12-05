#pragma once
// What the parts of the Christmas mod share.
#include "ModApi.h"
#include "ModContent.h"
#include <cstdint>
#include <vector>
namespace Christmas {
	extern KeeperForge2::IModApi* api;
	// Whether the mod's data folder is installed with it (its art); warns once when it is not. Only in a mesh callback.
	bool HasArt();
	// SantaHats.cpp: asks for the Imp's and the Dwarf's meshes. In Initialize.
	void AddSantaHats();
	// Santa.cpp: asks for Horny's meshes, in Initialize. santa: he is Santa Claus, with his pictures and then (RegisterSanta) his
	// name; else he is himself with a Santa hat, lights and a candy cane.
	void DressHorny(bool santa);
	void RegisterSanta(KeeperForge2::IModContent& content);
	// ChristmasLights.cpp: asks for the reinforced wall's mesh. height: how far down the wall the wire is fixed, 0 to 1. glow:
	// off, low, medium or high. In Initialize.
	void AddLights(float height, const char* glow);
	// SnowDrifts.cpp: 3D snow on dirt paths, another on every tile. amount: 0 to 1. In Initialize.
	void AddSnowDrifts(float amount);
	// Snowmen.cpp: the snowman's object type (always added, whatever the settings, so every player has the same types), and
	// the game turns that put them on the map, one every `seconds`. Returns how many there may be.
	void RegisterSnowman(KeeperForge2::IModContent& content);
	// When the setting is left alone, and in a multiplayer game where the host's did not arrive. As in GetSettings.
	inline constexpr int DefaultSnowmen = 24;
	inline constexpr int DefaultSnowmanSeconds = 60;
	int StartSnowmen(int wanted, int seconds);
	// Ice.cpp: the ice sheet's object type (always added, as the snowman), and the blocks of ice, what digging one leaves, and
	// slipping on that. amount: 0 to 100 (patches). StartIce in Initialize; returns the amount in use here.
	void RegisterIce(KeeperForge2::IModContent& content);
	inline constexpr int DefaultIce = 25;
	int StartIce(int wanted);
	// Whether there is a sheet of ice on a tile, as of the last game turn.
	bool IsIceSheet(std::uint32_t x, std::uint32_t y);
	struct Place {
		std::uint32_t x;
		std::uint32_t y;
	};
	// The sheets on a keeper's claimed floor, not in a room, row by row.
	std::vector<Place> IceSheetsOf(std::uint8_t owner);
	// In a game turn only.
	void MeltIceSheet(std::uint32_t x, std::uint32_t y);
	// Firepit.cpp: the trap type, and its game turn (called by Ice.cpp's).
	void RegisterFirepit(KeeperForge2::IModContent& content);
	void FirepitTurn(std::uint32_t turn);
}

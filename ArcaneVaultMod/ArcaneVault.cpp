// A sample KeeperForge2 mod: a new room, the Arcane Vault. Creatures study in it as in a Library, and the magic gathered in
// its walls feeds its keeper: every 10 seconds of play it gives its owner mana, more the bigger it is.
//
// What it shows:
// - KeeperForge2_UseApi: keeping the mod API (log, events, game state).
// - KeeperForge2_RegisterContent: adding a room as a copy of a stock one (Rooms().AddCopy), with a name and description of
//   its own as the game shows them (SetShownName, SetDescription), its own price (SetCost), and its own look: its record
//   names the mod's own meshes, which the mod's data folder holds (see docs/game/room-meshes.md).
// - SetEventHandler: the room's own code. Each Arcane Vault gives mana on its turn (IModGame::AddMana) and logs what happens
//   to it. It always returns true, so the vault also does everything a Library does.
//
// Room code is part of the game's simulation, so it must give the same results on every machine: it only reads the game's
// state and the shared random number (IModGame::Random), never a clock. Logging is fine, as it changes nothing in the game.
#include "IMod.h"
#include "ModApi.h"
#include "ModContent.h"
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iterator>
#include <string>

namespace {
	using namespace KeeperForge2;

	IModApi* api = nullptr;
	// From config.yml: how often (in game turns, about 4 a second at normal speed) each vault gives mana, and how much a
	// tile. 40 turns is about 10 seconds.
	std::uint32_t everyTurns = 40;
	std::int32_t manaPerTile = 25;
	// Its price per tile, in gold (a Library costs less; the vault pays for itself in mana).
	constexpr std::uint16_t VaultCost = 1200;
	// Its own look: the meshes ArcaneVault0 .. ArcaneVault9 and their textures, in this mod's data folder (made by
	// Art\make_art.py). The room record's third art resource (offset 0xC8, 64 characters) names them.
	constexpr const char* VaultMeshes = "ArcaneVault";
	constexpr std::size_t MeshResource = 0xC8;
	constexpr std::size_t ResourceNameSize = 64;
	// Its picture on the side panel's Rooms tab: the first art resource (offset 0x20) names an image the game opens as
	// that name with ".png" from the EngineTextures folders, here data\EngineTextures\ArcaneVault_Icon.png.
	constexpr const char* VaultIcon = "ArcaneVault_Icon";
	constexpr std::size_t IconResource = 0x20;
	// The objects the room puts in itself (the record's 8 bytes at 0x39A, object ids). The Library's first is the Book
	// Case (64); the vault has candlesticks instead (the Temple Candlestick, 111), from config.yml.
	constexpr std::size_t RoomObjects = 0x39A;
	std::uint8_t roomObject = 111;
	// The stock room it is made from: 6, the Library (docs/game/rooms.md).
	constexpr std::uint8_t Library = 6;
	constexpr const char* VaultName = "Arcane Vault";

	const char* EventName(RoomEvent event) {
		switch (event) {
			case RoomEvent::Tick: return "tick";
			case RoomEvent::SizeChanged: return "size changed";
			case RoomEvent::Damaged: return "damaged";
			case RoomEvent::AfterLoad: return "set up after a load";
			case RoomEvent::Removed: return "removed";
		}
		return "?";
	}
	std::string Describe(const ModRoom& room) {
		return std::string(VaultName) + " " + std::to_string(room.tag) + " of player " + std::to_string(room.owner) + " (" + std::to_string(room.size)
			+ " tiles, first tile " + std::to_string(room.firstX) + "," + std::to_string(room.firstY) + ")";
	}

	// Called by KeeperForge2 for every event of every Arcane Vault.
	bool VaultEvent(RoomEvent event, const ModRoom& room, void*) {
		if (api == nullptr) return true;
		if (event == RoomEvent::Tick) {
			// Each vault gives on its own turn, spread by its tag so they do not all give at once. Only the game turn and the
			// room's own state decide it, so every machine gives the same mana on the same turn.
			const auto turn = api->Game().GetGameTurn();
			if (everyTurns != 0 && manaPerTile != 0 && (turn + room.tag) % everyTurns == 0) {
				const std::int32_t mana = static_cast<std::int32_t>(room.size) * manaPerTile;
				const auto given = api->Game().AddMana(room.owner, mana);
				api->Log().Debug((Describe(room) + " gave " + std::to_string(given) + " mana at turn " + std::to_string(turn) + ".").c_str());
			}
		}
		else {
			api->Log().Info((Describe(room) + ": " + EventName(event) + ".").c_str());
		}
		// true: the Library's own behavior runs too, after this.
		return true;
	}

	class ArcaneVaultMod final : public IMod {
		public:
			const char* GetName() const override { return "Arcane Vault"; }
			const char* GetAuthor() const override { return "KeeperForge2 sample"; }
			const char* GetDescription() const override { return "A sample room: the Arcane Vault, a Library whose walls give its keeper mana."; }
			const ModSetting* GetSettings(std::size_t& count) const override {
				static const ModSetting settings[] = {
					{ "every_turns", "40", "How often each Arcane Vault gives mana, in game turns (about 4 a second, so 40 is about 10 seconds); 0 never." },
					{ "mana_per_tile", "25", "How much mana each tile of an Arcane Vault gives each time." },
					{ "room_object", "111", "The object the vault stands along its walls (an object id; 111 Temple Candlestick, 64 the Library's Book Case)." },
				};
				count = std::size(settings);
				return settings;
			}
			bool Initialize(const IModConfig& config) override {
				everyTurns = static_cast<std::uint32_t>(std::strtoul(config.Get("every_turns", "40"), nullptr, 10));
				manaPerTile = static_cast<std::int32_t>(std::strtol(config.Get("mana_per_tile", "25"), nullptr, 10));
				const auto object = std::strtoul(config.Get("room_object", "111"), nullptr, 10);
				roomObject = static_cast<std::uint8_t>(object >= 1 && object <= 255 ? object : 111);
				return true;
			}
			void Shutdown() override { api = nullptr; }
	};
}

KEEPERFORGE2_MOD_EXPORT KeeperForge2::IMod* KeeperForge2_CreateMod() { return new ArcaneVaultMod(); }

KEEPERFORGE2_MOD_EXPORT void KeeperForge2_UseApi(KeeperForge2::IModApi& given) { api = &given; }

// Called once after Initialize, before the game reads its data.
KEEPERFORGE2_MOD_EXPORT void KeeperForge2_RegisterContent(KeeperForge2::IModContent& content) {
	auto* vault = content.Rooms().AddCopy(Library, VaultName);
	if (vault == nullptr) {
		if (api != nullptr) api->Log().Warning("The Arcane Vault could not be added (see the log above).");
		return;
	}
	// What the game shows for it, in place of the Library's texts.
	vault->SetShownName(VaultName);
	vault->SetDescription("Magic seeps from the walls of the Arcane Vault. Creatures study here as in a Library, and every few "
		"seconds the vault gives its keeper mana: the bigger the vault, the more mana.");
	vault->SetCost(VaultCost);
	// Its own meshes and objects (the record is changed in place until the game reads the room list).
	std::uint8_t* record = vault->GetRecord();
	if (record != nullptr && vault->GetRecordSize() > RoomObjects) {
		std::memset(record + MeshResource, 0, ResourceNameSize);
		std::memcpy(record + MeshResource, VaultMeshes, std::strlen(VaultMeshes));
		std::memset(record + IconResource, 0, ResourceNameSize);
		std::memcpy(record + IconResource, VaultIcon, std::strlen(VaultIcon));
		record[RoomObjects] = roomObject;
	}
	// Its records could be changed further: vault->GetRecord() (Rooms.kwd layout) and vault->GetTerrainRecord() (Terrain.kwd).
	// For example, its first art resource's name: the first 64 characters at offset 0x20 of the room record.
	vault->SetEventHandler(&VaultEvent, nullptr);
	if (api != nullptr) {
		api->Log().Info(("Arcane Vault added as room type " + std::to_string(vault->GetId()) + ", terrain " + std::to_string(vault->GetTerrainId())
			+ "; it behaves as room type " + std::to_string(vault->GetBehavesLike()) + ".").c_str());
	}
}

// The Firepit: a trap of the mod's own (IModContent::Traps) that melts ice. It goes only on a sheet of ice on the keeper's own
// claimed floor, needs a Workshop but no work in it, and burns out after about five seconds: the sheet is gone, the pit with
// it, and the keeper gets three quarters of the price back. Enemies that come too near while it burns catch fire. The
// computer's keepers melt the ice on their floors with it too, one at a time.
//
// The game keeps the turn a trap was made on, and the fire on a creature, and saves both, so the mod has nothing to remember.
#include "Christmas.h"
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

namespace {
	using namespace KeeperForge2;
	using Christmas::api;

	// The Spike trap: it lies on the floor and nobody walks around it.
	constexpr std::uint8_t CopiedTrap = 10;
	// The trap record's height, in 1/4096ths of a tile.
	constexpr std::size_t HeightOffset = 0x1C4;
	constexpr std::uint32_t PitHeight = 2048;
	constexpr std::int32_t Tile = 4096;
	// These are the same for everyone: they change the game.
	constexpr std::uint16_t Cost = 200;
	constexpr std::int32_t GoldBack = Cost * 3 / 4;
	constexpr std::uint32_t TurnsPerSecond = 4;
	constexpr std::uint32_t BurnsForTurns = 5 * TurnsPerSecond;
	constexpr std::uint16_t OnFireTurns = 6 * TurnsPerSecond;
	constexpr std::uint16_t DamageEachTurn = 25;
	// From the pit's middle, where creatures catch fire.
	constexpr std::int64_t Reach = 1900;
	// The flames the game draws on burning creatures (Effects.kwd).
	constexpr std::uint16_t FlameEffect = 88;

	// The computer's keepers: how often each may build one, with how much gold, and how many at once.
	constexpr std::uint32_t ComputerTurns = 10 * TurnsPerSecond;
	constexpr std::int32_t ComputerGold = 1500;
	constexpr std::uint32_t ComputerPits = 2;
	constexpr std::uint8_t FirstKeeper = 3;
	constexpr std::uint8_t LastKeeper = 7;
	constexpr std::uint8_t Workshop = 10;

	ITrapType* firepit = nullptr;

	bool MayStand(std::uint32_t x, std::uint32_t y, std::uint8_t, void*) { return Christmas::IsIceSheet(x, y); }

	void BuildForComputer(IModGame& game, std::uint8_t type, std::uint32_t turn, const std::vector<ModThing>& pits) {
		for (std::uint8_t keeper = FirstKeeper; keeper <= LastKeeper; ++keeper) {
			// Not all in the same turn.
			if ((turn + keeper * 8u) % ComputerTurns != 0 || !game.IsComputerPlayer(keeper) || game.GetGold(keeper) < ComputerGold
				|| game.CountRooms(keeper, Workshop) == 0) continue;
			std::uint32_t burning = 0;
			for (const auto& pit : pits) if (pit.owner == keeper) ++burning;
			if (burning >= ComputerPits) continue;
			const auto sheets = Christmas::IceSheetsOf(keeper);
			if (sheets.empty()) continue;
			// Refused where a trap or door stands; another time, another place.
			const auto& place = sheets[game.Random(static_cast<std::uint32_t>(sheets.size()))];
			if (game.PlaceTrap(keeper, type, place.x, place.y)) {
				api->Log().Debug(("Computer keeper " + std::to_string(keeper) + " builds a Firepit at " + std::to_string(place.x) + ", " + std::to_string(place.y) + ".").c_str());
			}
		}
	}

	void SetAlight(const ModCreature& creature, void* context) {
		const auto& pit = *static_cast<const ModThing*>(context);
		const std::int64_t dx = creature.x - pit.x;
		const std::int64_t dy = creature.y - pit.y;
		auto& game = api->Game();
		if (dx * dx + dy * dy > Reach * Reach || !game.AreEnemies(pit.owner, creature.owner) || !game.IsOnGround(creature.tag)) return;
		game.BurnCreature(creature.tag, pit.owner, OnFireTurns, DamageEachTurn);
	}
}

void Christmas::RegisterFirepit(IModContent& content) {
	firepit = content.Traps().AddCopy(CopiedTrap, "Firepit");
	if (firepit == nullptr) return;
	firepit->SetMesh("Christmas_Firepit");
	firepit->SetIcon("Christmas_FirepitIcon");
	firepit->SetShownName("Firepit");
	firepit->SetDescription("Melts the ice on one of your claimed tiles, then burns out. Goes only on ice, is ready at once, and three quarters of its price "
		"comes back. Enemies that step in it catch fire.");
	firepit->SetCost(Cost);
	firepit->SetHarmless();
	firepit->SetBuiltAtOnce();
	firepit->SetPlacement(&MayStand, nullptr);
	if (firepit->GetRecordSize() >= HeightOffset + sizeof(PitHeight)) std::memcpy(firepit->GetRecord() + HeightOffset, &PitHeight, sizeof(PitHeight));
}

void Christmas::FirepitTurn(std::uint32_t turn) {
	const auto type = firepit != nullptr ? firepit->GetId() : std::uint8_t{ 0 };
	if (type == 0) return;
	auto& game = api->Game();
	std::vector<ModThing> pits;
	game.ForEachTrap(type, [](const ModThing& trap, void* context) { static_cast<std::vector<ModThing>*>(context)->push_back(trap); }, &pits);
	for (auto& pit : pits) {
		const auto x = static_cast<std::uint32_t>(pit.x / Tile);
		const auto y = static_cast<std::uint32_t>(pit.y / Tile);
		if (turn - pit.madeTurn >= BurnsForTurns) {
			MeltIceSheet(x, y);
			if (game.DestroyTrap(pit.tag)) game.AddGold(pit.owner, GoldBack, x, y);
			continue;
		}
		for (int i = 0; i < 2; ++i) {
			const auto aside = [&game] { return static_cast<std::int32_t>(game.Random(1000)) - 500; };
			const auto flameX = pit.x + aside();
			const auto flameY = pit.y + aside();
			game.AddEffect(FlameEffect, pit.owner, flameX, flameY, 300 + static_cast<std::int32_t>(game.Random(900)));
		}
		game.ForEachCreature(0, &SetAlight, &pit);
	}
	BuildForComputer(game, type, turn, pits);
}

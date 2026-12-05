// Christmas: an official KeeperForge2 mod that makes the dungeon festive.
//
// What it does now:
// - Snow: dirt paths, claimed floors and the tops of rock get snow drawn over them, drifts with soft edges,
//   a light frost between them and a few sparkles. Reinforced walls get a little, and never on their keeper's color.
// - Snow drifts: on dirt paths the snow is 3D, deep in some spots and thin or gone in others, no two stretches alike
//   (SnowDrifts.cpp). What is painted there is only the frost between them.
// - Christmas lights along reinforced walls, with their light on the wall and the floor (ChristmasLights.cpp).
//
// - Santa hats on Imps and Dwarves (SantaHats.cpp), and snowmen about the dungeon (Snowmen.cpp).
// - Horny as Santa Claus, or himself dressed up, with a candy cane for a scythe (Santa.cpp).
// - Blocks of ice in the rock, which leave slippery floor when dug out (Ice.cpp), and a trap that melts it (Firepit.cpp).
//
// How the snow works: it is drawn in code over the game's own textures as the game loads them (IModTextures, ModApi.h), so the
// mod ships no art of the game's. Each texture comes at several sizes; everything here is worked out in
// 0 to 1 across the texture, so every size gets the same drawing.
#include "Christmas.h"
#include "IMod.h"
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <initializer_list>
#include <iterator>
#include <string>

KeeperForge2::IModApi* Christmas::api = nullptr;

namespace {
	using namespace KeeperForge2;
	using Christmas::api;

	// ---- Small helpers.
	float Clamp01(float value) { return std::clamp(value, 0.0f, 1.0f); }
	float Mix(float a, float b, float t) { return a + (b - a) * t; }
	float SmoothStep(float edge0, float edge1, float x) {
		const float t = Clamp01((x - edge0) / (edge1 - edge0));
		return t * t * (3.0f - 2.0f * t);
	}
	float Fraction(float value) { return value - std::floor(value); }
	// A number from 0 to 1 for a lattice point: the same everywhere, every time (no clock, no random state).
	float Hash(std::int32_t x, std::int32_t y, std::uint32_t seed) {
		std::uint32_t h = static_cast<std::uint32_t>(x) * 0x8DA6B343u ^ static_cast<std::uint32_t>(y) * 0xD8163841u ^ seed * 0xCB1AB31Fu;
		h ^= h >> 15;
		h *= 0x2C1B3C6Du;
		h ^= h >> 12;
		h *= 0x297A2D39u;
		h ^= h >> 15;
		return static_cast<float>(h & 0xFFFFFF) / static_cast<float>(0x1000000);
	}
	// Smooth value noise over u, v (0 to 1) that repeats every `period` cells, so it joins up at the texture's edges (the
	// game repeats each texture tile after tile).
	float Noise(float u, float v, std::int32_t period, std::uint32_t seed) {
		const float x = u * static_cast<float>(period);
		const float y = v * static_cast<float>(period);
		const auto x0 = static_cast<std::int32_t>(std::floor(x));
		const auto y0 = static_cast<std::int32_t>(std::floor(y));
		const float fx = x - static_cast<float>(x0);
		const float fy = y - static_cast<float>(y0);
		const auto wrap = [period](std::int32_t value) { return ((value % period) + period) % period; };
		const float a = Hash(wrap(x0), wrap(y0), seed);
		const float b = Hash(wrap(x0 + 1), wrap(y0), seed);
		const float c = Hash(wrap(x0), wrap(y0 + 1), seed);
		const float d = Hash(wrap(x0 + 1), wrap(y0 + 1), seed);
		const float sx = fx * fx * (3.0f - 2.0f * fx);
		const float sy = fy * fy * (3.0f - 2.0f * fy);
		return Mix(Mix(a, b, sx), Mix(c, d, sx), sy);
	}
	// Several sizes of noise together: big drifts with smaller lumps on them. 0 to 1, mostly near 0.5.
	float Drifts(float u, float v, std::uint32_t seed) {
		float total = 0.0f;
		float weight = 0.5f;
		float weights = 0.0f;
		for (std::int32_t period = 3; period <= 48; period *= 2) {
			total += Noise(u, v, period, seed + static_cast<std::uint32_t>(period)) * weight;
			weights += weight;
			weight *= 0.5f;
		}
		return total / weights;
	}
	float Brightness(const std::uint8_t* pixel) { return (0.299f * pixel[0] + 0.587f * pixel[1] + 0.114f * pixel[2]) / 255.0f; }
	float Saturation(const std::uint8_t* pixel) {
		const int most = (std::max)({ pixel[0], pixel[1], pixel[2] });
		const int least = (std::min)({ pixel[0], pixel[1], pixel[2] });
		// Near black any color is an accident.
		return most < 24 ? 0.0f : static_cast<float>(most - least) / static_cast<float>(most);
	}
	void Put(std::uint8_t* pixel, const float color[3]) {
		for (int c = 0; c < 3; ++c) pixel[c] = static_cast<std::uint8_t>(std::lround(Clamp01(color[c]) * 255.0f));
	}

	// ---- Snow. Each kind of surface has its own amount (0 none, 1 all but covered) and seed, so floors and tops do not
	// show the same pattern.
	struct SnowKind {
		const char* setting;
		const char* defaultValue;
		const char* description;
		std::uint32_t seed;
		float amount = 0.0f;
	};
	SnowKind snowFloors{ "snow_floors", "55", "How much snow lies on dirt paths, 0 to 100.", 11 };
	SnowKind snowClaimed{ "snow_claimed", "30", "How much snow lies on claimed floors, 0 to 100 (keep it low and the keepers' colors still show).", 23 };
	SnowKind snowTops{ "snow_tops", "80", "How much snow lies on top of rock, 0 to 100 (none on gold and gems, so they are easy to find).", 37 };
	SnowKind snowWalls{ "snow_walls", "20", "How much snow lies on top of reinforced walls, 0 to 100 (never on their keeper's color).", 41 };

	// Which textures get which snow. Texture names come from the game's meshes (docs/game/mod-textures.md).
	struct SnowTarget { const char* pattern; SnowKind* kind; };
	const SnowTarget SnowTargets[] = {
		{ "T_Rock_Floor*", &snowFloors },      // dirt paths
		{ "T_Claimed_Path*", &snowClaimed },   // claimed floors, each keeper's
		{ "T_Claimed_Good", &snowClaimed },
		{ "T_Claimed_Neutral", &snowClaimed },
		{ "T_Rock_top*", &snowTops },          // the tops of earth and rock
		// Not gold and gems (T_Gold_Top*, T_Gems_Top): under snow they could not be told from rock.
		{ "T_Claimed_Top*", &snowWalls },      // the tops of reinforced walls
	};

	// The dirt paths' snow is 3D, so their texture (the same on every tile) gets no patches of its own.
	bool driftsOn = true;

	void PaintSnow(ModTexture& texture, void* context) {
		const auto& kind = *static_cast<const SnowKind*>(context);
		if (kind.amount <= 0.0f) return;
		const bool frostOnly = &kind == &snowFloors && driftsOn;
		const bool keepColors = &kind == &snowWalls || &kind == &snowClaimed;
		const float width = static_cast<float>(texture.width);
		const float height = static_cast<float>(texture.height);
		// Where the drifts start: more snow, lower threshold. Drifts stay near 0.5, so 0.2 to 0.8 covers none to nearly all.
		const float threshold = Mix(0.80f, 0.22f, kind.amount);
		// A soft edge, at least about a pixel wide at this size.
		const float edge = (std::max)(0.035f, 1.5f / width);
		const float snow[3] = { 0.93f, 0.96f, 1.0f };
		const float shadow[3] = { 0.62f, 0.70f, 0.86f };
		for (std::uint32_t y = 0; y < texture.height; ++y) {
			for (std::uint32_t x = 0; x < texture.width; ++x) {
				auto* pixel = texture.pixels + (static_cast<std::size_t>(y) * texture.width + x) * 4;
				const float u = (static_cast<float>(x) + 0.5f) / width;
				const float v = (static_cast<float>(y) + 0.5f) / height;
				const float bright = Brightness(pixel);
				// None on strongly colored parts of what a keeper owns (the wall tops' trim, the floors' gems): they tell whose it is.
				const float bare = keepColors ? 1.0f - SmoothStep(0.30f, 0.55f, Saturation(pixel)) : 1.0f;
				// Snow settles on the raised (lighter) parts first.
				const float shape = Drifts(u, v, kind.seed) * 0.78f + bright * 0.22f;
				const float cover = frostOnly ? 0.0f : bare * SmoothStep(threshold - edge, threshold + edge, shape);
				// A light frost everywhere, more with more snow.
				const float frost = bare * kind.amount * (frostOnly ? 0.20f + 0.40f * Noise(u, v, 24, kind.seed + 7) : 0.28f * Noise(u, v, 24, kind.seed + 7));
				// The snow keeps some of the surface's own light and dark, so the shapes under it still show.
				const float shade = Clamp01(0.80f + (bright - 0.35f) * 0.45f);
				// A blue shadow at the drifts' edges.
				const float rim = cover * (1.0f - cover) * 4.0f;
				float color[3];
				for (int c = 0; c < 3; ++c) {
					const float own = pixel[c] / 255.0f;
					const float white = Mix(snow[c], shadow[c], rim * 0.55f) * shade;
					color[c] = Mix(Mix(own, white, frost), white, cover);
				}
				// A few sparkles on thick snow, on a grid in 0 to 1 so every size has the same ones.
				const auto cellX = static_cast<std::int32_t>(u * 64.0f);
				const auto cellY = static_cast<std::int32_t>(v * 64.0f);
				if (cover > 0.9f && Hash(cellX, cellY, kind.seed + 101) > 0.985f) {
					for (float& channel : color) channel = Mix(channel, 1.0f, 0.7f);
				}
				Put(pixel, color);
			}
		}
	}

	// ---- Settings (the mod's config.yml).
	bool IsOn(const char* value) {
		std::string word = value != nullptr ? value : "";
		std::transform(word.begin(), word.end(), word.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
		return word != "off" && word != "false" && word != "no" && word != "0";
	}
	float Percent(const IModConfig& config, const char* key, const char* defaultValue) {
		const char* text = config.Get(key, defaultValue);
		char* end = nullptr;
		const long value = std::strtol(text, &end, 10);
		if (end == text) {
			api->Log().Warning((std::string(key) + " \"" + text + "\" is not a number from 0 to 100; using " + defaultValue + ".").c_str());
			return static_cast<float>(std::atoi(defaultValue)) / 100.0f;
		}
		return static_cast<float>(std::clamp(value, 0L, 100L)) / 100.0f;
	}

	class ChristmasMod final : public IMod {
		public:
			const char* GetName() const override { return "Christmas"; }
			const char* GetAuthor() const override { return "KeeperForge2"; }
			const char* GetDescription() const override {
				return "Makes the dungeon festive: snow on the floors and the tops of the walls, red and green Christmas lights on "
					"reinforced walls, Santa hats on Imps and Dwarves, Horny as Santa Claus, snowmen, slippery ice, and a Firepit to melt it.";
			}
			const ModSetting* GetSettings(std::size_t& count) const override {
				static const ModSetting settings[] = {
					{ "snow", "on", "Snow on the floors and the tops of the walls: on or off." },
					{ snowFloors.setting, snowFloors.defaultValue, snowFloors.description },
					{ "snow_drifts", "on", "3D snow on dirt paths, deeper in some spots than in others: on or off (then it is painted on, the same on\n"
						"every tile, and lighter to draw)." },
					{ snowClaimed.setting, snowClaimed.defaultValue, snowClaimed.description },
					{ snowTops.setting, snowTops.defaultValue, snowTops.description },
					{ snowWalls.setting, snowWalls.defaultValue, snowWalls.description },
					{ "lights", "on", "Red and green Christmas lights on reinforced walls: on or off." },
					{ "lights_height", "14", "How far down the wall the lights hang, 0 (top) to 100 (bottom)." },
					{ "lights_glow", "medium", "How much light they give off on the wall and the floor: off, low, medium or high." },
					{ "santa_hats", "on", "Santa hats on Imps and Dwarves: on or off." },
					{ "horny", "santa", "Horny's look: santa (he is Santa Claus, with pictures and a name of his own), dressed (himself with a Santa hat,\n"
						"Christmas lights and a candy cane for a scythe) or normal. He plays the same." },
					{ "snowmen", "24", "How many snowmen there are at most on a level, 0 to 40. A few stand there from the start, the rest turn up\n"
						"one at a time; then each new one takes the oldest one's place. In multiplayer the host's setting is used for everyone." },
					{ "snowmen_seconds", "60", "How often a new snowman turns up, in seconds, 5 to 250 (lower is faster). In multiplayer the host's\n"
						"setting is used for everyone." },
					{ "ice", "25", "How much of the rock is ice, 0 (none) to 100. Dug out, it leaves slippery floor, which a Firepit melts (Traps,\n"
						"with a Workshop). In multiplayer the host's setting is used for everyone." },
				};
				count = std::size(settings);
				return settings;
			}
			bool Initialize(const IModConfig& config) override {
				if (api == nullptr) return false;
				const bool snow = IsOn(config.Get("snow", "on"));
				for (auto* kind : { &snowFloors, &snowClaimed, &snowTops, &snowWalls }) kind->amount = snow ? Percent(config, kind->setting, kind->defaultValue) : 0.0f;
				driftsOn = IsOn(config.Get("snow_drifts", "on"));
				if (driftsOn && snowFloors.amount > 0.0f) Christmas::AddSnowDrifts(snowFloors.amount);
				const bool lights = IsOn(config.Get("lights", "on"));
				if (lights) Christmas::AddLights(Percent(config, "lights_height", "14"), config.Get("lights_glow", "medium"));
				auto& textures = api->Textures();
				int asked = 0;
				int given = 0;
				if (snow) {
					for (const auto& target : SnowTargets) {
						if (target.kind->amount <= 0.0f) continue;
						++asked;
						if (textures.OnTexture(target.pattern, &PaintSnow, target.kind)) ++given;
					}
				}
				if (asked > 0 && given == 0) api->Log().Warning("KeeperForge2 cannot change textures here (see its log), so there is no snow.");
				const bool hats = IsOn(config.Get("santa_hats", "on"));
				if (hats) Christmas::AddSantaHats();
				std::string horny = config.Get("horny", "santa");
				std::transform(horny.begin(), horny.end(), horny.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
				if (horny != "santa" && horny != "dressed" && horny != "normal") {
					api->Log().Warning(("horny \"" + horny + "\" is not santa, dressed or normal; using santa.").c_str());
					horny = "santa";
				}
				if (horny != "normal") Christmas::DressHorny(horny == "santa");
				const int snowmen = Christmas::StartSnowmen(std::atoi(config.Get("snowmen", "24")), std::atoi(config.Get("snowmen_seconds", "60")));
				const char* iceText = config.Get("ice", "25");
				char* iceEnd = nullptr;
				const long iceWanted = std::strtol(iceText, &iceEnd, 10);
				const int ice = Christmas::StartIce(iceEnd != iceText ? static_cast<int>(std::clamp(iceWanted, 0L, 100L)) : Christmas::DefaultIce);
				api->Log().Info((std::string("Merry Christmas! Snow ") + (snow ? "on" : "off") + ", lights " + (lights ? "on" : "off") + ", Santa hats "
					+ (hats ? "on" : "off") + ", Horny " + horny + ", up to " + std::to_string(snowmen) + " snowmen, ice " + std::to_string(ice) + ".").c_str());
				return true;
			}
			void Shutdown() override {}
	};
}

bool Christmas::HasArt() {
	static const bool found = [] {
		// The snowman's mesh stands for the whole folder: its textures are beside it.
		if (api->Meshes().Find("Christmas_Snowman") != nullptr) return true;
		api->Log().Warning("the mod's data folder is missing, so there are no Christmas lights, Santa hats or Santa, and the snowmen, the ice and the Firepit cannot be seen. "
			"Copy the data folder that comes with Christmas.dll into the same folder.");
		return false;
	}();
	return found;
}

KEEPERFORGE2_MOD_EXPORT void KeeperForge2_UseApi(KeeperForge2::IModApi& given) { Christmas::api = &given; }
KEEPERFORGE2_MOD_EXPORT void KeeperForge2_RegisterContent(KeeperForge2::IModContent& content) {
	Christmas::RegisterSnowman(content);
	Christmas::RegisterIce(content);
	Christmas::RegisterFirepit(content);
	Christmas::RegisterSanta(content);
}
KEEPERFORGE2_MOD_EXPORT KeeperForge2::IMod* KeeperForge2_CreateMod() { return new ChristmasMod(); }

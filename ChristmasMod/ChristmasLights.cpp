// Christmas lights along reinforced walls: parts added to the wall's mesh (IModMeshes), in the mod's own textures (made by
// Art\make_art.py).
// - The bulbs, red and green in turn, hang from a wire in two swags a wall tile. They stand out from the wall and are always
//   bright, however dark the dungeon is.
// - Their light, as light added to what is behind it: one sheet just in front of the wall and one just above the floor at its
//   foot. The game's own lights are not used: it would take several for every wall tile.
//
// The wall's mesh is one tile wide and high: x from -0.5 to 0.5, its face at y = -0.5 looking to -y, its top at z = -2 and its
// foot on the floor at z = -1.
#include "Christmas.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <initializer_list>
#include <iterator>
#include <string>
#include <utility>
#include <vector>

namespace {
	using namespace KeeperForge2;
	using Christmas::api;
	using Vec = std::array<float, 3>;

	constexpr float Pi = 3.14159265f;
	constexpr float WallFace = -0.5f;
	constexpr float WallTop = -2.0f;
	constexpr float Floor = -1.0f;
	// As in Art\make_art.py, which paints the light to fit.
	constexpr int Bulbs = 6;
	constexpr float Sag = 0.07f;
	constexpr float GlowAbove = 0.25f;
	// How far things stand out from the wall.
	constexpr float WireOut = 0.030f;
	constexpr float BulbsOut = 0.048f;
	constexpr float GlowOut = 0.012f;
	// The light on the floor: how far above it, and how far from the wall it reaches.
	constexpr float FloorGlowUp = 0.015f;
	constexpr float FloorGlowReach = 0.90f;

	float wireHeight = 0.14f;
	std::string glowName;

	Vec Minus(const Vec& a, const Vec& b) { return { a[0] - b[0], a[1] - b[1], a[2] - b[2] }; }
	Vec Cross(const Vec& a, const Vec& b) { return { a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0] }; }
	float Dot(const Vec& a, const Vec& b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }

	// The corners and triangles of one part; each corner has a position of its own, with the same number.
	struct Shape {
		std::vector<ModMeshCorner> corners;
		std::vector<float> positions;
		std::vector<std::uint8_t> triangles;
		Vec At(std::size_t corner) const { return { positions[corner * 3], positions[corner * 3 + 1], positions[corner * 3 + 2] }; }
		std::size_t Corner(const Vec& position, const Vec& facing, float u, float v) {
			const float length = std::sqrt(Dot(facing, facing));
			ModMeshCorner corner;
			corner.position = static_cast<std::uint16_t>(corners.size());
			corner.u = u;
			corner.v = v;
			for (int i = 0; i < 3; ++i) corner.normal[i] = facing[i] / length;
			corners.push_back(corner);
			positions.insert(positions.end(), position.begin(), position.end());
			return corners.size() - 1;
		}
		void Triangle(std::size_t a, std::size_t b, std::size_t c) {
			const Vec turn = Cross(Minus(At(b), At(a)), Minus(At(c), At(a)));
			if (Dot(turn, turn) < 1e-14f) return;
			Vec facing{};
			for (const auto corner : { a, b, c }) for (int i = 0; i < 3; ++i) facing[i] += corners[corner].normal[i];
			// The game wants a triangle's turn against its normals.
			if (Dot(turn, facing) > 0.0f) std::swap(b, c);
			for (const auto corner : { a, b, c }) triangles.push_back(static_cast<std::uint8_t>(corner));
		}
		// A level ring around x, y at z, its normals leaning down by `lean`; returns its first corner.
		std::size_t Ring(float x, float y, float z, float radius, int sides, float left, float right, float v, float lean) {
			const auto first = corners.size();
			for (int i = 0; i <= sides; ++i) {
				const float part = static_cast<float>(i) / static_cast<float>(sides);
				const float c = std::cos(2.0f * Pi * part);
				const float s = std::sin(2.0f * Pi * part);
				Corner({ x + c * radius, y + s * radius, z }, { c, s, lean }, left + (right - left) * part, v);
			}
			return first;
		}
		void Join(std::size_t above, std::size_t below, int sides) {
			for (int i = 0; i < sides; ++i) {
				Triangle(above + i, above + i + 1, below + i);
				Triangle(above + i + 1, below + i + 1, below + i);
			}
		}
		void AddTo(IModMesh& mesh, const std::string& texture, ModMeshLook look, std::size_t farTriangles) const {
			ModMeshPart part;
			part.texture = texture.c_str();
			part.corners = corners.data();
			part.cornerCount = corners.size();
			part.triangles = triangles.data();
			part.triangleCount = triangles.size() / 3;
			part.positions = positions.data();
			part.positionCount = corners.size();
			part.look = look;
			part.farTriangleCount = farTriangles;
			mesh.AddPart(part);
		}
	};

	// The wire's height at `across` (0 to 1): each swag hangs in a curve from the same height, so it goes on into the next tile.
	float WireAt(float across) {
		const float p = across * 2.0f - std::floor(across * 2.0f);
		return WallTop + wireHeight + Sag * 4.0f * p * (1.0f - p);
	}

	void AddBulbs(IModMesh& mesh) {
		Shape shape;
		// `across` goes the way the wall's texture does, from x = 0.5 to -0.5, as the glow's does.
		const auto bulbAcross = [](int bulb) { return (static_cast<float>(bulb) + 0.5f) / static_cast<float>(Bulbs); };
		constexpr int GlassSides = 5;
		constexpr int CapSides = 3;
		const float y = WallFace - BulbsOut;
		// The glass first: it is all that is kept from afar. The texture's left half is red glass, its right half green.
		for (int bulb = 0; bulb < Bulbs; ++bulb) {
			const float across = bulbAcross(bulb);
			const float x = 0.5f - across;
			const float z = WireAt(across);
			const float left = bulb % 2 == 0 ? 0.06f : 0.56f;
			const float right = left + 0.38f;
			const auto top = shape.Ring(x, y, z + 0.018f, 0.018f, GlassSides, left, right, 0.34f, -0.3f);
			const auto middle = shape.Ring(x, y, z + 0.045f, 0.034f, GlassSides, left, right, 0.55f, 0.1f);
			const auto tip = shape.Ring(x, y, z + 0.098f, 0.001f, GlassSides, left, right, 0.97f, 0.8f);
			shape.Join(top, middle, GlassSides);
			shape.Join(middle, tip, GlassSides);
		}
		const auto farTriangles = shape.triangles.size() / 3;
		for (int bulb = 0; bulb < Bulbs; ++bulb) {
			const float across = bulbAcross(bulb);
			const auto top = shape.Ring(0.5f - across, y, WireAt(across) - 0.006f, 0.013f, CapSides, 0.1f, 0.9f, 0.18f, 0.0f);
			const auto bottom = shape.Ring(0.5f - across, y, WireAt(across) + 0.020f, 0.015f, CapSides, 0.1f, 0.9f, 0.28f, 0.0f);
			shape.Join(top, bottom, CapSides);
		}
		// The wire: a narrow band, turned up toward the player's view.
		constexpr int WireSteps = 12;
		const auto first = shape.corners.size();
		for (int i = 0; i <= WireSteps; ++i) {
			const float across = static_cast<float>(i) / WireSteps;
			const float u = 0.1f + 0.8f * across;
			const float z = WireAt(across);
			shape.Corner({ 0.5f - across, WallFace - WireOut + 0.005f, z - 0.007f }, { 0.0f, -0.8f, -0.6f }, u, 0.05f);
			shape.Corner({ 0.5f - across, WallFace - WireOut - 0.005f, z + 0.007f }, { 0.0f, -0.8f, -0.6f }, u, 0.10f);
		}
		for (int i = 0; i < WireSteps; ++i) {
			const auto a = first + static_cast<std::size_t>(i) * 2;
			shape.Triangle(a, a + 1, a + 2);
			shape.Triangle(a + 1, a + 3, a + 2);
		}
		shape.AddTo(mesh, "Christmas_LightBulb", ModMeshLook::Bright, farTriangles);
	}

	void AddGlow(IModMesh& mesh) {
		// On the wall: the texture reaches from GlowAbove above the wire's ends to a tile below them.
		const auto v = [](float z) { return std::clamp((z - (WallTop + wireHeight) + GlowAbove) / (1.0f + GlowAbove), 0.0f, 1.0f); };
		const float top = (std::max)(WallTop, WallTop + wireHeight - GlowAbove);
		const float y = WallFace - GlowOut;
		const Vec out{ 0.0f, -1.0f, 0.0f };
		Shape wall;
		wall.Corner({ 0.5f, y, top }, out, 0.0f, v(top));
		wall.Corner({ -0.5f, y, top }, out, 1.0f, v(top));
		wall.Corner({ -0.5f, y, Floor }, out, 1.0f, v(Floor));
		wall.Corner({ 0.5f, y, Floor }, out, 0.0f, v(Floor));
		wall.Triangle(0, 1, 2);
		wall.Triangle(0, 2, 3);
		wall.AddTo(mesh, "Christmas_WallGlow" + glowName, ModMeshLook::Glow, 0);

		const Vec up{ 0.0f, 0.0f, -1.0f };
		const float z = Floor - FloorGlowUp;
		Shape floor;
		floor.Corner({ 0.5f, y, z }, up, 0.0f, 0.0f);
		floor.Corner({ -0.5f, y, z }, up, 1.0f, 0.0f);
		floor.Corner({ -0.5f, WallFace - FloorGlowReach, z }, up, 1.0f, 1.0f);
		floor.Corner({ 0.5f, WallFace - FloorGlowReach, z }, up, 0.0f, 1.0f);
		floor.Triangle(0, 1, 2);
		floor.Triangle(0, 2, 3);
		floor.AddTo(mesh, "Christmas_FloorGlow" + glowName, ModMeshLook::Glow, 0);
	}

	void LightWall(IModMesh& mesh, void*) {
		if (mesh.GetFrameCount() != 1 || !Christmas::HasArt()) return;
		AddBulbs(mesh);
		if (!glowName.empty()) AddGlow(mesh);
	}
}

void Christmas::AddLights(float height, const char* glow) {
	// Room for the swags and the bulbs on the wall.
	wireHeight = std::clamp(height, 0.03f, 0.75f);
	struct Choice { const char* word; const char* name; };
	constexpr Choice Choices[] = { { "off", "" }, { "low", "Low" }, { "medium", "Medium" }, { "high", "High" } };
	std::string word = glow != nullptr ? glow : "";
	for (char& c : word) if (c >= 'A' && c <= 'Z') c = static_cast<char>(c - 'A' + 'a');
	const auto choice = std::find_if(std::begin(Choices), std::end(Choices), [&](const Choice& one) { return word == one.word; });
	if (choice == std::end(Choices)) api->Log().Warning(("lights_glow \"" + word + "\" is not off, low, medium or high; using medium.").c_str());
	glowName = choice != std::end(Choices) ? choice->name : "Medium";
	// The reinforced wall.
	api->Meshes().OnMesh("CLAIMED WALL", &LightWall, nullptr);
}

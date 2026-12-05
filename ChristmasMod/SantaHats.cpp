// Santa hats for Imps and Dwarves: a part added to each of their meshes (IModMeshes), made in code, with the mod's own
// texture (data\EngineTextures\Christmas_SantaHat.png).
//
// A creature's animation is a mesh file of its own with every point's place in every frame. The hat is made once, to fit the
// head as it is in the creature's standing pose. In each frame of each file the head's points are found again, and how they
// have moved and turned since that pose is how the hat moves.
#include "Christmas.h"
#include "Fit.h"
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
	using namespace Christmas;
	// A creature with a hat. Its head's points by number, as they are in its files with nothing in its hands; files with
	// something more (a horn, a bottle, a chicken) have those points first, so the head's numbers are moved along.
	struct Wearer {
		const char* what;
		// A texture of its body that all its files use, and the still mesh of its standing pose.
		const char* texture;
		const char* pose;
		std::vector<std::size_t> head;
		// The middle of the hat's rim in that pose, how far it leans back (in radians), its size to the sides and to the front
		// and back, and its height.
		Vec rim;
		double lean;
		double acrossX;
		double acrossY;
		double height;
		int hats = 0;
	};
	Wearer imp{ "Imp", "impfrnt", "Imp-PoseFrame", { 64, 65, 66, 67, 68, 69, 70, 71, 72, 73 }, { 0.001, 0.004, -0.332 }, 0.28, 0.050, 0.052, 0.135 };
	// Over his helmet; its horns stick out of the hat.
	Wearer dwarf{ "Dwarf", "DWARFfrnt", "Dwa-PoseFrame", { 62, 63, 66, 69, 70, 71, 72, 73, 76, 78, 79, 81 }, { 0.0, 0.010, -0.404 }, 0.10, 0.062, 0.066, 0.150 };

	// ---- The hat's shape, in the pose's place.
	struct Hat {
		std::vector<Vec> positions;
		std::vector<ModMeshCorner> corners;
		std::vector<std::uint8_t> triangles;
	};
	void AddTriangle(Hat& hat, std::size_t a, std::size_t b, std::size_t c) {
		const Vec turn = Cross(hat.positions[b] - hat.positions[a], hat.positions[c] - hat.positions[a]);
		if (Length(turn) < 1e-9) return;
		Vec facing{};
		for (const auto corner : { a, b, c }) facing = facing + Vec{ hat.corners[corner].normal[0], hat.corners[corner].normal[1], hat.corners[corner].normal[2] };
		// The game wants a triangle's turn against its normals.
		if (Dot(turn, facing) > 0.0) std::swap(b, c);
		for (const auto corner : { a, b, c }) hat.triangles.push_back(static_cast<std::uint8_t>(corner));
	}
	// Each corner has a position of its own, with the same number.
	void AddCorner(Hat& hat, const Vec& position, const Vec& normal, double u, double v) {
		ModMeshCorner corner;
		corner.position = static_cast<std::uint16_t>(hat.positions.size());
		corner.u = static_cast<float>(u);
		corner.v = static_cast<float>(v);
		for (int i = 0; i < 3; ++i) corner.normal[i] = static_cast<float>(normal[i]);
		hat.positions.push_back(position);
		hat.corners.push_back(corner);
	}
	// The grid of corners from `first` on, rows of `sides` + 1, joined with triangles.
	void JoinRows(Hat& hat, std::size_t first, std::size_t rows, std::size_t sides) {
		for (std::size_t row = 0; row + 1 < rows; ++row) {
			for (std::size_t side = 0; side < sides; ++side) {
				const auto a = first + row * (sides + 1) + side;
				const auto b = a + sides + 1;
				AddTriangle(hat, a, a + 1, b);
				AddTriangle(hat, a + 1, b + 1, b);
			}
		}
	}
	Hat MakeHat(const Wearer& wearer) {
		const Vec up = Unit({ 0.0, -std::sin(wearer.lean), -std::cos(wearer.lean) });
		const Vec side{ 1.0, 0.0, 0.0 };
		Vec front = Cross(side, up);
		if (front[1] < 0.0) front = front * -1.0;
		const Vec flop = side * 0.8 - front * 0.6;
		const double h = wearer.height;
		const double f = h * 0.16;
		// Rings from the rim to the tip: how far up, how wide, how far flopped over.
		struct Ring { double up, width, flop; };
		const Ring fur[] = { { -0.50 * f, 0.93, 0.0 }, { -0.55 * f, 1.14, 0.0 }, { 0.55 * f, 1.16, 0.0 }, { 0.75 * f, 0.93, 0.0 } };
		const Ring felt[] = { { 0.60 * f, 0.96, 0.0 }, { 0.34 * h, 0.80, 0.0 }, { 0.62 * h, 0.54, 0.10 }, { 0.80 * h, 0.36, 0.30 }, { 0.78 * h, 0.20, 0.56 } };
		constexpr std::size_t Sides = 10;
		Hat hat;
		// The texture's upper half is red felt, its lower half white fur.
		const auto tube = [&](const Ring* rings, std::size_t count, double top, double bottom) {
			const auto first = hat.positions.size();
			for (std::size_t i = 0; i < count; ++i) {
				const Vec middle = wearer.rim + up * rings[i].up + flop * (rings[i].flop * h);
				for (std::size_t j = 0; j <= Sides; ++j) {
					const double turn = 2.0 * Pi * static_cast<double>(j) / Sides;
					const double c = std::cos(turn);
					const double s = std::sin(turn);
					const Vec position = middle + side * (c * wearer.acrossX * rings[i].width) + front * (s * wearer.acrossY * rings[i].width);
					AddCorner(hat, position, Unit(side * (c / wearer.acrossX) + front * (s / wearer.acrossY)), 0.02 + 0.96 * static_cast<double>(j) / Sides,
						top + (bottom - top) * static_cast<double>(i) / static_cast<double>(count - 1));
				}
			}
			JoinRows(hat, first, count, Sides);
		};
		tube(fur, std::size(fur), 0.55, 0.95);
		tube(felt, std::size(felt), 0.05, 0.45);
		// The bobble.
		constexpr std::size_t BobbleSides = 8;
		constexpr std::size_t BobbleSteps = 4;
		const Vec middle = wearer.rim + up * (0.73 * h) + flop * (0.63 * h);
		const auto first = hat.positions.size();
		for (std::size_t i = 0; i <= BobbleSteps; ++i) {
			const double down = Pi * static_cast<double>(i) / BobbleSteps;
			for (std::size_t j = 0; j <= BobbleSides; ++j) {
				const double turn = 2.0 * Pi * static_cast<double>(j) / BobbleSides;
				const Vec normal = up * std::cos(down) + (side * std::cos(turn) + front * std::sin(turn)) * std::sin(down);
				AddCorner(hat, middle + normal * (0.15 * h), normal, 0.02 + 0.96 * static_cast<double>(j) / BobbleSides, 0.55 + 0.40 * static_cast<double>(i) / BobbleSteps);
			}
		}
		JoinRows(hat, first, BobbleSteps + 1, BobbleSides);
		return hat;
	}

	// Measured over every Imp and Dwarf file: the head differs from its pose by 0.005 at most, anything else by 0.026 or more.
	constexpr double SameHead = 0.012;

	// ---- Each mesh.
	void PutHatOn(IModMesh& mesh, void* context) {
		auto& wearer = *static_cast<Wearer*>(context);
		// Other things of a like name ("Impen rock"), and torn off arms and legs.
		if (!mesh.UsesTexture(wearer.texture) || !Christmas::HasArt()) return;
		const auto* pose = api->Meshes().Find(wearer.pose);
		if (pose == nullptr) return;
		const auto head = Points(*pose, 0, wearer.head, 0);
		if (head.empty()) return;
		const auto last = *std::max_element(wearer.head.begin(), wearer.head.end());
		double best = SameHead;
		std::size_t moved = 0;
		bool found = false;
		for (std::size_t by = 0; last + by < mesh.GetPositionCount(); ++by) {
			const double unlike = Unlike(head, Points(mesh, 0, wearer.head, by));
			if (unlike >= best) continue;
			best = unlike;
			moved = by;
			found = true;
		}
		if (!found) {
			api->Log().Debug((std::string("No hat on ") + mesh.GetName() + ": it has no " + wearer.what + "'s head.").c_str());
			return;
		}
		auto hat = MakeHat(wearer);
		std::vector<float> positions;
		positions.reserve(mesh.GetFrameCount() * hat.positions.size() * 3);
		for (std::size_t frame = 0; frame < mesh.GetFrameCount(); ++frame) {
			const auto now = Points(mesh, frame, wearer.head, moved);
			if (now.empty()) return;
			const auto move = BestMove(head, now);
			for (const auto& position : hat.positions) {
				for (const double value : move.Apply(position)) positions.push_back(static_cast<float>(value));
			}
			// A mesh has one normal a corner for all its frames, so they are the first frame's.
			if (frame == 0) {
				for (auto& corner : hat.corners) {
					const Vec normal = move.Turn({ corner.normal[0], corner.normal[1], corner.normal[2] });
					for (int i = 0; i < 3; ++i) corner.normal[i] = static_cast<float>(normal[i]);
				}
			}
		}
		ModMeshPart part;
		part.texture = "Christmas_SantaHat";
		part.corners = hat.corners.data();
		part.cornerCount = hat.corners.size();
		part.triangles = hat.triangles.data();
		part.triangleCount = hat.triangles.size() / 3;
		part.positions = positions.data();
		part.positionCount = hat.positions.size();
		if (mesh.AddPart(part)) ++wearer.hats;
	}
}

void Christmas::AddSantaHats() {
	auto& meshes = api->Meshes();
	meshes.OnMesh("Imp*", &PutHatOn, &imp);
	meshes.OnMesh("Dwa*", &PutHatOn, &dwarf);
}

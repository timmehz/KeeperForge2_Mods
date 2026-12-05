// Horny for Christmas, in one of two ways (the mod's setting `horny`). Only the look: he walks, fights and roars as ever.
// - Santa Claus in his place: a fat man in a red coat with white fur, a beard and a hat, with a candy cane for a scythe.
// - Himself, dressed up: a Santa hat between his horns, Christmas lights around his horns and his body, and the candy cane.
//
// The models are the mod's own (SantaModel.h, made by Art\santa.py). Horny's animations are mesh files that hold every point's
// place in every frame, all with the same points in the same order. Some of his points always move together, as if on one bone.
// How each such group has moved and turned since his standing pose is how the parts of Santa on that bone move; by a joint a
// corner goes a little with each side. Then Horny's own parts are taken away, or only his scythe.
//
// His pictures in the panel and the menus are drawn from the same model (Art\santa.py), and the game's texts call him Santa.
#include "Christmas.h"
#include "Fit.h"
#include "SantaModel.h"
#include <array>
#include <cstddef>
#include <cstdint>
#include <iterator>
#include <string>
#include <utility>
#include <vector>

namespace {
	using namespace KeeperForge2;
	using Christmas::api;
	using namespace Christmas;

	constexpr const char* HornyBody = "ReaperTorso";
	constexpr const char* HornyPose = "REA3-PoseFrame";
	constexpr const char* HornyScythe = "ReaperSchythe";
	// What he is drawn with; the gem he picks up in some animations is not among them.
	constexpr const char* HornyTextures[] = { "ReaperLegs", "ReaperBack", "ReaperTorso", "ReaperFace", HornyScythe };

	// His points by bone, in the model's order (BONES in santa.py). Found by which points keep their distances to each other over
	// all of his animations, to within 0.005 of a tile for nearly all of them.
	const std::vector<std::size_t> Bones[] = {
		{ 0, 2, 15, 17, 18, 73, 23 },                                                                               // pelvis
		{ 0, 7, 8, 9, 16, 17, 18, 21, 23, 63, 73, 75, 76, 77, 78, 177, 187, 3, 4 },                                  // belly
		{ 5, 6, 22, 24, 25, 27, 65, 74, 79, 80, 148, 149 },                                                         // chest
		{ 110, 112, 113, 114, 115, 116, 117, 118, 119, 120, 132, 133, 134, 135, 136, 137, 138, 139, 140, 141, 192, 193, 194, 195 }, // head
		{ 64, 83, 84, 85, 87, 88, 90, 189, 190 },                                                                   // right arm
		{ 86, 89, 91, 92, 142, 143, 144, 145, 146, 147 },
		{ 155, 156, 157, 158, 159, 160, 161, 162, 166, 167, 168, 169, 170, 174, 175, 176 },                         // and the scythe in it
		{ 20, 28, 29, 30, 31, 32, 33, 35, 188 },                                                                    // left arm
		{ 34, 36, 37, 38, 39, 40 },
		{ 41, 42, 43, 44, 150, 151, 152, 153, 154 },
		{ 62, 72, 93, 94, 95, 97, 98, 99 },                                                                         // right leg
		{ 66, 96, 100, 101, 102, 103, 104, 105 },
		{ 67, 68, 69, 70, 71, 106, 107, 108, 109 },
		{ 1, 19, 45, 46, 47, 48, 49, 50 },                                                                          // left leg
		{ 11, 51, 52, 53, 54, 55, 56, 57 },
		{ 10, 12, 13, 14, 58, 59, 60, 61, 178 },
	};
	constexpr std::size_t BoneCount = std::size(Bones);
	constexpr std::size_t Chest = 2;
	constexpr std::size_t Head = 3;
	// The right side's, then the left's.
	constexpr std::size_t UpperArms[2] = { 4, 7 };
	// His head is the same in every file to 0.0015; another creature's (or a changed Horny's) is not.
	constexpr double SameHead = 0.012;

	// The game's pictures of him, and ours.
	constexpr const char* Pictures[][2] = {
		{ "gui\\creatures\\evil\\reaper", "Christmas_SantaIcon" },
		{ "gui\\creatures\\evil\\reaper-bg", "Christmas_SantaPortrait" },
		{ "gui\\spells\\summon_reaper", "Christmas_SantaSpell" },
		{ "gui\\spells\\summon_reaper-2", "Christmas_SantaSpell" },
	};
	// The weapon's, while he is possessed: the candy cane, either way.
	constexpr const char* WeaponPicture[2] = { "gui\\icons\\1st-person\\m-reaper", "Christmas_SantaWeapon" };
	// What the English texts call him; a name stays as it is in most other languages. The longer first.
	constexpr const char* Names[][2] = {
		{ "The Horned Reaper", "Santa Claus" },
		{ "the Horned Reaper", "Santa Claus" },
		{ "Horned Reaper", "Santa Claus" },
		{ "HORNED REAPER", "SANTA CLAUS" },
		{ "Horny", "Santa" },
		{ "HORNY", "SANTA" },
	};
	bool asSanta = false;

	using Moves = std::array<Move, BoneCount>;
	// Where the bones are in one frame, and how far each arm is moved as a whole: outward from a fat body, and back to the shoulder
	// when Horny's has slid away from his chest.
	struct Frame {
		Moves moves;
		Vec arms[2];
	};
	std::vector<Frame> FindBones(const IModMesh& pose, const IModMesh& mesh) {
		std::vector<std::vector<Vec>> still;
		for (const auto& bone : Bones) {
			still.push_back(Points(pose, 0, bone, 0));
			if (still.back().empty()) return {};
		}
		if (Unlike(still[Head], Points(mesh, 0, Bones[Head], 0)) > SameHead) return {};
		std::vector<Frame> frames(mesh.GetFrameCount());
		for (std::size_t f = 0; f < frames.size(); ++f) {
			auto& frame = frames[f];
			for (std::size_t b = 0; b < BoneCount; ++b) {
				const auto now = Points(mesh, f, Bones[b], 0);
				if (now.empty()) return {};
				frame.moves[b] = BestMove(still[b], now);
			}
			for (int side = 0; side < 2; ++side) {
				const auto& at = SantaModel::Shoulders[side];
				const Vec shoulder{ at[0], at[1], at[2] };
				const auto& chest = frame.moves[Chest];
				frame.arms[side] = chest.Turn({ side == 0 ? -SantaModel::ArmOut : SantaModel::ArmOut, 0.0, 0.0 })
					+ (chest.Apply(shoulder) - frame.moves[UpperArms[side]].Apply(shoulder)) * SantaModel::HeldBack;
			}
		}
		return frames;
	}

	// SantaModel's whole numbers.
	constexpr double PositionUnit = 1.0 / 10000.0;
	constexpr double NormalUnit = 1.0 / 127.0;
	constexpr float TextureUnit = 1.0f / 4096.0f;
	constexpr double WeightUnit = 1.0 / 255.0;

	bool AddPart(IModMesh& mesh, const SantaModel::Part& model, const std::vector<Frame>& frames) {
		std::vector<ModMeshCorner> corners(model.cornerCount);
		std::vector<float> positions;
		positions.reserve(frames.size() * model.cornerCount * 3);
		for (const auto& frame : frames) {
			for (std::size_t c = 0; c < model.cornerCount; ++c) {
				const auto& corner = model.corners[c];
				const Vec still{ corner.position[0] * PositionUnit, corner.position[1] * PositionUnit, corner.position[2] * PositionUnit };
				Vec place{};
				for (int i = 0; i < 4; ++i) {
					if (corner.weights[i] != 0) place = place + frame.moves[corner.bones[i]].Apply(still) * (corner.weights[i] * WeightUnit);
				}
				if (corner.out != 0) place = place + frame.arms[corner.out < 0 ? 0 : 1];
				for (const double value : place) positions.push_back(static_cast<float>(value));
			}
		}
		// A mesh has one normal a corner for all its frames, so they are the first frame's.
		for (std::size_t c = 0; c < model.cornerCount; ++c) {
			const auto& corner = model.corners[c];
			const Vec still{ corner.normal[0] * NormalUnit, corner.normal[1] * NormalUnit, corner.normal[2] * NormalUnit };
			Vec normal{};
			for (int i = 0; i < 4; ++i) {
				if (corner.weights[i] != 0) normal = normal + frames.front().moves[corner.bones[i]].Turn(still) * (corner.weights[i] * WeightUnit);
			}
			normal = Unit(normal);
			corners[c].position = static_cast<std::uint16_t>(c);
			corners[c].u = corner.texture[0] * TextureUnit;
			corners[c].v = corner.texture[1] * TextureUnit;
			for (int i = 0; i < 3; ++i) corners[c].normal[i] = static_cast<float>(normal[i]);
		}
		ModMeshPart part;
		part.texture = model.texture;
		part.corners = corners.data();
		part.cornerCount = corners.size();
		part.triangles = model.triangles;
		part.triangleCount = model.triangleCount;
		part.positions = positions.data();
		part.positionCount = corners.size();
		part.look = model.bright ? ModMeshLook::Bright : ModMeshLook::Lit;
		return mesh.AddPart(part);
	}

	void Dress(IModMesh& mesh, void*) {
		if (!mesh.UsesTexture(HornyBody) || !Christmas::HasArt()) return;
		const auto* pose = api->Meshes().Find(HornyPose);
		const auto frames = pose != nullptr ? FindBones(*pose, mesh) : std::vector<Frame>{};
		if (frames.empty()) {
			api->Log().Warning((std::string("Horny's ") + mesh.GetName() + " is not as expected (changed by a mod?), so he is not dressed for Christmas in it.").c_str());
			return;
		}
		// What is his goes only once all of the new is there.
		if (!asSanta) {
			for (const auto& part : SantaModel::DressedParts) if (!AddPart(mesh, part, frames)) return;
			mesh.RemoveParts(HornyScythe);
			return;
		}
		for (const auto& part : SantaModel::Parts) if (!AddPart(mesh, part, frames)) return;
		for (const auto* texture : HornyTextures) mesh.RemoveParts(texture);
	}
}

void Christmas::DressHorny(bool santa) {
	asSanta = santa;
	api->Meshes().OnMesh("REA3*", &Dress, nullptr);
	api->Textures().ReplacePicture(WeaponPicture[0], WeaponPicture[1]);
	// His own pictures and name go with his own face.
	if (santa) for (const auto& picture : Pictures) api->Textures().ReplacePicture(picture[0], picture[1]);
}

void Christmas::RegisterSanta(IModContent& content) {
	if (!asSanta) return;
	for (const auto& name : Names) content.ReplaceWords(name[0], name[1]);
}

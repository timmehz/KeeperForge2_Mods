#pragma once
// Finding how a group of a creature's points has moved and turned (SantaHats.cpp, Santa.cpp).
#include "ModApi.h"
#include <array>
#include <cmath>
#include <cstddef>
#include <vector>
namespace Christmas {
	using KeeperForge2::IModMesh;
	using Vec = std::array<double, 3>;
	constexpr double Pi = 3.14159265358979323846;

	inline Vec operator+(const Vec& a, const Vec& b) { return { a[0] + b[0], a[1] + b[1], a[2] + b[2] }; }
	inline Vec operator-(const Vec& a, const Vec& b) { return { a[0] - b[0], a[1] - b[1], a[2] - b[2] }; }
	inline Vec operator*(const Vec& a, double s) { return { a[0] * s, a[1] * s, a[2] * s }; }
	inline double Dot(const Vec& a, const Vec& b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
	inline Vec Cross(const Vec& a, const Vec& b) { return { a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0] }; }
	inline double Length(const Vec& a) { return std::sqrt(Dot(a, a)); }
	inline Vec Unit(const Vec& a) {
		const double length = Length(a);
		return length > 0.0 ? a * (1.0 / length) : a;
	}

	// Some of a mesh's points in a frame, by number; moved is added to each number. Empty if it has not got them all.
	inline std::vector<Vec> Points(const IModMesh& mesh, std::size_t frame, const std::vector<std::size_t>& numbers, std::size_t moved) {
		std::vector<Vec> points;
		for (const auto number : numbers) {
			float at[3] = {};
			if (!mesh.GetPosition(frame, number + moved, at)) return {};
			points.push_back({ at[0], at[1], at[2] });
		}
		return points;
	}
	// How unlike two sets of points are, whichever way they are turned: the mean difference of their distances.
	inline double Unlike(const std::vector<Vec>& a, const std::vector<Vec>& b) {
		if (a.size() != b.size() || a.size() < 2) return 1.0;
		double total = 0.0;
		int pairs = 0;
		for (std::size_t i = 0; i < a.size(); ++i) {
			for (std::size_t j = i + 1; j < a.size(); ++j) {
				total += std::fabs(Length(a[i] - a[j]) - Length(b[i] - b[j]));
				++pairs;
			}
		}
		return total / pairs;
	}
	inline Vec Middle(const std::vector<Vec>& points) {
		Vec total{};
		for (const auto& point : points) total = total + point;
		return total * (1.0 / static_cast<double>(points.size()));
	}
	struct Move {
		std::array<Vec, 3> rows;
		Vec from;
		Vec to;
		Vec Turn(const Vec& v) const { return { Dot(rows[0], v), Dot(rows[1], v), Dot(rows[2], v) }; }
		Vec Apply(const Vec& v) const { return Turn(v - from) + to; }
	};
	// The move and turn that best takes the points `from` to `to` (Horn's method: the turn is the quaternion belonging to the
	// largest eigenvalue of a 4 by 4 matrix, found with Jacobi's rotations).
	inline Move BestMove(const std::vector<Vec>& from, const std::vector<Vec>& to) {
		Move move;
		move.from = Middle(from);
		move.to = Middle(to);
		double s[3][3] = {};
		for (std::size_t i = 0; i < from.size(); ++i) {
			const Vec a = from[i] - move.from;
			const Vec b = to[i] - move.to;
			for (int r = 0; r < 3; ++r) for (int c = 0; c < 3; ++c) s[r][c] += a[r] * b[c];
		}
		double m[4][4] = {
			{ s[0][0] + s[1][1] + s[2][2], s[1][2] - s[2][1], s[2][0] - s[0][2], s[0][1] - s[1][0] },
			{ s[1][2] - s[2][1], s[0][0] - s[1][1] - s[2][2], s[0][1] + s[1][0], s[2][0] + s[0][2] },
			{ s[2][0] - s[0][2], s[0][1] + s[1][0], s[1][1] - s[0][0] - s[2][2], s[1][2] + s[2][1] },
			{ s[0][1] - s[1][0], s[2][0] + s[0][2], s[1][2] + s[2][1], s[2][2] - s[0][0] - s[1][1] },
		};
		double v[4][4] = { { 1, 0, 0, 0 }, { 0, 1, 0, 0 }, { 0, 0, 1, 0 }, { 0, 0, 0, 1 } };
		for (int sweep = 0; sweep < 30; ++sweep) {
			for (int p = 0; p < 3; ++p) {
				for (int q = p + 1; q < 4; ++q) {
					if (std::fabs(m[p][q]) < 1e-15) continue;
					const double theta = (m[q][q] - m[p][p]) / (2.0 * m[p][q]);
					const double t = (theta >= 0.0 ? 1.0 : -1.0) / (std::fabs(theta) + std::sqrt(theta * theta + 1.0));
					const double c = 1.0 / std::sqrt(t * t + 1.0);
					const double n = t * c;
					for (int k = 0; k < 4; ++k) {
						const double a = m[k][p];
						const double b = m[k][q];
						m[k][p] = c * a - n * b;
						m[k][q] = n * a + c * b;
					}
					for (int k = 0; k < 4; ++k) {
						const double a = m[p][k];
						const double b = m[q][k];
						m[p][k] = c * a - n * b;
						m[q][k] = n * a + c * b;
					}
					for (int k = 0; k < 4; ++k) {
						const double a = v[k][p];
						const double b = v[k][q];
						v[k][p] = c * a - n * b;
						v[k][q] = n * a + c * b;
					}
				}
			}
		}
		int best = 0;
		for (int i = 1; i < 4; ++i) if (m[i][i] > m[best][best]) best = i;
		const double w = v[0][best], x = v[1][best], y = v[2][best], z = v[3][best];
		move.rows = { Vec{ w * w + x * x - y * y - z * z, 2 * (x * y - w * z), 2 * (x * z + w * y) },
			Vec{ 2 * (x * y + w * z), w * w - x * x + y * y - z * z, 2 * (y * z - w * x) },
			Vec{ 2 * (x * z - w * y), 2 * (y * z + w * x), w * w - x * x - y * y + z * z } };
		return move;
	}
}

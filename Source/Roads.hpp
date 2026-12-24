// SPDX-License-Identifier: MIT
#pragma once

/** @file Roads.hpp @brief The streets of Port Merrow as those who drive and walk in them see them. */

#include "Common.hpp"

#include <vector>

namespace Roads
{
    /** @brief Where the middle of the i-th street from the west lies. The blocks between the streets are not all as
        wide: `City::kStreetX` says where each street is; beyond the town on either side they go on as wide as the old ones. */
    [[nodiscard]] inline float streetX(int i)
    {
        constexpr int last = City::kColumns;
        return i < 0 ? City::kStreetX[0] + static_cast<float>(i) * City::kStepX : i > last ? City::kStreetX[last] + static_cast<float>(i - last) * City::kStepX : City::kStreetX[i];
    }
    /** @brief The column of blocks a place is in: the number of the street west of it. Below nought west of the town. */
    [[nodiscard]] inline int columnOf(float x)
    {
        if (x < City::kStreetX[0]) { return static_cast<int>(std::floor((x - City::kStreetX[0]) / City::kStepX)); }
        int i = 0;
        while (i < City::kColumns && x >= City::kStreetX[i + 1]) { ++i; }
        return x >= City::kStreetX[City::kColumns] ? City::kColumns + static_cast<int>(std::floor((x - City::kStreetX[City::kColumns]) / City::kStepX)) : i;
    }
    /** @brief How wide the column of blocks is, from the middle of one street to that of the next. */
    [[nodiscard]] inline float columnWide(int i) { return streetX(i + 1) - streetX(i); }
    /** @brief A crossing: the i-th street from the west with the j-th from the north. */
    struct Crossing
    {
        int i = 0, j = 0;
        [[nodiscard]] Vector3 at() const { return {streetX(i), 0.0f, static_cast<float>(j) * City::kStepZ}; }
        friend bool operator==(const Crossing&, const Crossing&) = default;
    };
    /** @brief East, south, west, north: the ways one can leave a crossing. */
    inline constexpr int kWays[4][2] = {{1, 0}, {0, 1}, {-1, 0}, {0, -1}};
    [[nodiscard]] inline bool exists(const Crossing& c) { return c.i >= 0 && c.i <= City::kColumns && c.j >= 0 && c.j <= City::kRows; }
    [[nodiscard]] inline Vector3 wayOf(int way) { return {static_cast<float>(kWays[way][0]), 0.0f, static_cast<float>(kWays[way][1])}; }
    /** @brief To the right of somebody who goes that way. One keeps right in Port Merrow. */
    [[nodiscard]] inline Vector3 rightOf(int way) { const Vector3 d = wayOf(way); return {-d.z, 0.0f, d.x}; }
    [[nodiscard]] inline Crossing next(const Crossing& from, int way) { return {from.i + kWays[way][0], from.j + kWays[way][1]}; }
    /** @brief What leads east from a crossing: - a street, B a bridge, T the way under the river, a blank nothing. */
    [[nodiscard]] inline char eastOf(const Crossing& c) { return c.i >= 0 && c.i < City::kColumns && c.j >= 0 && c.j <= City::kRows ? City::kEast[c.j][c.i] : ' '; }
    /** @brief What the way out of a crossing is made of: as `eastOf` says for streets that run east and west; the others are all streets. */
    [[nodiscard]] inline char kindOf(const Crossing& from, int way) { return way % 2 == 0 ? eastOf({std::min(from.i, from.i + kWays[way][0]), from.j}) : '-'; }
    /** @brief Whether a street leads out of a crossing that way: there is a crossing there, and no water between without a bridge or a tunnel. */
    [[nodiscard]] inline bool leads(const Crossing& from, int way) { return exists(from) && exists(next(from, way)) && kindOf(from, way) != ' '; }
    /** @brief Whether that way is a street on the level: not a bridge, which rises, nor the way under the river. */
    [[nodiscard]] inline bool isLevel(const Crossing& from, int way) { return kindOf(from, way) == '-'; }
    /** @brief Whether the tunnel passes under a crossing: who is in the street above and who is below never meet there. */
    [[nodiscard]] inline bool isOverTunnel(const Crossing& c) { return eastOf(c) == 'T' && eastOf({c.i - 1, c.j}) == 'T'; }

    /** @brief Whether those who go along the street that runs east and west, or the other, may cross now. */
    [[nodiscard]] bool isGreen(const Crossing& crossing, bool eastWest, double time);

    /**
     * @brief Where a car goes from one crossing through the next and on: points in its lane, a few metres apart.
     * @param from The crossing it comes from, @p way the way it goes, @p then the way it leaves the next crossing.
     * @param begin How far behind the first crossing its lane is taken up.
     * @return Which of the points is the line to stop at when the light is red.
     */
    std::size_t lane(std::vector<Vector3>& into, const Crossing& from, int way, int then, float begin = 9.0f);
    /** @brief A way out of the crossing one comes to by @p way: mostly straight on, never back. */
    [[nodiscard]] int choose(const Crossing& at, int way, Dice& dice);
    /** @brief The way out of a crossing that leads nearest to a place: for those who are after somebody. */
    [[nodiscard]] int towards(const Crossing& at, int way, const Vector3& place);
    /** @brief The crossing nearest to a place, and the way along the street the place lies in. */
    [[nodiscard]] Crossing nearest(const Vector3& place);

    /** @brief Where one walks round the block east and south of a crossing: the corners of the middle of its pavement. */
    [[nodiscard]] Vector3 corner(int column, int row, int which);
    /** @brief Whether a block is one that people walk round. */
    [[nodiscard]] bool hasPavement(int column, int row);
    [[nodiscard]] Vector3 placeOf(std::string_view name);
}

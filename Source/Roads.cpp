// SPDX-License-Identifier: MIT
#include "Roads.hpp"

namespace Roads
{
    bool isGreen(const Crossing& crossing, bool eastWest, double time)
    {
        // Thirteen seconds for each street, and two for those who are still in the crossing.
        if (isOverTunnel(crossing)) { return true; }
        const double phase = std::fmod(time + static_cast<double>((crossing.i * 7 + crossing.j * 13) % 30), 30.0);
        return eastWest ? phase < 13.0 : phase >= 15.0 && phase < 28.0;
    }

    std::size_t lane(std::vector<Vector3>& into, const Crossing& from, int way, int then, float begin)
    {
        const Vector3 d = wayOf(way), r = rightOf(way), start = from.at(), end = next(from, way).at();
        const float along = length(end - start), box = City::kRoad * 0.5f + 1.5f;
        for (float t = begin; t < along - box - 0.5f; t += 9.0f) { into.push_back(start + d * t + r * City::kLane); }
        const Vector3 in = start + d * (along - box) + r * City::kLane;
        into.push_back(in);
        const std::size_t line = into.size() - 1;
        if (then == way) { into.push_back(end + d * box + r * City::kLane); return line; }
        // Round the corner from this lane into that one.
        const Vector3 d2 = wayOf(then), r2 = rightOf(then), out = end + d2 * box + r2 * City::kLane;
        for (int k = 1; k <= 4; ++k)
        {
            const float t = static_cast<float>(k) / 5.0f, s = 1.0f - t;
            // Between the two lanes, held out by the corner where they would meet.
            const Vector3 meet = in + d * dot(out - in, d);
            into.push_back(in * (s * s) + meet * (2.0f * s * t) + out * (t * t));
        }
        into.push_back(out);
        return line;
    }

    int towards(const Crossing& at, int way, const Vector3& place)
    {
        if (isOverTunnel(at) && leads(at, way)) { return way; }  // Above the tunnel or in it, there is only straight on.
        int best = (way + 2) % 4;
        float nearest = 1.0e9f;
        for (const int turn : {0, 1, 3, 2})
        {
            const int then = (way + turn) % 4;
            const Crossing to = next(at, then);
            if (!leads(at, then)) { continue; }
            const float away = flatDistance(to.at(), place) + (turn == 2 ? 60.0f : 0.0f);  // Rather not back.
            if (away < nearest) { nearest = away; best = then; }
        }
        return best;
    }

    int choose(const Crossing& at, int way, Dice& dice)
    {
        if (isOverTunnel(at) && leads(at, way)) { return way; }
        int options[3], count = 0;
        for (const int turn : {0, 0, 0, 1, 3})  // Straight on three times of five.
        {
            const int then = (way + turn) % 4;
            if (leads(at, then) && count < 3 && std::find(options, options + count, then) == options + count) { options[count++] = then; }
        }
        if (count == 0) { return (way + 2) % 4; }
        // Weighted as they were listed.
        const int pick = dice.below(5);
        const int wanted = (way + (pick < 3 ? 0 : pick == 3 ? 1 : 3)) % 4;
        return leads(at, wanted) ? wanted : options[dice.below(count)];
    }

    Crossing nearest(const Vector3& place)
    {
        // The street nearest to it: the one west of its column, or the one east.
        const int column = std::clamp(columnOf(place.x), 0, City::kColumns - 1);
        const int street = place.x - streetX(column) < streetX(column + 1) - place.x ? column : column + 1;
        return {std::clamp(street, 0, City::kColumns), std::clamp(static_cast<int>(std::lround(place.z / City::kStepZ)), 0, City::kRows)};
    }

    Vector3 corner(int column, int row, int which)
    {
        const float in = City::kRoad * 0.5f + City::kWalk * 0.5f;
        const float west = streetX(column) + in, east = streetX(column + 1) - in;
        const float north = static_cast<float>(row) * City::kStepZ + in, south = static_cast<float>(row + 1) * City::kStepZ - in;
        switch (which & 3)
        {
            case 0: return {west, City::kKerb, north};
            case 1: return {east, City::kKerb, north};
            case 2: return {east, City::kKerb, south};
            default: return {west, City::kKerb, south};
        }
    }

    bool hasPavement(int column, int row) { return column >= 0 && column < City::kColumns && row >= 0 && row < City::kRows && City::kLayout[row][column] != 'V'; }

    Vector3 placeOf(std::string_view name)
    {
        for (const City::Place& place : City::kPlaces) { if (name == place.name) { return {place.x, City::kKerb, place.z}; } }
        return {};
    }
}

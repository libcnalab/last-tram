// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

#include <map>

class Car;

/** @brief A traffic signal at a crossing: red over green, lit as `Roads::isGreen` says for the street it watches. */
class Signal final : public Behaviour
{
public:
    static void describe(ComponentType<Signal>& type);
    int column = 0;
    int row = 0;
    bool eastWest = true;  ///< Whether it is for those who drive east or west.

protected:
    void onUpdate(float elapsed) override;

private:
    int shown_ = -1;
};

/**
 * @brief Fills the streets round the player: cars that drive, cars that stand at the kerb, people who walk.
 *
 * Only as far as one sees them. What has gone out of sight is taken away again; a car that stands at a kerb
 * stands there whenever one comes back, until somebody drives it away.
 */
class Traffic final : public Behaviour
{
public:
    static void describe(ComponentType<Traffic>& type);
    int cars = 10;
    int walkers = 14;
    bool parked = true;
    float police = 0.1f;   ///< Of the cars and of those on foot, how many are of the police.
    float gang = 0.0f;     ///< And how many are of the town's gangsters, who leave one alone until they are shot at.
    float reach = 170.0f;  ///< Metres round the player.
    /** @brief A car it is to look after from now on, as after those it has put on the road itself. */
    void adopt(const Car& car);

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    void drive(const Vector3& centre, const Vector3& look);
    void park(const Vector3& centre);
    /** @brief Whether something so wide would come into being there unseen: at one's back, or behind the corner of a house. */
    [[nodiscard]] bool isUnseen(const Vector3& eye, const Vector3& look, const Vector3& place, float wide) const;
    void walk(const Vector3& centre, const Vector3& look);
    void roam(const Vector3& centre);

    std::vector<EntityHandle> driving_, walking_, roaming_;  // Those of the town, and the few on the road round the lake.
    std::vector<Vector3> road_;
    std::vector<std::vector<Vector3>> ways_;  // The roads between the town and the one round the lake, each from the town outwards.
    std::map<std::uint32_t, EntityHandle> standing_;
    std::vector<EntityHandle> shown_;  ///< Of each kind one, below the ground, for a few frames: so that it is read now.
    int showing_ = 0;
    float wait_ = 0.0f, age_ = 0.0f;
    Dice dice_{20311};
};

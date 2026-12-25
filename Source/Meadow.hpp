// SPDX-License-Identifier: MIT
#pragma once

/** @file Meadow.hpp @brief What grows out in the country, blade by blade, wherever one happens to be. */

#include "Common.hpp"

/**
 * @brief Grass, wheat, ferns and reeds, set out round the camera in patches of four metres.
 *
 * The patches are the children of this entity, a square of them, and go with whoever looks: what is left behind on the one
 * side is set down again on the other. What grows on a patch follows from the map of the land and from nothing else, so one
 * who comes back finds what he left; but for wheat that a car has gone through, which lies until he has been away.
 */
class Meadow final : public Behaviour
{
public:
    static void describe(ComponentType<Meadow>& type);
    AssetRef grass, flowers, wheat, fern, reeds;
    AssetRef laid;  ///< Wheat that a car has gone over.

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    struct Patch
    {
        EntityHandle shown;
        int column = kNowhere, row = kNowhere;
        bool grows = false, flat = false;
        Vector3 place;
    };
    static constexpr int kNowhere = -1000000;
    [[nodiscard]] bool settle(Patch& patch, int column, int row);

    std::vector<Patch> patches_;
    int across_ = 0;
    float reach_ = 24.0f;
};

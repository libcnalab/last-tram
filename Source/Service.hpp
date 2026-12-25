// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

/**
 * @brief A place in the town where money buys something: petrol at a pump, a mended car at a garage, a doctor at the
 *        hospital, a gun and rounds for it over a counter.
 *
 * It only says what is sold and how near one has to be; `Game` knows the prices and what one gets.
 */
class Service final : public Component
{
public:
    static void describe(ComponentType<Service>& type);
    std::string kind = "fuel";  ///< fuel or repair, for whoever sits at a wheel; doctor, pistol, shotgun or tommy, on foot.
    float reach = 5.0f;         ///< Metres.
};

/**
 * @brief A door one goes through: in the street, into a room; in the room, back into the street.
 *
 * It says where one stands afterwards, by the name of something that is there and looks the way one is to look. It stands
 * at the foot of its wall and looks out of it; its child `Leaf` is hung at its hinge and swings away from whoever comes.
 */
class Door final : public Component
{
public:
    static void describe(ComponentType<Door>& type);
    /** @param share How far its leaf stands open, from 0 to 1. */
    void open(float share) const;
    std::string to;                 ///< The name of an entity: where one stands afterwards, and as it is turned.
    std::string prompt = "Go in";   ///< What the player is told.
    float reach = 1.8f;             ///< Metres.
};

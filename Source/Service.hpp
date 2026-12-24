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

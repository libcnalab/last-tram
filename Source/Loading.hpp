// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

/**
 * @brief What one looks at while a scene is loaded: a postcard of the place, its name, and something worth knowing.
 *
 * It comes with the dark the picture fades to, stays on the window while the next scene is read, is there again when that
 * one begins, and fades into it. The scene has it as `Loading`; which card is for which scene is in City.hpp.
 */
class Loading final
{
public:
    /** @brief Puts up the card of that scene, and goes there. */
    void leave(World& world, const std::string& scene, float fade);
    /** @brief Once a picture. */
    void update(World& world);

private:
    static void show(World& world, float share);
    bool leaving_ = false, gone_ = false;
    int first_ = 3;        // Pictures of a new scene that take long: the time they take does not count.
    float left_ = 1.7f;    // How much of it there is still to be seen: all of it down to 1, and then less and less.
};

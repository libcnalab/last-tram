// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

/**
 * @brief The wheel of a wind pump: it turns as fast as the wind blows, and the wind comes and goes.
 *
 * It belongs to the wheel itself, whose axis is z.
 */
class WindPump final : public Behaviour
{
public:
    static void describe(ComponentType<WindPump>& type);
    float speed = 150.0f;  ///< Degrees a second in a fair wind.

protected:
    void onUpdate(float elapsed) override;

private:
    float turned_ = 0.0f;
};

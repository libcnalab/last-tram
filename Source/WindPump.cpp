// SPDX-License-Identifier: MIT
#include "WindPump.hpp"

CNA_GAMEPLAY_COMPONENT(WindPump, "LastTram.WindPump")

void WindPump::describe(ComponentType<WindPump>& type) { type.field("speed", &WindPump::speed).tooltip("Degrees a second in a fair wind."); }

void WindPump::onUpdate(float elapsed)
{
    // Two slow waves of different lengths: a wind that freshens and drops, and never twice alike in an hour.
    const float wind = 0.62f + 0.28f * static_cast<float>(std::sin(world().time() * 0.11)) + 0.18f * static_cast<float>(std::sin(world().time() * 0.043 + 1.7));
    turned_ = std::fmod(turned_ + std::max(wind, 0.05f) * speed * elapsed, 360.0f);
    transform().rotation = axisAngle({0.0f, 0.0f, 1.0f}, turned_ * kPi / 180.0f);
}

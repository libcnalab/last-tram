// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

/** @brief The camera behind the player: at the shoulder on foot, farther back behind a car, nearer when a weapon is aimed. */
class FollowCamera final : public Behaviour
{
public:
    static void describe(ComponentType<FollowCamera>& type);
    EntityRef target;
    float distance = 3.3f;
    float height = 1.55f;

    /** @brief Where it looks, as a figure's heading. */
    [[nodiscard]] float heading() const { return heading_; }
    void lookAlong(float heading) { heading_ = heading; }
    /** @brief What is in the middle of the picture: where a shot goes. */
    [[nodiscard]] Vector3 aimPoint() const;
    /** @brief A point far along the middle of the picture, whatever is between: for one who shoots out of a car. */
    [[nodiscard]] Vector3 aimFar() const { const Studio::WorldTransform at = transform().world(); return at.position + rotate(at.rotation, {0.0f, 0.0f, -1.0f}) * 70.0f; }
    void shake(float much) { shake_ = std::max(shake_, much); }

protected:
    void onLateUpdate(float elapsed) override;

private:
    float heading_ = 0.0f, down_ = 0.18f, away_ = 3.3f, shake_ = 0.0f, idle_ = 0.0f, far_ = 3.3f, aside_ = 0.0f;
    Vector3 middle_;
    bool begun_ = false;
    int view_ = 0;  // Of a car: behind it, close behind it, or high and far.
};

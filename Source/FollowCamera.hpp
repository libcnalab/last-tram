// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

class Car;

/** @brief The camera behind the player: at the shoulder on foot, farther back behind a car or in it, nearer when a weapon is aimed. */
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
    void shake(float much) { shake_ = std::max(shake_, much); feel(much * 0.5f, much * 0.35f, 0.12f + 0.15f * std::min(much, 2.5f)); }
    /** @brief The same for the hands: a gamepad that is played on shakes, unless the player will not have it. */
    void feel(float heavy, float light, float seconds) { if (input().byGamepad() && !world().settings().flag("rumbleOff")) { input().rumble(heavy, light, seconds); } }
    /** @brief Whether the picture is taken from a seat of a car: then what is only seen from there is to be shown. */
    [[nodiscard]] bool isInCar() const { return seated_; }

protected:
    void onLateUpdate(float elapsed) override;

private:
    float heading_ = 0.0f, down_ = 0.18f, away_ = 3.3f, shake_ = 0.0f, idle_ = 0.0f, far_ = 3.3f, aside_ = 0.0f;
    Vector3 middle_;
    bool begun_ = false;
    /** @brief Takes the picture from where the one who sits in it has the eyes. */
    void lookOutOf(Car& car, Entity& who, float real);
    /** @brief Out of it again: everybody is seen whole, and the car as it is from the street. */
    void lookIn();
    int view_ = 0;  // Of a car: behind it, close behind it, high and far, or out of it.
    bool seated_ = false;
    EntityHandle car_, who_;   // The car it looks out of, and the one it looks for,
    AssetRef figure_;          // whose figure this is when it is not two arms.
    float carHeading_ = 0.0f, outside_ = 50.0f;  // Which way the car looked, and the angle of the camera when it is not in one.
    Vector3 sway_, carSpeed_;                     // How far the head is thrown about on its neck, and how fast the car went.
};

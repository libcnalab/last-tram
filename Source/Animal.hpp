// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

/** @brief What a beast is; how large it is and what it does follow from that. */
enum class Beast { Cow, Horse, Dog, Hen, Pigeon };

/**
 * @brief A beast that lives round a place: it grazes or pecks, goes a few steps, lifts its head at whoever comes, and runs from what frightens it.
 *
 * There are no bones in it: its children "Neck" with "Head", "LegFL" to "LegHR" or "LegL" and "LegR", "Tail", "WingL" and
 * "WingR" are turned at their joints. A dog comes to meet whoever plays and barks at him; pigeons go up all together, round
 * their square, and come down again when there is nobody. Nothing of it is reckoned farther away than one sees it.
 */
class Animal final : public Behaviour
{
public:
    static void describe(ComponentType<Animal>& type);

    Beast kind = Beast::Cow;
    float reach = 12.0f;  ///< How far from where it stands at the beginning it goes, in metres.

    /** @brief Something frightened it: a shot, or a car. @param after Seconds until it knows. */
    void startle(const Vector3& from, float after = 0.0f);

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    enum class Mood { Stand, Feed, Walk, Run, Fly, Land, Greet };

    /** @brief What it is like: how fast it goes, how long its step is, and so on. */
    struct Nature;
    [[nodiscard]] const Nature& nature() const;

    void choose();
    void look();
    void step(float elapsed);
    void fly(float elapsed);
    void pose(float elapsed);
    /** @brief Where the ground is under a place, if it is ground: not somebody who stands there. */
    [[nodiscard]] std::optional<float> ground(const Vector3& at) const;
    /** @brief Turns one of its pieces at its joint: down, to the left, and over. */
    void turn(std::string_view piece, float pitch, float yaw = 0.0f, float roll = 0.0f);
    void call();

    Dice dice_;
    Mood mood_ = Mood::Stand;
    Vector3 home_, goal_, speed_;
    float heading_ = 0.0f, pace_ = 0.0f, lean_ = 0.0f, stride_ = 0.0f, clock_ = 0.0f, bow_ = 0.0f;
    float left_ = 0.0f, watch_ = 0.0f, feel_ = 0.0f, voice_ = 0.0f, fright_ = -1.0f, tired_ = 0.0f, high_ = 0.0f, spread_ = 0.0f, glance_ = 0.0f;
    Vector3 from_;
    int barks_ = 0;
    bool stands_ = false;  // Whether it was put on the ground: when one comes near for the first time.
};

// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

#include <array>
#include <optional>

/**
 * @brief A body that falls by its own weight: over a kerb, down the stairs, against a wall, on top of a car.
 *
 * It takes over from the animation that somebody dies with, in the pose and at the speed that one has. The body is
 * eighteen points: where the bones meet, held apart by the bones, and kept from bending as nobody bends. The bones of the
 * figure are then turned to where the points are. When nothing moves any more it is left as it lies, and costs nothing.
 */
class Fall
{
public:
    static constexpr std::size_t kPoints = 18;
    using Points = std::array<Vector3, kPoints>;

    /** @brief Where the points of the body are in the scene, as it was last drawn; nothing for a figure without these bones. */
    [[nodiscard]] static std::optional<Points> pointsOf(const ModelAnimation& animation);

    /**
     * @param before The points an update ago, so many @p seconds: how fast each moves.
     * @param push What the blow gives to all of the body, in metres a second.
     * @param at Where it struck: what is near to that place gets more of it.
     */
    Fall(Entity& who, ModelAnimation& animation, const Points& now, const Points& before, float seconds, const Vector3& push, const std::optional<Vector3>& at);

    void update(float elapsed);
    [[nodiscard]] bool isDone() const { return done_; }

private:
    struct Contact { bool on = false; Vector3 point, normal; };
    void touch();
    void step();
    void hold(int one, int other, float least, float most, float strength);
    void bend();
    void rest(int point);
    void show();
    [[nodiscard]] Quaternion frameOfHips(const Points& of) const;
    [[nodiscard]] Quaternion frameOfChest(const Points& of) const;

    Entity& who_;
    ModelAnimation& animation_;
    Points now_, last_;
    Points base_;               // As it was taken over, seen from the figure.
    Vector3 hips_;              // The joint of the hips then, likewise.
    Quaternion turn_, back_;    // How the figure stands in the scene, and the other way about.
    std::array<std::array<Contact, 2>, kPoints> contacts_;     // What each point lies on, and what it leans against.
    float rises_ = 0.0f, flies_ = 0.0f;                        // The most of speed it may have, up and along.
    float ground_ = 0.0f, age_ = 0.0f, still_ = 0.0f, left_ = 0.0f;
    bool done_ = false;
};

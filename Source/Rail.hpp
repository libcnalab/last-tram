// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

/**
 * @brief A car on rails: the streetcar of line 6 in the streets, or a car of the elevated above them.
 *
 * It goes round its line, stops where people wait, rings its bell and goes on. One can board it where it stands.
 */
class RailCar final : public Behaviour
{
public:
    static void describe(ComponentType<RailCar>& type);
    std::string line = "tram";  ///< tram or el.
    float begin = 0.0f;         ///< Metres along the line where it is when the scene begins.
    float speed = 9.0f;         ///< Metres a second between stops.
    EntityRef follows;          ///< The car before it in a train.
    float gap = 14.7f;          ///< How far behind that one it runs.
    float floor = 0.72f;        ///< How high its floor is over the rails.
    float halfLength = 5.5f;    ///< From its middle to either end.
    float aisle = 0.62f;        ///< From its middle to either bench.

    [[nodiscard]] float pace() const { return pace_; }
    [[nodiscard]] bool isStanding() const { return pace_ < 0.2f; }
    /** @brief Where one steps off: beside it, on the side of the kerb or of the platform. */
    [[nodiscard]] Vector3 door() const;
    /** @brief Lets it come to the stop nearest to a place soon: if it is farther from it than `before` metres, it is put that far before it. */
    void callTo(const Vector3& where, float before);
    /** @brief A shot at it: now and then it finds one of those who ride in it. */
    void hurt(float amount, Entity* by);
    [[nodiscard]] Vector3 ahead() const { return rotate(transform().world().rotation, {0.0f, 0.0f, -1.0f}); }

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    [[nodiscard]] Vector3 at(float along, Vector3* way = nullptr) const;
    void place();
    std::vector<Vector3> points_;
    std::vector<float> lengths_, stops_;
    float total_ = 0.0f, along_ = 0.0f, pace_ = 0.0f, wait_ = 0.0f, height_ = 0.0f;
    bool leaving_ = false;
};

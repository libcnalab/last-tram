// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"
#include "Roads.hpp"

class Person;

/** @brief Who has the wheel. */
enum class Driver { None, Player, Traffic, Police, Script, Chase };

/**
 * @brief A motor car: the `Vehicle` beside it, with somebody or nobody at the wheel.
 *
 * It keeps to its lane and stops at red lights when the town drives it, makes the noises of an engine, is dented
 * and smokes, and knocks down who does not get out of its way.
 */
class Car final : public Behaviour
{
public:
    static void describe(ComponentType<Car>& type);
    std::string model = "Marlow";
    float health = 100.0f;
    Driver driver = Driver::None;
    float cruise = 10.5f;  ///< Metres a second, when the town drives.

    void hurt(float amount, Entity* by);
    [[nodiscard]] bool isWreck() const { return health <= 0.0f; }
    /** @brief Metres a second, forwards. */
    [[nodiscard]] float speed() const;
    [[nodiscard]] Vector3 ahead() const { return rotate(transform().world().rotation, {0.0f, 0.0f, -1.0f}); }

    /** @brief Seats somebody: 0 at the wheel, 1 beside it, 2 behind. */
    void seat(Person& who, int place);
    /** @brief Puts them beside the car, on the side that is free. */
    void unseat(Person& who);
    [[nodiscard]] Person* atWheel() const;
    /** @brief Where one stands to get in, in the scene. */
    [[nodiscard]] Vector3 door(bool left = true) const;

    /** @brief Lets the town drive it from a crossing, along the street that leaves it that way. */
    void route(const Roads::Crossing& from, int way, float begin = 9.0f);
    /** @brief Drives after somebody, or no longer. */
    void chase(Entity* whom) { chased_ = whom != nullptr ? whom->handle() : EntityHandle{}; }
    /** @brief For a script: drive to a place by the streets and stop there. */
    void driveTo(const Vector3& place) { goal_ = place; hasGoal_ = true; driver = Driver::Script; arrived_ = false; }
    [[nodiscard]] bool hasArrived() const { return arrived_; }
    /** @brief Lets it drive along points, one after another: a road in the country. With `round` it begins again at the end. */
    /** @param lane How far to the right of the line it keeps: nothing for one that races, a lane's width for one that meets others. */
    void follow(std::vector<Vector3> trail, bool round, float lane = 0.0f);
    /** @brief How many of those points it has passed, all rounds together. */
    [[nodiscard]] int passed() const { return passed_; }
    /** @brief Whether whoever plays has told it to keep under the speed the law allows. */
    [[nodiscard]] bool isLimited() const { return limited_; }
    static constexpr float kLimit = 17.2f;  ///< Metres a second: a little under forty miles an hour.
    /** @brief Seconds it has not moved though it wished to. */
    [[nodiscard]] float stuckFor() const { return stuck_; }

protected:
    void onStart() override;
    void onFixedUpdate(float step) override;
    void onUpdate(float elapsed) override;

private:
    void steer(float step);
    [[nodiscard]] float roomAhead(float reach) const;
    void knockDown();

    std::vector<Vector3> points_;
    std::size_t next_ = 0, line_ = 0;
    Roads::Crossing from_;
    int way_ = 0, then_ = 0;
    bool routed_ = false, hasGoal_ = false, arrived_ = false, running_ = false;
    Vector3 goal_, lastVelocity_;
    EntityHandle chased_, wheel_;
    float stuck_ = 0.0f, noise_ = 0.0f, horn_ = 0.0f, length_ = 4.4f, volley_ = 0.0f;
    std::vector<Vector3> trail_;
    std::size_t trailAt_ = 0;
    int passed_ = 0;
    bool round_ = false, limited_ = false;
    float lane_ = 0.0f;
};

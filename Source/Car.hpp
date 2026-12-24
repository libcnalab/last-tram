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
 * and smokes, and knocks down who does not get out of its way. It burns petrol when whoever plays drives it, and
 * when it is shot to pieces it burns for a moment and then goes up.
 */
class Car final : public Behaviour
{
public:
    static void describe(ComponentType<Car>& type);
    std::string model = "Marlow";
    float health = 100.0f;
    Driver driver = Driver::None;
    float cruise = 10.5f;  ///< Metres a second, when the town drives.
    float fuel = 38.0f;    ///< Litres in the tank. Only whoever plays uses them up.
    float bounty = 0.0f;   ///< Dollars for whoever destroys it in a free ride: a car of the town's gangsters.
    static constexpr float kTank = 50.0f;  ///< Litres a full tank holds.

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
    /** @brief Everybody who sits in it and is alive. */
    [[nodiscard]] std::vector<Person*> riders() const;
    /** @brief Whether it has gone up in flames: nothing can be done with it any more. */
    [[nodiscard]] bool hasBlown() const { return blown_; }
    /** @brief As it left the works: whole, its tank tight, its tyres round. */
    void mend();
    /** @brief Whether whoever plays changes its gears himself, and which he is in: -1 backwards, 0 none, 1 to 5. */
    [[nodiscard]] bool isManual() const { return manual_; }
    [[nodiscard]] int gear() const;
    float dented = 0.0f;  ///< How much of it is pushed in, all four sides together: 0 as it left the works, 4 a heap.
    bool locked = false;  ///< It stands at a kerb with its doors shut: who wants it has to force one, which takes a moment.
    [[nodiscard]] bool isLeaking() const { return leaking_; }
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
    /** @brief Leaves the road it followed and drives on by the streets, as the town's cars do. */
    void joinTown() { trail_.clear(); arrived_ = false; routed_ = false; driver = Driver::Traffic; }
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
    Vector3 goal_, lastVelocity_, blow_;  // blow_: what the last step changed about its speed.
    EntityHandle chased_, wheel_;
    float stuck_ = 0.0f, noise_ = 0.0f, horn_ = 0.0f, length_ = 4.4f, volley_ = 0.0f;
    std::vector<Vector3> trail_;
    std::size_t trailAt_ = 0;
    int passed_ = 0;
    bool round_ = false, limited_ = false;
    float lane_ = 0.0f;
    void explode();
    float fuse_ = 0.0f, burning_ = 0.0f, near_ = 0.0f;  // Seconds until it goes up, seconds it burns on, and seconds those who chase have stood beside their prey.
    bool blown_ = false, dry_ = false, leaking_ = false;  // Gone up; out of petrol; and a hole in the tank, through which the rest runs out.
    bool manual_ = false;        // Gears by hand, for whoever plays.
    int gear_ = 1;
    std::vector<float> grips_;   // What each tyre held before one of them was shot flat.
    float dents_[4] = {0.0f, 0.0f, 0.0f, 0.0f};  // How far its front, its tail, its left and its right side are pushed in: 0 not, 1 as far as tin goes.
    /** @brief A knock that took so much speed, from that side of the car: it shows. */
    void dent(const Vector3& lostHere, float lost);
    void showDents();
    float foot_ = 0.0f;  // How much petrol the engine is given, as the ear follows it: not at once.
    EntityHandle wrecker_;
};

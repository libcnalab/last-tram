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
    /** @brief Whether it has gone into the river or the lake, so deep that nobody gets out of it. */
    [[nodiscard]] bool isDrowned() const { return drowned_; }
    /** @brief Metres a second, forwards. */
    [[nodiscard]] float speed() const;
    [[nodiscard]] Vector3 ahead() const { return rotate(transform().world().rotation, {0.0f, 0.0f, -1.0f}); }

    /** @brief Seats somebody: 0 at the wheel, 1 beside it, 2 behind. */
    void seat(Person& who, int place);
    /** @brief Puts them beside the car, on the side that is free. */
    /** @param at Where, instead of beside a door: for somebody who is dragged out of it. */
    void unseat(Person& who, const std::optional<Vector3>& at = std::nullopt);
    /** @brief Opens a front door, 0 the left and 1 the right one, and lets it fall shut after so many seconds. */
    void swing(int side, float seconds);
    /** @brief How far a front door stands open, from 0 to 1. */
    [[nodiscard]] float leafAt(int side) const { return leaf_[side]; }
    /** @brief Which front door is nearer to a place: 0 the left one, 1 the right one. */
    [[nodiscard]] int sideOf(const Vector3& place) const;
    /** @brief Keeps it where it stands for so long, whoever drives it: while somebody gets in or out. */
    void hold(float seconds) { hold_ = std::max(hold_, seconds); }
    [[nodiscard]] Person* atWheel() const;
    /** @brief Everybody who sits in it and is alive. */
    [[nodiscard]] std::vector<Person*> riders() const;
    /** @brief Whether it has gone up in flames: nothing can be done with it any more. */
    [[nodiscard]] bool hasBlown() const { return blown_; }
    /** @brief As it left the works: whole, its tank tight, its tyres round. */
    void mend();
    /**
     * @brief A shot from @p from along @p way that goes @p reach at most: whether it finds one of the wheels.
     *
     * A wheel has nothing about it that stops a shot but itself, so this is asked before the shot is given to the
     * car. The first one lets the air out of the tyre; the second takes the wheel off. Neither hurts the car: one
     * does not blow a car up by shooting at its tyres. @param where Where it struck. */
    bool shotAtWheel(const Vector3& from, const Vector3& way, float reach, Vector3& where);
    /** @brief What a shot does to the wheel of that number, counted as its children are: flat the first time, off the second. */
    void strikeWheel(std::size_t index);
    /** @brief How many of its wheels are gone. */
    [[nodiscard]] int wheelsOff() const { return static_cast<int>(std::ranges::count(tyres_, 2)); }
    /** @brief Whether whoever plays changes its gears himself, and which he is in: -1 backwards, 0 none, 1 to 5. */
    [[nodiscard]] bool isManual() const { return manual_; }
    [[nodiscard]] int gear() const;
    /** @brief Shows what it is like for the one who looks out of it, or no longer: its board, its ceiling, and glass one sees through. */
    void showInside(bool on);
    /** @brief How far its wheel is turned, in radians as the driver sees it: to the left it is more than nought. */
    [[nodiscard]] float wheelTurned() const { return turned_; }
    float dented = 0.0f;  ///< How much of it is pushed in, all four sides together: 0 as it left the works, 4 a heap.
    bool locked = false;  ///< It stands at a kerb with its doors shut: who wants it has to force one, which takes a moment.
    [[nodiscard]] bool isLeaking() const { return leaking_; }
    /** @brief Where one stands to get in, in the scene. */
    [[nodiscard]] Vector3 door(bool left = true) const;

    /** @brief Lets the town drive it from a crossing, along the street that leaves it that way. */
    void route(const Roads::Crossing& from, int way, float begin = 9.0f);
    /** @brief Drives after somebody, or no longer. */
    [[nodiscard]] bool isChasing() const { return chased_.generation != 0; }
    void chase(Entity* whom);
    /** @brief For a script: drive to a place by the streets and stop there. */
    void driveTo(const Vector3& place) { goal_ = place; hasGoal_ = true; driver = Driver::Script; arrived_ = false; }
    [[nodiscard]] bool hasArrived() const { return arrived_; }
    /** @brief Lets it drive along points, one after another: a road in the country. With `round` it begins again at the end. */
    /** @param lane How far to the right of the line it keeps: nothing for one that races, a lane's width for one that meets others. */
    void follow(std::vector<Vector3> trail, bool round, float lane = 0.0f);
    /** @brief Along such points against others: whoever comes up behind a slower one goes past it. */
    void race(std::vector<Vector3> trail) { follow(std::move(trail), true); races_ = true; }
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
    /** @param left Whether what is in the way is a car that nobody sits in: that one does not drive on. */
    [[nodiscard]] float roomAhead(float reach, bool& left) const;
    void knockDown();
    /** @brief Dust on gravel, spray on a wet street, behind the wheels; only where somebody sees it. */
    void raise(const Vector3& seenFrom);

    std::vector<Vector3> points_;
    std::size_t next_ = 0, line_ = 0;
    Roads::Crossing from_;
    int way_ = 0, then_ = 0;
    bool routed_ = false, hasGoal_ = false, arrived_ = false, running_ = false;
    Vector3 goal_, lastVelocity_, blow_;  // blow_: what the last step changed about its speed.
    EntityHandle chased_, wheel_;
    float stuck_ = 0.0f, noise_ = 0.0f, horn_ = 0.0f, length_ = 4.4f, volley_ = 0.0f;
    int burst_ = 0;  // Shots left of the few that he beside the driver fires one after the other.
    /** @brief Somebody of the street gets out of the way: away from @p from, for so long. */
    void scare(Person& one, const Vector3& from, float seconds);
    float held_ = 0.0f;       // Seconds it has stood where it did not mean to: before something that does not move, or against a wall.
    float evade_ = 0.0f;      // Seconds it has at most to get round it: first back, then forward and aside, then straight again.
    bool backs_ = false;      // Whether it is still at the first of these.
    Vector3 evadeFrom_;       // Where it began the one it is at.
    float evadeWas_ = 0.0f, jammed_ = 0.0f;  // Where its nose pointed before; and seconds it has not got back, as something stands there too.
    float evadeTo_ = 1.0f;    // To which side: -1 left, 1 right; the other one each time, and to the left the first.
    bool atLight_ = false;    // Whether it waits because a light is red: that is no reason to go round anybody.
    std::vector<Vector3> trail_;
    std::size_t trailAt_ = 0;
    int passed_ = 0;
    bool round_ = false, limited_ = false;
    float lane_ = 0.0f;
    float evaded_ = 100.0f;  // Seconds since it last began to go round something.
    int about_ = 0;        // Turning round to one behind it: 1 forward, -1 backwards, 0 for not at all.
    float aboutTo_ = 1.0f, aboutFor_ = 0.0f, stood_ = 0.0f;
    Vector3 aboutFrom_;
    /** @brief Turns round in a street, forward and back again, until it looks along `way`. Whether it is still at it. */
    bool turnAbout(Vehicle& vehicle, const Vector3& way, float room, float step);
    bool races_ = false;
    float pass_ = 0.0f;  // How far to the right of the road's middle it is on its way past another.
    /** @brief Where on the road it has to be, to the right of its middle, to get past what is before it on a way that leads `along`. */
    [[nodiscard]] float wayPast(const Vector3& along, const Vector3& middle, float now, const Entity* but = nullptr) const;
    /** @brief Metres to a wall, a post or anything else that is no car and nobody, before the left and the right of its nose. */
    [[nodiscard]] std::pair<float, float> clearAhead(float reach) const;
    void explode();
    /** @brief What the river and the lake do to it: they hold it back, let it sink, and drown whoever sits in it. */
    void sink(float step);
    bool drowned_ = false, wetted_ = false;  // Under water with its seats; and in it at all.
    float drowns_ = 0.0f;                    // Seconds until it is over for whoever plays.
    float fuse_ = 0.0f, burning_ = 0.0f, near_ = 0.0f;  // Seconds until it goes up, seconds it burns on, and seconds those who chase have stood beside their prey.
    bool blown_ = false, dry_ = false, leaking_ = false;  // Gone up; out of petrol; and a hole in the tank, through which the rest runs out.
    bool manual_ = false;        // Gears by hand, for whoever plays.
    int gear_ = 1;
    /** @brief Gives every wheel what it holds: by its tyre, and by how wet the street is. */
    void holdRoad();
    float wet_ = 0.0f;
    std::vector<float> grips_;   // What each tyre held before one of them was shot flat.
    std::vector<float> radii_;   // How large each wheel was before it came off.
    std::vector<bool> drives_;   // Whether each wheel was driven, before it came off.
    std::vector<int> tyres_;     // Of each wheel: 0 round, 1 flat, 2 gone.
    /** @brief Moves its doors, and has the car in one piece whenever both are shut. */
    void leaves(float elapsed);
    float leaf_[2] = {0.0f, 0.0f}, swing_[2] = {0.0f, 0.0f};  // How far each door stands open, and how long it is still to be.
    bool apart_ = false;         // Whether the body without its doors is shown, and the doors beside it.
    AssetRef whole_;             // The body in one piece, meanwhile.
    float hold_ = 0.0f;
    float shaken_ = 0.0f;        // Seconds its driver sits still after a hard knock.
    bool shattered_ = false;     // Whether a shot has gone through its glass.
    bool within_ = false;        // Whether somebody looks out of it: then there is an inside to it.
    float turned_ = 0.0f, wipes_ = 0.0f;  // How far the wheel is turned; and where the wiper is on its way there and back.
    /** @brief Gives it the glass it has now: broken, or whole, or as one sees it from behind it. */
    void glaze();
    /** @brief Turns its wheel, and what moves on its board while that is seen. */
    void showHelm(const Vehicle& vehicle, float elapsed);
    bool honking_ = false;       // Whether whoever plays has the horn down.
    float dents_[4] = {0.0f, 0.0f, 0.0f, 0.0f};  // How far its front, its tail, its left and its right side are pushed in: 0 not, 1 as far as tin goes.
    /** @brief A knock that took so much speed, from that side of the car: it shows. */
    void dent(const Vector3& lostHere, float lost);
    void showDents();
    float foot_ = 0.0f;  // How much petrol the engine is given, as the ear follows it: not at once.
    EntityHandle wrecker_;
};

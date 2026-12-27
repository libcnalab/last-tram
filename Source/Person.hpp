// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"
#include "Fall.hpp"

#include <optional>

class Car;

/** @brief Whose side somebody is on. */
enum class Faction { Civilian, Police, Friends, Rivals, Player, Mob };  // Mob: gangsters of the town, who mind their own business until they are shot at.
/** @brief What somebody has in hand. */
enum class Arm { None, Fists, Bat, Pistol, Shotgun, Tommy };
/** @brief What somebody does when nobody tells them. */
enum class Mind { None, Stroll, Stand, Guard, Attack, Follow, Flee, Cower, Pace };  // Pace: to a place and back, with a rest at either end: somebody of the country.

/**
 * @brief Anybody in Port Merrow: walks, stands, sits in a car, is hurt and dies, holds a weapon and uses it.
 *
 * The player's figure is one too; `Player` tells it where to go. The others are told by their `mind`.
 */
class Person final : public Behaviour
{
public:
    static void describe(ComponentType<Person>& type);
    float health = 100.0f;
    Faction faction = Faction::Civilian;
    Arm arm = Arm::None;
    Mind mind = Mind::None;
    std::string walk = "Walk";
    std::string idle = "Idle";
    float accuracy = 0.45f;  ///< 0 hits nothing, 1 hits what it aims at.
    float sight = 38.0f;     ///< Metres.
    /** @brief How much of a gun's harm its shots do, and how often they find a wheel: less for those who fire from a car that chases, or no chase would last. */
    float force = 1.0f;
    float apart_ = 0.0f;        // Seconds its leader has been on another floor than it.
    /** @brief Turns its head to whom it has a reason to look at, and has it blink. */
    void lookAbout(ModelAnimation& animation, float elapsed);
    /** @brief Whom or what it looks at now, or nothing: decided a few times a second. */
    [[nodiscard]] std::optional<Vector3> regards();
    std::optional<Vector3> regard_;
    float gaze_ = 0.0f;         // Seconds until it thinks again of where to look.
    float glance_ = 0.0f;       // Seconds it still looks at whoever passes; below nought, seconds until it does again.
    float turnAside_ = 0.0f, turnDown_ = 0.0f;  // How its head is turned, against its shoulders.
    bool near_ = false;         // Whether whoever plays is near enough to see its face.
    float blink_ = 1.0f;        // Seconds until it blinks; below nought, since when it does.
    /** @brief Moves its eyes, its brows and its mouth: to where it looks, by how it feels, and to what it says. */
    void makeFace(ModelAnimation& animation, float elapsed);
    /** @brief Lets go of all that was turned: for one who is far off, or dead. */
    static void rest(ModelAnimation& animation);
    float wantAside_ = 0.0f, wantDown_ = 0.0f;  // Where it wants to look, against its shoulders. The eyes are there first and the head follows.
    float eyeAside_ = 0.0f, eyeDown_ = 0.0f, dartAside_ = 0.0f, dartDown_ = 0.0f, dart_ = 0.0f;  // Eyes are never still: they dart a little, and stay.
    float brow_ = 0.0f, frown_ = 0.0f, stress_ = 0.0f;
    float open_ = 0.0f, wide_ = 0.45f;
    const char* shapes_ = nullptr;  // Of what it says; null for nothing that is known.
    float spoken_ = 0.0f;           // Seconds since it began to.
    float slide_ = 0.0f;        // Of its way onto a seat or off it: 1 at the beginning, 0 when it is done.
    float slideTurn_ = 0.0f;    // How it stood beside the seat, against the way the seat looks.
    Vector3 slideBy_;           // The place beside the car, as the seat has it.
    bool slidesOut_ = false;
    float still_ = 0.0f;        // Seconds a stroller has not got on.
    EntityRef follows;       ///< Whom it goes after, when its mind is to follow.
    bool keep = false;       ///< Stays in the scene when it is far away or dead: somebody of a mission.
    Vector3 paceTo;          ///< Where it goes to and comes back from, when its mind is to pace: so far from where it stands.
    float grit = 0.33f;      ///< How likely it is, from 0 to 1, that somebody of the street fights for the car he is had out of.
    bool bounty = false;     ///< One of the town's gangsters: in a free ride there is money for whoever outlives him.

    /** @brief Gives it another mind, and that is what it comes back to when a fight or a fright is over. */
    void become(Mind mind);
    /** @brief Where to, and how fast, in metres a second. It stays until it is told otherwise. */
    void go(const Vector3& velocity) { wish_ = flat(velocity); }
    void face(float heading) { facing_ = heading; }
    [[nodiscard]] float heading() const { return heading_; }
    /** @brief Staggers, as from a blow, and is none the worse for it. */
    void shaken() { act("Hit"); }
    /** @brief Whether it says something at the moment. */
    [[nodiscard]] bool isSpeaking() const { return speaking_ > 0.0f; }
    [[nodiscard]] Vector3 chest() const;
    /** @brief Whether nothing stands between its eyes and @p point, as far as it sees; @p whom, and a car they sit in, are not in the way. */
    [[nodiscard]] bool sees(const Vector3& point, const Entity* whom) const;
    [[nodiscard]] float speed() const { return speed_; }

    /** @brief What a blow does to the body it strikes, should that be the end of it. */
    struct Blow
    {
        std::optional<Vector3> push;  ///< The speed it gives, in metres a second; by the weapon and the way it came when nothing is said.
        std::optional<Vector3> at;    ///< Where it struck.
    };
    void hurt(float amount, Entity* by, const Vector3& from, const Blow& blow = {});
    [[nodiscard]] bool isDead() const { return health <= 0.0f; }
    /** @brief Seconds since it died. */
    [[nodiscard]] float deadFor() const { return dead_; }

    void take(Arm which);
    /** @brief Holds the weapon out to there, or lowers it. */
    void aim(std::optional<Vector3> at);
    [[nodiscard]] bool isAiming() const { return aimed_.has_value(); }
    /** @brief A shot, or a blow, if it is ready for one. @return Whether there was one. */
    bool fire(const Vector3& at);
    void reload();
    /** @brief The next blow with the fists or a bat is so many times as hard: it was wound up. */
    void windUp(float times) { power_ = times; }
    [[nodiscard]] int loaded() const { return loaded_; }
    int spare = 0;  ///< Rounds that are not in the weapon. Only the player counts them.
    bool unhurt = false;  ///< Nothing harms it: a cheat.
    /** @brief Plays an animation once, over whatever the legs do. */
    void act(const std::string& clip);
    /** @brief Goes down on its heels, or gets up: smaller to hit, slower, and steadier with what it holds. */
    void crouch(bool down);
    [[nodiscard]] bool isCrouched() const { return crouched_; }
    /** @brief For so many seconds it moves as one who speaks: the hands and the head, whatever the rest of it does. */
    /** @param line The name of what it says, for its mouth to move to: see Lips.hpp. Without one it moves by a rule. */
    void speak(float seconds, std::string_view line = {});

    /** @brief Steps into something that moves and walks about in it: a streetcar. Where it may go is a strip of floor,
     *  so wide and so long to either side of the middle, in the measure of that thing. */
    void walkIn(Entity& car, const Vector3& at, float halfWidth, float halfLength);
    [[nodiscard]] bool isInside() const { return inside_; }
    /** @param stands On its feet all the same: a passenger of a streetcar. */
    void sitIn(Entity& seat, bool driving, bool stands = false);
    void standUp(const Vector3& at, float heading);
    /** @brief From the seat to a place beside the car, still sitting: before `standUp` puts it there on its feet. */
    void slideOut(const Vector3& to);
    /** @brief Whether it is on its way onto a seat or off it. */
    [[nodiscard]] bool isSliding() const { return slide_ > 0.0f; }
    [[nodiscard]] bool isSeated() const { return seated_; }
    /** @brief A shot was fired there. */
    void hear(const Vector3& where, Entity* by);
    /** @brief Goes for that one, with whatever it holds, until one of the two is down. */
    void attack(Entity& whom);
    /** @brief Fights for the car he was had out of: with his fists or with what lay under the seat, until he sits in it
     *  again, has had enough, or looks into a gun. */
    void defend(Entity& thief, Car& own);
    /** @brief Whether he is at that. */
    [[nodiscard]] bool defends() const { return mind == Mind::Attack && world().find(robbed_) != nullptr; }
    /** @brief Runs from there for so many seconds, whoever it is. */
    void flee(const Vector3& from, float seconds);
    /** @brief Begins to walk round the blocks, from a place on the pavement of one. */
    void stroll(int column, int row, int side, float along, int direction);
    /** @brief What somebody who is dead still has on him for whoever takes it: a gun, or nothing. */
    [[nodiscard]] Arm leaves() const;
    /** @brief It is taken from him. */
    void strip() { taken_ = true; take(Arm::None); }
    /** @brief Stands still for so many seconds and looks that way: somebody has spoken to it. */
    void stop(float seconds, float towards) { halt_ = seconds; face(towards); }
    /** @brief Whether that one is somebody to fight. */
    [[nodiscard]] bool isFoeOf(const Person& other) const;
    [[nodiscard]] static int roundsOf(Arm arm);

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    void think(float elapsed);
    void walkRound(float elapsed);
    void fight(float elapsed);
    /** @brief What one does who wants his car back: the thief out of it, or down, and in at the door. */
    void winBack(float elapsed);
    EntityHandle robbed_;       // The car that was taken from him.
    bool seenOff_ = false;      // Whether the thief is far enough for him to turn back.
    float tugs_ = 0.0f, after_ = 0.0f;  // Seconds he has been pulling at its door; and seconds he has been running after it.
    void move(float elapsed);
    void show(float elapsed);
    /** @brief What it stands like now: nobody keeps one stance for long, and no two change it together. */
    [[nodiscard]] std::string stance(float elapsed);
    float stood_ = 0.0f;        // Seconds it has been standing.
    /** @brief That way of going from now on, at a step of its own. */
    void gait(ModelAnimation& animation, const std::string& clip) const;
    int settling_ = 2;          // Updates until its stance is moved on to a moment of its own.
    [[nodiscard]] Person* findFoe();
    void die(const Vector3& from, const Vector3& push, const std::optional<Vector3>& at);
    /** @brief The first moment of a fall is played, the rest of it is what weight does to a body. */
    void fall(float elapsed);
    std::optional<Fall> fall_;
    std::optional<Fall::Points> was_;   // Where its joints were an update ago, and how long that is.
    float wasFor_ = 0.0f;
    float falls_ = 0.0f;                // Seconds after its death when its weight takes over; nought for never.
    float slumps_ = 0.0f;               // Dead on a seat: which way it sinks, over the wheel at 1 and more aside the nearer to 0.1; nought for not at all.
    Vector3 push_;
    std::optional<Vector3> struck_;

    Vector3 wish_;
    float heading_ = 0.0f, speed_ = 0.0f, stride_ = 0.0f;
    std::optional<float> facing_;
    std::optional<Vector3> aimed_;
    Arm shown_ = Arm::None;
    int loaded_ = 0;
    /** @brief Opens an umbrella when it rains, if it has one with it and nothing else to do with that hand. */
    void shelter(ModelAnimation& animation, float elapsed);
    float opened_ = 0.0f, sky_ = 0.0f;       // How far it is open; and seconds to the next look at the sky.
    bool rains_ = false, covered_ = false;   // Whether it rains on it; and whether its hand holds an umbrella.
    [[nodiscard]] bool hasUmbrella() const;
    float handled_ = 0.0f;   // How far its arms follow the wheel of a car.
    /** @brief Somebody who sits holds his gun out to where he aims: with his back turned to it, or, at a wheel, the one arm. */
    void aimSeated(ModelAnimation& animation, float elapsed);
    void lowerGun();
    const char* overOn_ = "Spine";
    float aimAside_ = 0.0f, aimDown_ = 0.0f;
    float ready_ = 0.0f, reloading_ = 0.0f, flash_ = 0.0f, dead_ = 0.0f, acting_ = 0.0f, speaking_ = 0.0f;
    bool gesturing_ = false, mouthing_ = false, crouched_ = false, standing_ = false, inside_ = false;
    float aisleWide_ = 0.6f, aisleLong_ = 4.0f, turnedIn_ = 0.0f;
    bool seated_ = false, driving_ = false, over_ = false, taken_ = false;
    float halt_ = 0.0f, power_ = 1.0f;
    Vector3 home_;       // Where it stood when the scene began.
    bool out_ = true;    // Whether it is on its way there, or back.
    Vector3 before_;
    // Of its mind.
    EntityHandle foe_;
    float look_ = 0.0f, mood_ = 0.0f, aside_ = 0.0f, dodge_ = 0.0f;
    float round_ = 1.0f;  // To which side one goes round what is in the way.
    int column_ = 0, row_ = 0, side_ = 0, direction_ = 1;
    float along_ = 0.0f, lane_ = 0.0f, pace_ = 1.2f;
    bool crossing_ = false;
    Vector3 threat_;
    Mind calm_ = Mind::Stand;
};

/**
 * @brief Something the player can use when near: a door, a telephone, somebody to talk to.
 *
 * Using it says a signal, which a `Sequence` waits for.
 */
class Usable final : public Component
{
public:
    static void describe(ComponentType<Usable>& type);
    std::string prompt = "Use";
    std::string signal;
    float reach = 2.0f;
    bool once = false;
};

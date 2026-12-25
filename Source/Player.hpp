// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"
#include "Person.hpp"

class Car;
class FollowCamera;
class Game;
class RailCar;

/** @brief What the one who plays does with the figure it is on: walks it, gets it into cars, makes it use what it holds. */
class Player final : public Behaviour
{
public:
    static void describe(ComponentType<Player>& type);
    float walkSpeed = 1.9f;
    float crouchSpeed = 1.3f;
    float runSpeed = 4.3f;

    /** @brief The car it sits in, or null. */
    [[nodiscard]] Car* car() const;
    /** @brief The streetcar or train it rides in, or null. */
    [[nodiscard]] RailCar* ride() const;
    /** @brief What it would do with the Use key now: "Get in", "Talk"; empty for nothing. */
    [[nodiscard]] const std::string& prompt() const { return prompt_; }
    /** @brief How far something has come that takes a moment of holding a button, from 0 to 1: a blow wound up, a door forced. Below 0: nothing. */
    [[nodiscard]] float bar() const { return bar_; }
    /** @brief Gives it a weapon and rounds for it. */
    void give(Arm arm, int rounds);
    [[nodiscard]] bool has(Arm arm) const { return owned_[static_cast<int>(arm)]; }
    /** @brief Takes away all it carries but its fists. */
    void disarm();
    void getIn(Car& car);
    /** @brief Goes to the nearer door of a car, opens it and gets in. */
    void walkTo(Car& car);
    /** @brief Whether it stands on its own feet: in no car and on no train. */
    [[nodiscard]] bool isOnFoot() const { return car() == nullptr && ride() == nullptr; }
    /** @brief Out of the car and beside it, at once: for the story, and for the law. */
    void getOut();
    /** @brief Somebody has it out of the car by the collar, at the door he stands at: 0 the left one, 1 the right one. @return Whether he has got hold of it. */
    bool isHadOut(Person& by, int side);
    /** @brief Opens the door and gets out by it. */
    void stepOut();
    /** @brief Steps into a streetcar or a car of the elevated, at the place inside that is nearest to where it stands. */
    void board(RailCar& car);

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    void use(Person& person);
    /** @brief What there is of the way to a car's door and through it. @return Whether it is on such a way. */
    bool gettingIn(Person& person, float elapsed);
    /** @brief What there is of the way through a door: up to it as it opens, the dark, and in. @return Whether it is on such a way. */
    bool goingIn(Person& person, float elapsed);
    /** @brief Lets go of whatever door it was in, shut, and of the dark. */
    void leaveDoor();
    /** @brief A room lies deep under its house: neither the sky nor the sun is seen there, lamps burn at noon, and the town is heard through a wall. */
    void lightRoom();
    std::optional<Studio::SceneEnvironment> outside_;  // The light of the street, while it is in a room.
    float townHeard_ = 0.5f;                           // How loud the town was there.
    EntityHandle entering_;      // The door it goes through; and the one it has come out of, which falls shut behind it.
    EntityHandle behind_;
    float doorFor_ = 0.0f;       // Seconds since it took hold of the first; since it came out of the second.
    EntityHandle boarding_;      // The car it is on its way into.
    int boardSide_ = 0;          // By which of its doors.
    /** @brief Has whoever sits at the wheel out of the car, and those beside him after him. @return Whether that still goes on. */
    bool pullsOut(Person& person, Car& from);
    EntityHandle pulled_;        // Whom it has by the collar.
    Vector3 pulledTo_;
    float boardFor_ = 0.0f;      // Seconds since it set out.
    std::optional<Vector3> thrown_;  // Where it is thrown, when it does not leave the car of its own will.
    float leaving_ = 0.0f;       // Seconds until it stands beside the car it gets out of.
    /** @brief What it holds: another weapon, a fresh magazine, away with it; and the shot. @param seated In a car or on a train. */
    void arms(Person& person, Game* game, const FollowCamera* camera, float elapsed, bool seated);
    EntityHandle car_, ride_;
    std::string prompt_;
    bool owned_[6] = {true, true, false, false, false, false};
    bool walks_ = false;         // Caps Lock: walking until it is pressed again.
    Arm hidden_ = Arm::Fists;    // What was put away with H, to be drawn again.
    float hold_ = 0.0f;
    float wind_ = 0.0f, pick_ = 0.0f, bar_ = -1.0f;  // Seconds a blow has been wound up; seconds a door has been worked at; and what of the two is shown.
    bool winding_ = false;
};

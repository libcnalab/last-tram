// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"
#include "Person.hpp"

class Car;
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
    /** @brief Gives it a weapon and rounds for it. */
    void give(Arm arm, int rounds);
    [[nodiscard]] bool has(Arm arm) const { return owned_[static_cast<int>(arm)]; }
    void getIn(Car& car);
    /** @brief Whether it stands on its own feet: in no car and on no train. */
    [[nodiscard]] bool isOnFoot() const { return car() == nullptr && ride() == nullptr; }
    void getOut();
    /** @brief Steps into a streetcar or a car of the elevated, at the place inside that is nearest to where it stands. */
    void board(RailCar& car);

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    void use(Person& person);
    EntityHandle car_, ride_;
    std::string prompt_;
    bool owned_[6] = {true, true, false, false, false, false};
    bool walks_ = false;         // Caps Lock: walking until it is pressed again.
    Arm hidden_ = Arm::Fists;    // What was put away with H, to be drawn again.
    float hold_ = 0.0f;
};

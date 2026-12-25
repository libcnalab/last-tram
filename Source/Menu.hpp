// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"
#include "Loading.hpp"

/**
 * @brief The first thing one sees: a new game, the chapters one has reached, the town without a story, the cars one
 *        has driven, the settings, and who made it.
 */
class Menu final : public Behaviour
{
public:
    static void describe(ComponentType<Menu>& type);

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;
    void onUi(const UiEvent& event) override;

private:
    void open(const char* page);
    void showCar(int index);
    /** @brief Writes which car a free ride begins with; `step` goes on to the next that one has driven. */
    void chooseRideCar(int step);
    /** @brief Writes how full the streets of a free ride are to be; `which` of them goes on to the next amount. */
    void chooseRideCrowd(const char* which);
    void chooseRideWeather(bool next);
    /** @brief Writes who plays; `step` goes on to the next of the three, each of whom has a game of their own. */
    void choosePlayer(int step);
    /** @brief Writes what the picture is set to; `which` of its settings goes on to the next. "Detail" sets all of them at once. */
    void choosePicture(const char* which);
    /** @brief Writes on the page of keys which key does what, and which line waits for one. */
    void showKeys();
    Loading loading_;
    bool pad_ = false;     // The page of keys shows the gamepad's.
    int asking_ = -1;      // The line of that page that waits for a key, or none.
    bool asked_ = false;   // It was chosen in this frame: the key that chose it does not count.
    std::string page_ = "Main";
    int car_ = 0;
    float turn_ = 0.0f;
    EntityHandle shown_;
};

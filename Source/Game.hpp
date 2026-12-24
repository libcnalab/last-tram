// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"
#include "Person.hpp"

class Car;
class Player;

/**
 * @brief What holds a scene of the game together: the law and who is wanted by it, what the player is told on the
 *        window, the menus over the game, and the lines that the story's `Sequence` knows besides its own.
 *
 * It sits on the entity that holds the interface, so that it hears its buttons.
 */
class Game final : public Behaviour
{
public:
    static void describe(ComponentType<Game>& type);
    std::string time = "day";  ///< day, overcast, dusk or night.
    std::string title;         ///< Of the mission, shown when it begins.
    std::string next;          ///< The scene that follows when it is done.
    bool freeRide = false;
    bool map = true;           ///< Whether there is a map of where this scene is.
    std::string scene;         ///< Its own path, to come back to when it is tried again.
    std::string startAt;       ///< A label of the story to begin at, for trying a part of it alone.

    [[nodiscard]] int wanted() const { return wanted_; }
    /** @brief Something the police mind, if they are near: 1 a fine, 2 an arrest, 3 they shoot. */
    void crime(int level, const Vector3& where, const char* what);
    void spark(const Vector3& at, const Vector3& normal, bool flesh);
    void shotFired(const Vector3& from, Entity& by);
    void died(Person& who);
    void crashed(float lost);
    /** @brief Whether the keys move the player: not in a scene of the story, a menu, or when all is over. */
    [[nodiscard]] bool playerActs() const { return !held_ && !paused_ && !over_ && !mapOpen_; }
    [[nodiscard]] bool isDark() const { return time == "night" || time == "dusk"; }
    [[nodiscard]] Player* player() const;
    /** @brief The player's figure, or the car it sits in. */
    [[nodiscard]] Entity* playerBody() const;
    /** @brief A line at the top of the window, for a few seconds. */
    void note(std::string text, float seconds = 4.0f) { note_ = std::move(text); noteLeft_ = seconds; }
    /** @brief What the story asks for now. */
    [[nodiscard]] const std::string& goal() const { return goal_; }
    void fail(const std::string& why);
    /** @brief The road of the country, as the cars there follow it. */
    [[nodiscard]] static std::vector<Vector3> countryRoad();

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;
    void onUi(const UiEvent& event) override;

private:
    void addLines();
    void law(float elapsed);
    void show(float elapsed);
    void pause(bool paused);
    void write(const char* name, const std::string& text) const;
    void enable(const char* name, bool enabled) const;
    [[nodiscard]] Entity* named(const std::string& name) const;
    [[nodiscard]] Vector3 placeOf(const std::string& name) const;
    void checkpoint(const std::string& label);

    int wanted_ = 0;
    float lost_ = 0.0f, look_ = 0.0f, resisting_ = 0.0f, noteLeft_ = 0.0f, titleLeft_ = 0.0f, speeding_ = 0.0f;
    bool seen_ = false, held_ = false, paused_ = false, over_ = false, marked_ = false, mapOpen_ = false;
    std::string reason_, note_, goal_, markName_, race_, typed_;
    bool lawless_ = false;      // A cheat: the police see nothing.
    float counted_ = 0.0f;      // Seconds over which frames were counted, and how many.
    int frames_ = 0;
    void cheat();
    // A race: who runs in it, how many rounds, and how far the player has come.
    std::vector<EntityHandle> racers_, wards_;
    std::vector<Vector3> course_;
    int rounds_ = 0, playerPassed_ = 0, place_ = 0;
    std::size_t playerAt_ = 0;
    Vector3 mark_;
};

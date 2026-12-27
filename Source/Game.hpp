// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"
#include "Loading.hpp"
#include "Person.hpp"

class Car;
class Player;
class Service;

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
    bool extreme = false;      ///< The other free ride: no police, and three things to do that are each paid with a car.
    bool map = true;           ///< Whether there is a map of where this scene is.
    std::string scene;         ///< Its own path, to come back to when it is tried again.
    std::string startAt;       ///< A label of the story to begin at, for trying a part of it alone.
    std::string skipTo;        ///< A scene that Enter or Escape leads to at once: for what is only to be watched, as the intro.
    bool quarterMusic = true;  ///< Whether each ward of the town plays its own tune here; not where the scene has music of its own to keep.

    [[nodiscard]] int wanted() const { return wanted_; }
    /** @brief For how many seconds the police have been after the player. */
    [[nodiscard]] float soughtFor() const { return sought_; }
    /** @brief Whether a race is run on Shore Road: no trains then. */
    [[nodiscard]] bool isRacing() const { return rounds_ > 0; }
    /** @brief Seconds the clock of the trains is before that of the world. */
    [[nodiscard]] double trainsAhead() const { return trainsAhead_; }
    /** @brief Whom one is talking to in the street at the moment, or nobody: the camera shows them both. */
    [[nodiscard]] const Entity* talksWith() const { return chatLeft_ > 0.0f || answerIn_ > 0.0f ? world().find(answerer_) : nullptr; }
    /** @brief Something the police mind, if they are near: 1 a fine, 2 an arrest, 3 they shoot. */
    /** @param heard Whether it is heard, as a shot is: then an officer round the corner knows of it too. What is only
        seen, as a car taken, needs one who is near, looks that way and has nothing between him and it. */
    void crime(int level, const Vector3& where, const char* what, bool heard = false);
    void spark(const Vector3& at, const Vector3& normal, bool flesh);
    void shotFired(const Vector3& from, Entity& by);
    /** @brief Beasts that hear a bang run, and pigeons go up. */
    void frighten(const Vector3& at, float within);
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
    /** @brief What is sold near there to somebody at a wheel, or to somebody on foot: null where nothing is. */
    [[nodiscard]] Service* serviceAt(const Vector3& here, bool atWheel) const;
    /** @brief What that place would sell now, with its price: "Fill the tank   $3". Empty when one needs nothing of it. */
    [[nodiscard]] std::string offer(const Service& service) const;
    void buy(const Service& service);
    /** @brief A car went up there: fire and smoke, and whoever stood near is hurt. @param bounty Dollars for it, in a free ride. */
    void blast(const Vector3& at, Entity* by, const Entity* source, float bounty);
    /** @brief The town's gangsters round that place have been shot at: they are after whoever did it from now on. */
    void rouse(const Vector3& where, Entity& by);
    /** @brief Somebody in the street is spoken to, and answers: a line at the foot of the window. */
    void chat(Person& who, const Person& to);
    /** @brief Whether whoever has answered waits to be asked something: the number keys are for that then. */
    [[nodiscard]] bool isAsking() const { return askLeft_ > 0.0f; }
    /** @brief One asks the way: one of `Talk::kAsk`. The answer puts an arrow to it, unless the story has one up. */
    void ask(int question);
    /** @brief The owner of a car calls out: one of `Talk::kOwner`. */
    void cry(Person& who, int line);
    /** @brief The road of the country, as the cars there follow it. */
    [[nodiscard]] static std::vector<Vector3> countryRoad();

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;
    void onUi(const UiEvent& event) override;

private:
    void addLines();
    void law(float elapsed);
    /** @brief On to another scene, with something to read while it is loaded. */
    void leave(const std::string& scene, float fade);
    /** @brief Which ward of the town one is in: says so when one comes into another, and brings its tune up. */
    void quarters(float elapsed);
    void show(float elapsed);
    void pause(bool paused);
    void write(const char* name, const std::string& text) const;
    void enable(const char* name, bool enabled) const;
    [[nodiscard]] Entity* named(const std::string& name) const;
    [[nodiscard]] Vector3 placeOf(const std::string& name) const;
    void checkpoint(const std::string& label);
    void arrested();
    /** @brief The police on foot go back to their beats. */
    void standDown();
    void earn(double dollars, const std::string& why);
    [[nodiscard]] int price(const Service& service, std::string* words) const;

    int wanted_ = 0;
    float sought_ = 0.0f;
    float lost_ = 0.0f, look_ = 0.0f, resisting_ = 0.0f, noteLeft_ = 0.0f, titleLeft_ = 0.0f, speeding_ = 0.0f;
    std::optional<Vector3> shore_;  // Where whoever plays last stood dry on his feet.
    bool seen_ = false, held_ = false, paused_ = false, over_ = false, marked_ = false, mapOpen_ = false;
    std::string reason_, note_, goal_, markName_, race_, typed_;
    bool lawless_ = false;      // A cheat: the police see nothing.
    bool leaving_ = false;      // Whether whoever watches has asked to go on to the scene `skipTo` names.
    int quarter_ = -2;          // The ward one is in: -1 out of town, -2 not looked yet.
    int quarterSeen_ = -2;      // The one last found, which becomes that when it has stayed for a moment.
    float quarterFor_ = 0.0f, quarterShown_ = 0.0f;
    Loading loading_;
    bool inCrossing_ = false;   // Whether one's car is in the middle of a crossing: coming into it is what counts.
    float townLoud_ = -1.0f;    // How loud the scene has the sound of the town: what it comes back to.
    float arresting_ = 0.0f;    // Seconds an officer has stood by somebody who is to be arrested and does not run.
    float fast_ = 0.0f;         // Dollars that fast driving has earned in a free ride, not paid out yet.
    int wasWanted_ = 0, offences_ = 0;  // How many times one has been fined or was to be: the fourth is an arrest.
    std::string chat_;          // What somebody in the street has just said, and for how long it stands there.
    float chatLeft_ = 0.0f;
    bool spoke_ = false;        // Whether somebody has answered since the story began to wait for it.
    std::string answer_, answerSound_;  // What is said back, and its sound, when the one who asked has done.
    float answerIn_ = 0.0f;
    EntityHandle answerer_;
    float askLeft_ = 0.0f;      // Seconds in which one can still ask something, and what has been asked: -1 for nothing.
    int asked_ = -1;
    bool willing_ = false;      // Whether whoever answers will be asked something.
    bool shown_ = false;        // Whether the arrow is to what somebody in the street has shown one.
    /** @brief The arrow to the nearest place of that kind, by the door in the street where it is in a room. */
    void point(int question);
    /** @brief What can be asked, for as long as it can. */
    void asking(float elapsed);
    // A cab in a free ride: somebody who hails it, where they want to go, and what that is worth.
    enum class Fare { None, Hailed, Aboard };
    Fare fare_ = Fare::None;
    EntityHandle rider_, cab_;
    Vector3 fareTo_;
    std::string fareName_, rideGoal_;
    float fareWait_ = 6.0f, fareFar_ = 0.0f, hailed_ = 0.0f;
    // A watch: seconds that are left of a time one was given, what is said when they run out, and whether a fare is in a hurry.
    float clock_ = 0.0f;
    std::string late_;
    bool hurried_ = false;
    /** @brief Of the other free ride: what was done counts, and what is done is paid. */
    void tasks(float elapsed);
    void count(const char* what, double more);
    void taxi(float elapsed);
    /** @brief Puts somebody back on the pavement that is nearest, to walk round the block as before. */
    void settle(Person& one);
    void sound(const std::string& name) const;
    static constexpr int kMapCops = 8, kMapMob = 6;  // How many of each the map has a mark for.
    float counted_ = 0.0f;      // Seconds over which frames were counted, and how many.
    int frames_ = 0;
    void cheat();
    // A race: who runs in it, how many rounds, and how far the player has come.
    std::vector<EntityHandle> racers_, wards_;
    std::vector<Vector3> course_;
    double trainsAhead_ = 0.0;  // Seconds the clock of the trains is before that of the world.
    int rounds_ = 0, playerPassed_ = 0, place_ = 0;
    std::size_t playerAt_ = 0;
    Vector3 mark_;
};

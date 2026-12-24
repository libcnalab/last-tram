// SPDX-License-Identifier: MIT
#include "Game.hpp"

#include <cctype>
#include <cstdio>

#include "Car.hpp"
#include "FollowCamera.hpp"
#include "Player.hpp"
#include "Rail.hpp"
#include "Traffic.hpp"
#include "Country.hpp"

#include <charconv>

CNA_GAMEPLAY_COMPONENT(Game, "LastTram.Game")

namespace
{
    float numberOf(const std::string& word, float otherwise = 0.0f)
    {
        float value = otherwise;
        (void)std::from_chars(word.data(), word.data() + word.size(), value);
        return value;
    }
    template <typename E>
    E pick(const std::string& word, std::initializer_list<std::pair<const char*, E>> names, E otherwise)
    {
        for (const auto& [name, value] : names) { if (word == name) { return value; } }
        return otherwise;
    }
    Arm armOf(const std::string& word) { return pick<Arm>(word, {{"None", Arm::None}, {"Fists", Arm::Fists}, {"Bat", Arm::Bat}, {"Pistol", Arm::Pistol}, {"Shotgun", Arm::Shotgun}, {"Tommy", Arm::Tommy}}, Arm::None); }
    Mind mindOf(const std::string& word) { return pick<Mind>(word, {{"None", Mind::None}, {"Stroll", Mind::Stroll}, {"Stand", Mind::Stand}, {"Guard", Mind::Guard}, {"Attack", Mind::Attack}, {"Follow", Mind::Follow}, {"Flee", Mind::Flee}, {"Cower", Mind::Cower}}, Mind::Stand); }
    Faction factionOf(const std::string& word) { return pick<Faction>(word, {{"Civilian", Faction::Civilian}, {"Police", Faction::Police}, {"Friends", Faction::Friends}, {"Rivals", Faction::Rivals}}, Faction::Civilian); }
}

void Game::describe(ComponentType<Game>& type)
{
    type.field("time", &Game::time).tooltip("day, overcast, dusk or night: whether lamps are lit.");
    type.field("title", &Game::title).tooltip("Of the mission; shown when it begins.");
    type.field("next", &Game::next).tooltip("The scene that follows when the mission is done.");
    type.field("freeRide", &Game::freeRide).label("Free Ride");
    type.field("map", &Game::map).tooltip("Whether there is a map of where this scene is.");
    type.field("scene", &Game::scene).tooltip("The path of this scene, to come back to when it is tried again.");
    type.field("startAt", &Game::startAt).tooltip("A label of the story to begin at: for trying a part of it alone.");
}

Player* Game::player() const { return theOnly<Player>(world()); }

Entity* Game::playerBody() const
{
    Player* one = player();
    if (one == nullptr) { return nullptr; }
    if (Car* car = one->car()) { return &car->entity(); }
    if (RailCar* rail = one->ride()) { return &rail->entity(); }
    return &one->entity();
}

Entity* Game::named(const std::string& name) const
{
    if (name == "Player") { return playerBody(); }
    return world().find(name);
}

Vector3 Game::placeOf(const std::string& name) const
{
    if (const Entity* entity = named(name)) { return entity->transform().worldPosition(); }
    return Roads::placeOf(name);
}

void Game::write(const char* name, const std::string& text) const
{
    if (const Entity* entity = world().find(name)) { if (Text* shown = entity->get<Text>(); shown != nullptr && shown->text != text) { shown->text = text; } }
}

void Game::enable(const char* name, bool enabled) const
{
    if (Entity* entity = world().find(name); entity != nullptr && entity->isEnabled() != enabled) { entity->setEnabled(enabled); }
}

void Game::onStart()
{
    addLines();
    input().holdPointer(true);
    world().setTimeScale(1.0f);
    for (const char* menu : {"PauseMenu", "FailedMenu", "DoneMenu", "HudCross", "MapScreen"}) { enable(menu, false); }
    // Lamps burn from dusk on.
    enable("Lamps", isDark());
    titleLeft_ = title.empty() ? 0.0f : 5.0f;
    write("HudTitle", title);
    Progress& progress = world().progress();
    // Where a mission was left, it goes on.
    Entity* story = world().find("Story");
    Sequence* lines = story != nullptr ? story->get<Sequence>() : nullptr;
    if (!scene.empty()) { progress.set("scene", Studio::JsonValue{scene}); }
    const std::string label = !startAt.empty() ? startAt : progress.text("checkpoint");
    if (lines != nullptr)
    {
        if (!label.empty() && (!startAt.empty() || progress.text("checkpointScene") == progress.text("scene")))
        {
            if (const Entity* at = world().find("At " + label); at != nullptr && player() != nullptr)
            {
                player()->entity().transform().setWorldPosition(at->transform().worldPosition());
                player()->entity().transform().rotation = at->transform().world().rotation;
            }
            lines->run(label);
        }
        else { lines->run(); }
    }
    // A free ride begins with the car one chose in the menu, where the scene has put one to begin with.
    if (Entity* start = world().find("Start"); freeRide && start != nullptr && start->get<Car>() != nullptr)
    {
        const std::string wish = world().settings().text("rideCar");
        for (const Stock::CarModel& model : Stock::kCars)
        {
            if (wish != model.name || start->get<Car>()->model == wish) { continue; }
            if (Entity* made = world().instantiate(AssetRef{Uuid::parse(model.prefabs[0])}))
            {
                made->transform().position = start->transform().worldPosition() + Vector3{0.0f, 0.15f, 0.0f};
                made->transform().rotation = start->transform().world().rotation;
                world().destroy(*start);
            }
            break;
        }
    }
    if (Player* one = player())
    {
        for (const Arm arm : {Arm::Pistol, Arm::Shotgun, Arm::Tommy})
        {
            const std::string key = "arm" + std::to_string(static_cast<int>(arm));
            if (progress.has(key)) { one->give(arm, progress.integer(key)); }
        }
    }
}

void Game::checkpoint(const std::string& label)
{
    Progress& progress = world().progress();
    progress.set("checkpoint", Studio::JsonValue{label});
    progress.set("checkpointScene", Studio::JsonValue{progress.text("scene")});
    if (const Player* one = player())
    {
        const Person* person = one->entity().get<Person>();
        for (const Arm arm : {Arm::Pistol, Arm::Shotgun, Arm::Tommy})
        {
            const std::string key = "arm" + std::to_string(static_cast<int>(arm));
            if (one->has(arm)) { progress.set(key, Studio::JsonValue{static_cast<double>(person != nullptr ? person->spare : 0)}); } else { progress.remove(key); }
        }
    }
    if (const std::string why = progress.save(); !why.empty()) { log("The game was not saved: " + why); }
}

void Game::fail(const std::string& why)
{
    if (over_) { return; }
    over_ = true;
    write("FailedWhy", why);
    enable("FailedMenu", true);
    input().holdPointer(false);
    if (const Entity* menu = world().find("Retry")) { world().ui().focus(const_cast<Entity*>(menu)); }
    playSound(entity(), "FailedSound");
}

void Game::pause(bool paused)
{
    if (over_) { return; }
    paused_ = paused;
    enable("PauseMenu", paused);
    world().setTimeScale(paused ? 0.0f : 1.0f);
    input().holdPointer(!paused);
    if (paused) { if (Entity* first = world().find("Resume")) { world().ui().focus(first); } }
}

void Game::onUi(const UiEvent& event)
{
    if (event.kind != UiEvent::Kind::Clicked) { return; }
    const std::string& name = event.element.name();
    Progress& progress = world().progress();
    if (name == "Resume") { pause(false); }
    else if (name == "Retry" || name == "Restart")
    {
        world().setTimeScale(1.0f);
        world().loadScene(progress.text("scene", "Scenes/FreeRide.cnascene"), 0.4f);
    }
    else if (name == "Leave" || name == "LeaveFailed") { world().setTimeScale(1.0f); world().loadScene("Scenes/Menu.cnascene", 0.4f); }
    else if (name == "Onward") { world().loadScene(next.empty() ? std::string{"Scenes/Menu.cnascene"} : next, 0.6f); }
}

void Game::cheat()
{
    // What is typed while one plays, letter by letter, as in the games of that time.
    const std::string key = input().pressedKey();
    if (key.size() != 1 || std::isalpha(static_cast<unsigned char>(key[0])) == 0) { return; }
    typed_ += static_cast<char>(std::toupper(static_cast<unsigned char>(key[0])));
    if (typed_.size() > 24) { typed_.erase(0, typed_.size() - 24); }
    const auto ends = [this](const char* word) { const std::string_view all{typed_}, with{word}; return all.size() >= with.size() && all.substr(all.size() - with.size()) == with; };
    Player* one = player();
    Person* person = one != nullptr ? one->entity().get<Person>() : nullptr;
    if (person == nullptr) { return; }
    Progress& progress = world().progress();
    if (ends("TYPEWRITER")) { one->give(Arm::Pistol, 70); one->give(Arm::Shotgun, 40); one->give(Arm::Tommy, 300); note("Cheat: every weapon, and rounds for them."); }
    else if (ends("IRONSIDES")) { person->unhurt = !person->unhurt; note(person->unhurt ? "Cheat: nothing harms you." : "Cheat off: you can be hurt again."); }
    else if (ends("DOCTOR")) { person->health = 100.0f; note("Cheat: as good as new."); }
    else if (ends("BANKROLL")) { progress.set("money", Studio::JsonValue{progress.number("money") + 1000.0}); note("Cheat: a thousand dollars."); }
    else if (ends("QUIETNIGHT")) { lawless_ = !lawless_; wanted_ = 0; note(lawless_ ? "Cheat: the police see nothing." : "Cheat off: the police see you again."); }
    else if (ends("LASTSTOP")) { world().settings().set("chapter", Studio::JsonValue{6.0}); (void)world().settings().save(); note("Cheat: every chapter is open."); }
    else if (ends("SUNDAYDRIVE") && one->isOnFoot())
    {
        for (const Stock::CarModel& model : Stock::kCars)
        {
            if (std::string_view{model.name} != "Brannock") { continue; }
            if (Entity* made = world().instantiate(AssetRef{Uuid::parse(model.prefabs[0])}))
            {
                const float heading = person->heading();
                made->transform().position = person->transform().worldPosition() + aheadOf(heading) * 5.0f + Vector3{0.0f, 0.4f, 0.0f};
                made->transform().rotation = pointed(aheadOf(heading + kPi * 0.5f));
                note("Cheat: the Brannock Special, for a Sunday drive.");
            }
        }
    }
    else { return; }
    typed_.clear();
}

void Game::crime(int level, const Vector3& where, const char* what)
{
    if (lawless_) { return; }
    if (level <= wanted_) { if (level == wanted_) { lost_ = 0.0f; } return; }
    // Only what the police see or hear.
    bool near = false;
    world().each<Person>([&](const Person& one) { near = near || (one.faction == Faction::Police && !one.isDead() && length(one.transform().worldPosition() - where) < (level >= 2 ? 70.0f : 45.0f)); });
    if (!near) { return; }
    wanted_ = level;
    reason_ = what;
    lost_ = 0.0f;
    resisting_ = 0.0f;
    note(level == 1 ? std::string{"The police want a word: "} + what + ". Stop for them." : level == 2 ? std::string{"The police are after you: "} + what + "." : "The police shoot on sight.", 5.0f);
    playSound(entity(), "WhistleSound");
}

void Game::crashed(float lost)
{
    if (const Entity* body = playerBody()) { crime(1, body->transform().worldPosition(), "reckless driving"); }
    if (FollowCamera* camera = theOnly<FollowCamera>(world())) { camera->shake(std::min(lost * 0.25f, 2.5f)); }
}

void Game::shotFired(const Vector3& from, Entity& by)
{
    world().each<Person>([&](Person& one) { one.hear(from, &by); });
    if (const Person* who = by.get<Person>(); who != nullptr && who->faction == Faction::Player) { crime(2, from, "gunfire"); }
}

void Game::died(Person& who)
{
    if (who.faction == Faction::Player) { fail("You did not live to tell it."); return; }
    Sequence::signal(world(), "dead " + who.entity().name());
}

void Game::spark(const Vector3& at, const Vector3& normal, bool flesh)
{
    Entity& made = world().createEntity("Spark");
    made.transform().position = at + normal * 0.03f;
    const Vector3 axis = cross({0.0f, 1.0f, 0.0f}, normal);
    if (length(axis) > 1.0e-4f) { made.transform().rotation = axisAngle(axis, std::acos(std::clamp(normal.y, -1.0f, 1.0f))); }
    ParticleEmitter& emitter = made.add<ParticleEmitter>();
    emitter.rate = 0.0f;
    emitter.burst = flesh ? 7 : 9;
    emitter.duration = 0.05f;
    emitter.removeWhenDone = true;
    emitter.lifetime = flesh ? 0.4f : 0.28f;
    emitter.speed = flesh ? 1.6f : 3.4f;
    emitter.angle = 55.0f;
    emitter.gravityScale = 0.6f;
    emitter.startSize = flesh ? 0.07f : 0.045f;
    emitter.endSize = 0.01f;
    emitter.startColor = flesh ? Color{120, 12, 10, 230} : Color{255, 220, 150, 255};
    emitter.endColor = flesh ? Color{70, 6, 6, 0} : Color{160, 150, 140, 0};
    emitter.additive = !flesh;
}

void Game::law(float elapsed)
{
    Entity* body = playerBody();
    Player* one = player();
    if (body == nullptr || one == nullptr) { return; }
    const Vector3 here = body->transform().worldPosition();
    Car* car = one->car();
    look_ -= elapsed;
    if (look_ <= 0.0f)
    {
        look_ = 0.5f;
        seen_ = false;
        Person* nearest = nullptr;
        float best = 60.0f;
        world().each<Person>([&](Person& cop) {
            if (cop.faction != Faction::Police || cop.isDead()) { return; }
            const float away = length(cop.transform().worldPosition() - here);
            if (away > 60.0f) { return; }
            const auto wall = raycast(world(), cop.chest(), normalize(here + Vector3{0.0f, 1.0f, 0.0f} - cop.chest()), away, &cop.entity());
            bool clear = !wall || wall->distance > away - 2.5f;
            for (const Entity* at = wall ? wall->entity : nullptr; at != nullptr && !clear; at = at->parent()) { clear = at == body; }
            if (!clear) { return; }
            seen_ = true;
            if (away < best && !cop.isSeated()) { best = away; nearest = &cop; }
            // On foot they come when there is a reason to.
            if (cop.isSeated() || cop.mind == Mind::None) { return; }
            if (wanted_ >= 2 && cop.mind != Mind::Attack) { cop.take(wanted_ >= 3 || one->entity().get<Person>()->arm >= Arm::Pistol ? Arm::Pistol : Arm::Bat); cop.mind = Mind::Guard; }
        });
        // The cars of the police come after whoever is wanted, and their men get out when they have him.
        world().each<Car>([&](Car& patrol) {
            if (patrol.driver != Driver::Police) { return; }
            const float away = flatDistance(patrol.transform().worldPosition(), here);
            patrol.chase(wanted_ > 0 && away < 260.0f ? body : nullptr);
            Person* cop = patrol.atWheel();
            if (cop == nullptr || cop->isDead()) { return; }
            if (away < 60.0f) { seen_ = true; }
            const float slow = car != nullptr ? std::fabs(car->speed()) : one->entity().get<Person>()->speed();
            if (wanted_ > 0 && away < 11.0f && slow < 2.5f && std::fabs(patrol.speed()) < 2.0f)
            {
                patrol.unseat(*cop);
                cop->mind = Mind::Guard;
                cop->follows = EntityRef{one->entity()};
                cop->take(wanted_ >= 3 ? Arm::Pistol : Arm::Bat);
            }
        });
        // A fine is paid to the one who comes to collect it.
        if (wanted_ == 1 && nearest != nullptr)
        {
            const float slow = car != nullptr ? std::fabs(car->speed()) : one->entity().get<Person>()->speed();
            if (nearest->mind != Mind::Follow) { nearest->follows = EntityRef{one->entity()}; nearest->mind = Mind::Follow; }
            if (best < 3.2f && slow < 1.0f)
            {
                Progress& progress = world().progress();
                progress.set("money", Studio::JsonValue{std::max(progress.number("money") - 10.0, 0.0)});
                note("Ten dollars for " + reason_ + ". The officer wishes you a good day.", 5.0f);
                playSound(entity(), "CoinSound");
                wanted_ = 0;
                nearest->mind = Mind::Stroll;
                const Roads::Crossing near = Roads::nearest(nearest->transform().worldPosition());
                nearest->stroll(std::min(near.i, City::kColumns - 1), std::min(near.j, City::kRows - 1), 0, 3.0f, 1);
            }
        }
    }
    if (wanted_ == 0) { lost_ = 0.0f; resisting_ = 0.0f; }
    else
    {
        lost_ = seen_ ? 0.0f : lost_ + elapsed;
        if (lost_ > 12.0f + 9.0f * static_cast<float>(wanted_)) { wanted_ = 0; note("They have lost you."); Sequence::signal(world(), "lost"); }
        // Whoever does not stop for a fine is no longer asked.
        if (wanted_ == 1) { resisting_ += seen_ ? elapsed : 0.0f; if (resisting_ > 22.0f) { wanted_ = 2; reason_ = "not stopping"; note("The police are after you: not stopping."); } }
    }
    if (wanted_ > 0) { Sequence::withdraw(world(), "lost"); }
    // Faster than forty miles an hour in town, where they can see it.
    speeding_ = car != nullptr && std::fabs(car->speed()) > 18.0f && seen_ ? speeding_ + elapsed : 0.0f;
    if (speeding_ > 2.0f) { speeding_ = 0.0f; crime(1, here, "speeding"); }
}

void Game::show(float elapsed)
{
    Player* one = player();
    const Person* person = one != nullptr ? one->entity().get<Person>() : nullptr;
    const Car* car = one != nullptr ? one->car() : nullptr;
    const Progress& progress = world().progress();
    if (const Entity* bar = world().find("HudHealth")) { if (UiProgress* shown = bar->get<UiProgress>()) { shown->value = person != nullptr ? std::max(person->health, 0.0f) : 0.0f; shown->maximum = 100.0f; } }
    write("HudHealthText", person != nullptr ? std::to_string(static_cast<int>(std::ceil(std::max(person->health, 0.0f)))) : "0");
    // The map: where one is and which way one looks, and where the story goes on.
    if (mapOpen_)
    {
        // Two sheets: the plan of the town, and the country north of it for whoever is out there.
        const Entity* body = playerBody();
        const bool out = body != nullptr && body->transform().worldPosition().z < City::kNorth - 25.0f;
        enable("MapPaper", !out);
        enable("MapRegion", out);
        const float west = out ? City::kRegionWest : City::kMapWest, north = out ? City::kRegionNorth : City::kMapNorth, east = out ? City::kRegionEast : City::kMapEast, south = out ? City::kRegionSouth : City::kMapSouth;
        const float wide = out ? City::kRegionWide : City::kMapWide, high = out ? City::kRegionHigh : City::kMapHigh;
        const auto put = [&](const char* name, const Vector3& where, const float* heading) {
            Entity* dot = world().find(name);
            if (dot == nullptr) { return; }
            const float u = (where.x - west) / (east - west) * wide, v = (where.z - north) / (south - north) * high;
            dot->transform().position = {std::clamp(u, 0.0f, wide) - 14.0f, -(std::clamp(v, 0.0f, high) - 14.0f), 0.0f};
            // The arrow points up the sheet, which is north; a heading counts from the south, towards the east.
            if (heading != nullptr) { dot->transform().rotation = axisAngle({0.0f, 0.0f, 1.0f}, *heading - kPi); }
        };
        if (body != nullptr)
        {
            const Vector3 ahead = car != nullptr ? car->ahead() : aheadOf(person != nullptr ? person->heading() : 0.0f);
            const float heading = headingOf(ahead);
            put(out ? "RegionPlayer" : "MapPlayer", body->transform().worldPosition(), &heading);
        }
        enable(out ? "RegionMark" : "MapMark", marked_);
        if (marked_) { put(out ? "RegionMark" : "MapMark", mark_, nullptr); }
    }
    // At the wheel: a dial with a needle, as the car has one, from nought at the lower left round to a hundred.
    enable("HudDial", car != nullptr);
    if (Entity* needle = car != nullptr ? world().find("HudNeedle") : nullptr)
    {
        // A hundred miles are a hundred and sixty-one kilometres: the needle stands the same on either dial.
        const bool metric = world().settings().flag("kmh");
        enable("HudDialMiles", !metric);
        enable("HudDialKm", metric);
        write("HudLimiter", car->isLimited() ? (metric ? "LIMIT 60" : "LIMIT 40") : "");
        const float share = std::clamp(std::fabs(car->speed()) * 2.237f / 100.0f, 0.0f, 1.0f);
        needle->transform().rotation = axisAngle({0.0f, 0.0f, 1.0f}, (120.0f - 240.0f * share) * kPi / 180.0f);
    }
    write("HudSpeed", "");
    // How many pictures a second, for whoever asked in the options, and where the time of one goes.
    if (world().settings().flag("fps"))
    {
        world().setProfiling(true);
        counted_ += world().realElapsed();
        ++frames_;
        if (counted_ >= 0.5f)
        {
            const World::Profile spent = world().takeProfile();
            double own = 0.0;
            for (const auto& [type, cost] : spent.behaviours) { own += cost.seconds; }
            const auto each = [this](double seconds) { char text[16]; std::snprintf(text, sizeof text, "%.1f", seconds * 1000.0 / frames_); return std::string{text}; };
            write("HudFps", std::to_string(static_cast<int>(std::lround(frames_ / counted_))) + " FPS   " + each(counted_) + " ms a picture:  game " + each(own) + "  physics " + each(spent.physics) + "  moves " + each(spent.effects));
            counted_ = 0.0f;
            frames_ = 0;
        }
    }
    else if (frames_ != -1) { write("HudFps", ""); world().setProfiling(false); frames_ = -1; }
    // Who does not want to read what is said does not have to.
    if (world().settings().flag("subtitlesOff")) { write("Subtitle", ""); }
    write("HudGoal", goal_);
    write("HudMoney", "$ " + std::to_string(static_cast<int>(progress.number("money"))));
    write("HudWanted", rounds_ > 0 ? race_ : wanted_ == 0 ? "" : wanted_ == 1 ? "POLICE  I" : wanted_ == 2 ? "POLICE  II" : "POLICE  III");
    std::string keys = input().keysOf("Use").empty() ? std::string{"U"} : input().keysOf("Use").front();
    if (keys == "MouseRight") { keys = "Right mouse button"; }
    write("HudPrompt", one != nullptr && !one->prompt().empty() && playerActs() ? "[" + keys + "]  " + one->prompt() : "");
    std::string ammo;
    if (person != nullptr && car == nullptr && person->arm >= Arm::Bat)
    {
        const char* names[] = {"", "", "Bat", "Pistol", "Shotgun", "Tommy gun"};
        ammo = names[static_cast<int>(person->arm)];
        if (person->arm >= Arm::Pistol) { ammo += "  " + std::to_string(person->loaded()) + " / " + std::to_string(person->spare); }
    }
    write("HudAmmo", ammo);
    enable("HudCross", person != nullptr && person->isAiming() && playerActs());
    noteLeft_ = std::max(noteLeft_ - elapsed, 0.0f);
    write("HudNote", noteLeft_ > 0.0f ? note_ : "");
    if (titleLeft_ > 0.0f) { titleLeft_ -= elapsed; if (titleLeft_ <= 0.0f) { write("HudTitle", ""); } }
    // The way to where the story goes on.
    if (marked_ && !markName_.empty()) { if (const Entity* at = named(markName_)) { mark_ = at->transform().worldPosition(); } }
    const Entity* body = playerBody();
    const FollowCamera* camera = theOnly<FollowCamera>(world());
    const bool shows = marked_ && body != nullptr && camera != nullptr;
    enable("HudArrow", shows);
    if (shows)
    {
        const Vector3 to = flat(mark_ - body->transform().worldPosition());
        const float away = length(to);
        write("HudDistance", std::to_string(static_cast<int>(std::lround(away))) + " m");
        if (Entity* arrow = world().find("HudArrowTurn")) { arrow->transform().rotation = axisAngle({0.0f, 0.0f, 1.0f}, std::remainder(headingOf(to) - camera->heading(), 2.0f * kPi)); }
    }
    else { write("HudDistance", ""); }
}

std::vector<Vector3> Game::countryRoad()
{
    std::vector<Vector3> road;
    for (const auto& point : Country::kRoad) { road.push_back({point[0], point[1], point[2]}); }
    return road;
}

void Game::onUpdate(float elapsed)
{
    // Those the story has put in one's care.
    for (const EntityHandle& handle : wards_)
    {
        const Entity* entity = world().find(handle);
        const Person* person = entity != nullptr ? entity->get<Person>() : nullptr;
        const Car* car = entity != nullptr ? entity->get<Car>() : nullptr;
        if ((person != nullptr && person->isDead()) || (car != nullptr && car->isWreck())) { fail(person != nullptr ? entity->name() + " is dead." : "The load is lost."); wards_.clear(); break; }
    }
    // A race: how far the player has come along the course, counted as the others count.
    if (rounds_ > 0 && !course_.empty())
    {
        if (const Entity* body = playerBody())
        {
            const Vector3 here = body->transform().worldPosition();
            while (flatDistance(course_[playerAt_], here) < 14.0f) { playerAt_ = (playerAt_ + 1) % course_.size(); ++playerPassed_; }
        }
        const int needed = rounds_ * static_cast<int>(course_.size());
        int ahead = 0, done = 0;
        for (const EntityHandle& handle : racers_)
        {
            const Entity* entity = world().find(handle);
            const Car* car = entity != nullptr ? entity->get<Car>() : nullptr;
            if (car == nullptr) { continue; }
            if (car->passed() > playerPassed_) { ++ahead; }
            if (car->passed() >= needed) { ++done; }
        }
        race_ = "PLACE  " + std::to_string(ahead + 1) + " / " + std::to_string(racers_.size() + 1) + "     ROUND  " + std::to_string(std::min(playerPassed_ / std::max(static_cast<int>(course_.size()), 1) + 1, rounds_)) + " / " + std::to_string(rounds_);
        if (playerPassed_ >= needed)
        {
            place_ = done + 1;
            world().progress().set("place", Studio::JsonValue{static_cast<double>(place_)});
            rounds_ = 0;
            Sequence::signal(world(), "raced");
        }
    }
    if (!paused_ && !over_ && !held_) { cheat(); }
    if (input().wasPressed("Pause") && !over_) { if (mapOpen_) { mapOpen_ = false; enable("MapScreen", false); world().setTimeScale(1.0f); } else { pause(!paused_); } }
    if (input().wasPressed("Map") && !over_ && !paused_ && !held_)
    {
        if (!map) { note("There is no map of these parts."); }
        else
        {
            mapOpen_ = !mapOpen_;
            enable("MapScreen", mapOpen_);
            world().setTimeScale(mapOpen_ ? 0.0f : 1.0f);
        }
    }
    if (!paused_ && !over_) { law(elapsed); }
    show(world().realElapsed());
    if (held_ && input().wasPressed("Skip")) { world().each<Sequence>([](Sequence& lines) { lines.skip(); }); }
}

void Game::addLines()
{
    World& w = world();
    using Words = std::vector<std::string>;
    const auto now = [&w](const char* name, std::function<void(const Words&)> does) {
        Sequence::addCommand(w, name, [does = std::move(does)](Sequence&, const Words& words, bool, float) { does(words); return true; });
    };
    const auto until = [&w](const char* name, std::function<bool(const Words&)> holds) {
        Sequence::addCommand(w, name, [holds = std::move(holds)](Sequence&, const Words& words, bool, float) { return holds(words); });
    };
    const auto personOf = [this](const std::string& name) -> Person* { const Entity* entity = named(name == "Player" && player() != nullptr ? player()->entity().name() : name); return entity != nullptr ? entity->get<Person>() : nullptr; };
    const auto carOf = [this](const std::string& name) -> Car* { const Entity* entity = world().find(name); return entity != nullptr ? entity->get<Car>() : nullptr; };

    // The country, its road, and what is done on it.
    now("road", [this, carOf](const Words& words) {
        // road Car [metres a second] [once]
        Car* car = words.empty() ? nullptr : carOf(words[0]);
        if (car == nullptr) { return; }
        if (words.size() > 1) { car->cruise = numberOf(words[1], 14.0f); }
        car->follow(countryRoad(), !(words.size() > 2 && words[2] == "once"));
    });
    now("race", [this, carOf](const Words& words) {
        // race Rounds Car...
        if (words.empty()) { return; }
        rounds_ = static_cast<int>(numberOf(words[0], 1.0f));
        course_ = countryRoad();
        racers_.clear();
        playerPassed_ = 0;
        Sequence::withdraw(world(), "raced");
        const Entity* body = playerBody();
        float best = 1.0e9f;
        for (std::size_t i = 0; i < course_.size() && body != nullptr; ++i) { if (const float away = flatDistance(course_[i], body->transform().worldPosition()); away < best) { best = away; playerAt_ = (i + 1) % course_.size(); } }
        for (std::size_t i = 1; i < words.size(); ++i) { if (Car* car = carOf(words[i])) { car->follow(course_, true); racers_.push_back(car->entity().handle()); } }
    });
    now("train", [this](const Words& words) {
        // train Line Place [metres before]: the train of that line is soon at the stop nearest to the place.
        if (words.size() < 2) { return; }
        const Vector3 where = placeOf(words[1]);
        world().each<RailCar>([&](RailCar& one) { if (one.line == words[0] && one.follows.get() == nullptr) { one.callTo(where, words.size() > 2 ? numberOf(words[2], 120.0f) : 120.0f); } });
    });
    now("board", [this](const Words& words) {
        // board Line: whoever plays is in the nearest car of that line at once, wherever it is.
        Player* one = player();
        RailCar* nearest = nullptr;
        float best = 1.0e9f;
        if (one == nullptr || words.empty()) { return; }
        world().each<RailCar>([&](RailCar& car) { if (const float away = flatDistance(car.transform().worldPosition(), one->transform().worldPosition()); car.line == words[0] && away < best) { best = away; nearest = &car; } });
        if (nearest != nullptr) { one->board(*nearest); }
    });
    now("guard", [this](const Words& words) { for (const std::string& name : words) { if (const Entity* entity = world().find(name)) { wards_.push_back(entity->handle()); } } });
    now("unguard", [this](const Words&) { wards_.clear(); });
    until("aboard", [this](const Words&) { const Player* one = player(); return one == nullptr || one->ride() != nullptr; });
    until("alight", [this](const Words&) { const Player* one = player(); return one == nullptr || one->isOnFoot(); });
    now("ride", [this, personOf](const Words& words) {
        // Whoever is named gets on the train the player is on, or off it beside him.
        Person* one = words.empty() ? nullptr : personOf(words[0]);
        const Player* lead = player();
        if (one == nullptr || lead == nullptr) { return; }
        if (RailCar* train = lead->ride()) { Entity* seat = childOf(train->entity(), "Seat2"); if (seat == nullptr) { seat = childOf(train->entity(), "Seat"); } if (seat != nullptr) { one->sitIn(*seat, false, true); } }
        else if (one->isSeated()) { one->standUp(lead->entity().transform().worldPosition() + Vector3{0.8f, 0.0f, 0.6f}, 0.0f); }
    });
    // What the player is told.
    now("goal", [this](const Words& words) { goal_ = words.empty() ? std::string{} : words[0]; if (!goal_.empty()) { playSound(entity(), "GoalSound"); } });
    now("title", [this](const Words& words) { if (!words.empty()) { write("HudTitle", words[0]); titleLeft_ = 5.0f; } });
    now("note", [this](const Words& words) { if (!words.empty()) { note(words[0], words.size() > 1 ? numberOf(words[1], 4.0f) : 4.0f); } });
    now("mark", [this](const Words& words) {
        marked_ = !words.empty();
        if (!marked_) { return; }
        markName_ = named(words[0]) != nullptr ? words[0] : std::string{};
        mark_ = placeOf(words[0]);
    });
    now("unmark", [this](const Words&) { marked_ = false; });
    // Scenes of the story: the player only watches.
    now("hold", [this](const Words&) { held_ = true; enable("HudBars", true); });
    now("free", [this](const Words&) { held_ = false; enable("HudBars", false); });
    // Waiting for what the player does.
    until("near", [this](const Words& words) { return words.size() < 2 || flatDistance(placeOf(words[0]), placeOf(words[1])) < (words.size() > 2 ? numberOf(words[2], 5.0f) : 5.0f); });
    until("incar", [this, carOf](const Words& words) { const Player* one = player(); return one == nullptr || (one->car() != nullptr && (words.empty() || one->car() == carOf(words[0]))); });
    until("onfoot", [this](const Words&) { const Player* one = player(); return one == nullptr || one->car() == nullptr; });
    until("dead", [this, personOf](const Words& words) {
        for (const std::string& name : words)
        {
            if (name == "Rivals")
            {
                bool any = false;
                world().each<Person>([&](const Person& one) { any = any || (one.faction == Faction::Rivals && !one.isDead()); });
                if (any) { return false; }
                continue;
            }
            const Person* one = personOf(name);
            if (one != nullptr && !one->isDead()) { return false; }
        }
        return true;
    });
    until("lose", [this](const Words&) { return wanted_ == 0; });
    until("arrived", [carOf](const Words& words) { const Car* car = words.empty() ? nullptr : carOf(words[0]); return car == nullptr || car->hasArrived(); });
    // What is done to those in the scene.
    now("give", [this](const Words& words) { if (Player* one = player(); one != nullptr && !words.empty()) { one->give(armOf(words[0]), words.size() > 1 ? static_cast<int>(numberOf(words[1])) : 0); } });
    now("kill", [personOf](const Words& words) { for (const std::string& name : words) { if (Person* one = personOf(name)) { one->hurt(100000.0f, nullptr, one->transform().worldPosition() + Vector3{0.0f, 0.0f, 1.0f}); } } });
    now("heal", [personOf](const Words& words) { if (Person* one = personOf(words.empty() ? std::string{"Player"} : words[0])) { one->health = 100.0f; } });
    now("pay", [this](const Words& words) {
        Progress& progress = world().progress();
        progress.set("money", Studio::JsonValue{progress.number("money") + static_cast<double>(words.empty() ? 0.0f : numberOf(words[0]))});
        playSound(entity(), "CoinSound");
    });
    now("mind", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->become(mindOf(words[1])); } });
    now("arm", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->take(armOf(words[1])); } });
    now("side", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->faction = factionOf(words[1]); } });
    now("talk", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->speak(numberOf(words[1], 3.0f)); } });
    now("idle", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->idle = words[1]; } });
    now("follow", [this, personOf](const Words& words) {
        Person* one = words.size() > 1 ? personOf(words[0]) : nullptr;
        const Entity* leader = one != nullptr ? (words[1] == "Player" && player() != nullptr ? &player()->entity() : world().find(words[1])) : nullptr;
        if (leader != nullptr) { one->follows = EntityRef{const_cast<Entity&>(*leader)}; one->follows.bind(&world()); one->mind = Mind::Follow; }
    });
    now("seat", [this, personOf, carOf](const Words& words) {
        Person* one = words.size() > 1 ? personOf(words[0]) : nullptr;
        Car* car = one != nullptr ? carOf(words[1]) : nullptr;
        if (car == nullptr) { return; }
        const int place = words.size() > 2 && words[2] == "wheel" ? 0 : words.size() > 2 && words[2] == "back" ? 2 : 1;
        if (one->faction == Faction::Player && place == 0 && player() != nullptr) { player()->getIn(*car); }
        else { car->seat(*one, place); }
    });
    now("unseat", [this, personOf](const Words& words) {
        Person* one = words.empty() ? nullptr : personOf(words[0]);
        if (one == nullptr || !one->isSeated()) { return; }
        if (one->faction == Faction::Player && player() != nullptr) { player()->getOut(); return; }
        for (Entity* at = one->entity().parent(); at != nullptr; at = at->parent()) { if (Car* car = at->get<Car>()) { car->unseat(*one); return; } }
    });
    now("drive", [this, carOf](const Words& words) { if (Car* car = words.size() > 1 ? carOf(words[0]) : nullptr) { car->driveTo(placeOf(words[1])); if (words.size() > 2) { car->cruise = numberOf(words[2], 10.0f); } } });
    now("chase", [this, carOf](const Words& words) { if (Car* car = words.empty() ? nullptr : carOf(words[0])) { car->driver = Driver::Chase; car->chase(words.size() > 1 ? named(words[1]) : nullptr); } });
    now("patrol", [carOf](const Words& words) { if (Car* car = words.empty() ? nullptr : carOf(words[0])) { car->driver = Driver::Police; } });
    now("town", [carOf](const Words& words) { if (Car* car = words.empty() ? nullptr : carOf(words[0])) { car->driver = Driver::Traffic; } });
    now("put", [this](const Words& words) {
        Entity* one = words.size() > 1 ? named(words[0]) : nullptr;
        const Entity* at = one != nullptr ? world().find(words[1]) : nullptr;
        if (at == nullptr) { return; }
        one->transform().setWorldPosition(at->transform().worldPosition());
        one->transform().rotation = at->transform().world().rotation;
        if (RigidBody* body = one->get<RigidBody>()) { body->velocity = {}; body->angularVelocity = {}; }
    });
    now("spawn", [this](const Words& words) {
        // spawn Figure at Marker as Name [Mind] [Arm] [Side]
        if (words.size() < 5) { return; }
        const Entity* at = world().find(words[2]);
        for (const Stock::Figure& figure : Stock::kPeople)
        {
            if (words[0] != figure.name || at == nullptr) { continue; }
            Entity* made = world().instantiate(AssetRef{Uuid::parse(figure.prefab)});
            if (made == nullptr) { return; }
            made->setName(words[4]);
            made->transform().position = at->transform().worldPosition();
            made->transform().rotation = at->transform().world().rotation;
            if (Person* one = made->get<Person>())
            {
                one->keep = true;
                one->mind = words.size() > 5 ? mindOf(words[5]) : Mind::Stand;
                one->arm = words.size() > 6 ? armOf(words[6]) : Arm::None;
                one->faction = words.size() > 7 ? factionOf(words[7]) : Faction::Civilian;
            }
        }
    });
    now("wanted", [this](const Words& words) { wanted_ = words.empty() ? 0 : static_cast<int>(numberOf(words[0])); lost_ = 0.0f; reason_ = "what you did"; });
    now("traffic", [this](const Words& words) {
        if (Traffic* town = theOnly<Traffic>(world()); town != nullptr && !words.empty()) { town->cars = static_cast<int>(numberOf(words[0])); if (words.size() > 1) { town->walkers = static_cast<int>(numberOf(words[1])); } }
    });
    now("checkpoint", [this](const Words& words) { if (!words.empty()) { checkpoint(words[0]); note("Saved.", 2.0f); } });
    now("fail", [this](const Words& words) { fail(words.empty() ? std::string{"It went wrong."} : words[0]); });
    now("done", [this](const Words& words) {
        Progress& progress = world().progress();
        if (!next.empty()) { progress.set("scene", Studio::JsonValue{next}); }
        progress.remove("checkpoint");
        progress.set("chapter", Studio::JsonValue{std::max(progress.number("chapter"), static_cast<double>(words.empty() ? 0.0f : numberOf(words[0])))});
        (void)progress.save();
        if (Progress& settings = world().settings(); settings.number("chapter") < progress.number("chapter")) { settings.set("chapter", Studio::JsonValue{progress.number("chapter")}); (void)settings.save(); }
        over_ = true;
        enable("DoneMenu", true);
        input().holdPointer(false);
        if (Entity* onward = world().find("Onward")) { world().ui().focus(onward); }
        playSound(entity(), "GoalSound");
    });
}

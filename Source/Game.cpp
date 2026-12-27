// SPDX-License-Identifier: MIT
#include "Game.hpp"

#include "Keys.hpp"

#include <cctype>
#include <chrono>
#include <cstdio>

#include "Animal.hpp"
#include "Car.hpp"
#include "FollowCamera.hpp"
#include "Player.hpp"
#include "Rail.hpp"
#include "Service.hpp"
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
    Mind mindOf(const std::string& word) { return pick<Mind>(word, {{"None", Mind::None}, {"Stroll", Mind::Stroll}, {"Stand", Mind::Stand}, {"Guard", Mind::Guard}, {"Attack", Mind::Attack}, {"Follow", Mind::Follow}, {"Flee", Mind::Flee}, {"Cower", Mind::Cower}, {"Pace", Mind::Pace}}, Mind::Stand); }
    Faction factionOf(const std::string& word) { return pick<Faction>(word, {{"Civilian", Faction::Civilian}, {"Police", Faction::Police}, {"Friends", Faction::Friends}, {"Rivals", Faction::Rivals}, {"Mob", Faction::Mob}}, Faction::Civilian); }
}

void Game::describe(ComponentType<Game>& type)
{
    type.field("time", &Game::time).tooltip("day, overcast, dusk or night: whether lamps are lit.");
    type.field("title", &Game::title).tooltip("Of the mission; shown when it begins.");
    type.field("next", &Game::next).tooltip("The scene that follows when the mission is done.");
    type.field("freeRide", &Game::freeRide).label("Free Ride");
    type.field("extreme", &Game::extreme).tooltip("The other free ride: no police, and three things to do that are each paid with a car.");
    type.field("map", &Game::map).tooltip("Whether there is a map of where this scene is.");
    type.field("scene", &Game::scene).tooltip("The path of this scene, to come back to when it is tried again.");
    type.field("startAt", &Game::startAt).tooltip("A label of the story to begin at: for trying a part of it alone.");
    type.field("skipTo", &Game::skipTo).tooltip("A scene that Enter or Escape leads to at once: for what is only to be watched.");
    type.field("quarterMusic", &Game::quarterMusic).label("Quarter Music").tooltip("Whether each ward of the town plays its own tune here.");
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
    enable("Street Lamps", isDark());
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
    // What the picture costs is the player's to say, in the options: how far one sees, how far shadows are thrown,
    // how many lamps light one surface. Nothing is drawn beyond where the haze has taken everything anyway.
    {
        Progress& asked = world().settings();
        // The host draws the scene as large as the window unless it is told otherwise: whoever has never chosen gets what the card can do.
        beginLow(asked);
        if (!asked.has("renderScale")) { asked.set("renderScale", Studio::JsonValue{kInPage ? 0.8 : 0.0}); }
        const float view = std::clamp(static_cast<float>(asked.number("view", 0.5)), 0.0f, 1.0f);
        const int shadows = std::clamp(static_cast<int>(asked.number("shadows", 1.0)), 0, 2), lamps = std::clamp(static_cast<int>(asked.number("lamps", 2.0)), 1, 3);
        Studio::SceneEnvironment air = world().environment();
        if (air.fogEnabled)
        {
            const float far = air.fogEnd * (0.3f + 0.7f * view);
            air.fogStart = std::min(air.fogStart, far * 0.45f);
            air.fogEnd = far;
            world().each<Camera>([far](Camera& camera) { camera.farPlane = std::min(camera.farPlane, far + 20.0f); });
        }
        air.shadowDistance = shadows == 0 ? -1.0f : shadows == 1 ? std::min(air.shadowDistance > 0.0f ? air.shadowDistance : 30.0f, 30.0f) : air.shadowDistance;
        air.lightsPerSurface = std::min<std::int64_t>(air.lightsPerSurface, lamps);
        world().setEnvironment(air);
    }
    if (Traffic* town = theOnly<Traffic>(world()); freeRide && town != nullptr)
    {
        const Progress& asked = world().settings();
        const auto level = [&asked](const char* key, int usual) { return std::clamp(static_cast<int>(asked.number(key, usual)), 0, 3); };
        constexpr int kCars[] = {0, 7, 14, 21}, kWalkers[] = {0, 12, 26, 40};
        constexpr float kPolice[] = {0.0f, 0.04f, 0.07f, 0.12f}, kMob[] = {0.0f, 0.04f, 0.08f, 0.16f};
        town->cars = kCars[level("rideCars", 2)];
        town->walkers = kWalkers[level("rideWalkers", 2)];
        town->police = extreme ? 0.0f : kPolice[level("ridePolice", 2)];
        town->gang = extreme ? kMob[3] : kMob[level("rideMob", 1)];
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
    enable("PauseKeys", paused);
    enable("HudTitle", !paused);  // Which would stand behind them.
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
        leave(progress.text("scene", "Scenes/FreeRide.cnascene"), 0.4f);
    }
    else if (name == "Leave" || name == "LeaveFailed") { world().setTimeScale(1.0f); leave("Scenes/Menu.cnascene", 0.4f); }
    else if (name == "Onward") { leave(next.empty() ? std::string{"Scenes/Menu.cnascene"} : next, 0.6f); }
}

void Game::cheat()
{
    // What is typed while one plays, letter by letter, as in the games of that time.
    const std::string key = input().pressedKey();
    if (key.size() != 1 || std::isalpha(static_cast<unsigned char>(key[0])) == 0) { return; }
    typed_ += static_cast<char>(std::toupper(static_cast<unsigned char>(key[0])));
    if (typed_.size() > 24) { typed_.erase(0, typed_.size() - 24); }
    // Whoever is in the middle of such a word does not mean its letters as keys: P does not pause, M does not unfold the
    // map and Y does not turn out the pockets. From the second letter of a word on, the key is the word's alone.
    for (const char* word : {"TYPEWRITER", "IRONSIDES", "DOCTOR", "BANKROLL", "QUIETNIGHT", "LASTSTOP", "SUNDAYDRIVE"})
    {
        const std::string_view whole{word};
        for (std::size_t length = std::min(whole.size(), typed_.size()); length >= 2; --length)
        {
            if (std::string_view{typed_}.substr(typed_.size() - length) == whole.substr(0, length)) { input().swallow(key); break; }
        }
    }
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

Service* Game::serviceAt(const Vector3& here, bool atWheel) const
{
    Service* found = nullptr;
    float best = 1.0e9f;
    world().each<Service>([&](Service& one) {
        const bool forCars = one.kind == "fuel" || one.kind == "repair";
        const Vector3 there = one.entity().transform().worldPosition();
        const float away = flatDistance(there, here);
        if (forCars == atWheel && away < one.reach && away < best && std::fabs(there.y - here.y) < 3.0f) { best = away; found = &one; }
    });
    return found;
}

int Game::price(const Service& service, std::string* words) const
{
    const Player* one = player();
    const Person* person = one != nullptr ? one->entity().get<Person>() : nullptr;
    const Car* car = one != nullptr ? one->car() : nullptr;
    const auto say = [words](std::string text) { if (words != nullptr) { *words = std::move(text); } };
    // Nobody serves a car that the police are after.
    if ((service.kind == "fuel" || service.kind == "repair") && wanted_ > 0) { return 0; }
    if (service.kind == "fuel" && car != nullptr)
    {
        // Ten cents a litre, which is dear; but so is being found on Shore Road with a dry tank.
        const float missing = Car::kTank - car->fuel;
        if (missing < 1.0f) { return 0; }
        say("Fill the tank");
        return std::max(static_cast<int>(std::lround(missing * 0.1f)), 1);
    }
    if (service.kind == "repair" && car != nullptr)
    {
        if ((car->health >= 99.0f && !car->isLeaking()) || car->hasBlown()) { return 0; }
        say("Have the car mended");
        return std::max(static_cast<int>(std::ceil((100.0f - std::max(car->health, 0.0f)) * 0.6f)), 2);
    }
    if (service.kind == "doctor" && person != nullptr && car == nullptr)
    {
        if (person->health >= 100.0f) { return 0; }
        say("See the doctor");
        return std::max(static_cast<int>(std::ceil((100.0f - person->health) * 0.5f)), 2);
    }
    struct Gun { const char* kind; Arm arm; const char* whole; const char* rounds; int first, more; };
    for (const Gun& gun : {Gun{"pistol", Arm::Pistol, "A pistol and 35 rounds", "35 rounds for the pistol", 45, 8}, Gun{"shotgun", Arm::Shotgun, "A shotgun and 16 shells", "16 shells for the shotgun", 110, 12},
                           Gun{"tommy", Arm::Tommy, "A tommy gun and 100 rounds", "100 rounds for the tommy gun", 320, 30}})
    {
        if (service.kind != gun.kind || one == nullptr || car != nullptr) { continue; }
        say(one->has(gun.arm) ? gun.rounds : gun.whole);
        return one->has(gun.arm) ? gun.more : gun.first;
    }
    return 0;
}

std::string Game::offer(const Service& service) const
{
    std::string words;
    const int cost = price(service, &words);
    return cost > 0 ? words + "   $" + std::to_string(cost) : std::string{};
}

void Game::buy(const Service& service)
{
    std::string words;
    const int cost = price(service, &words);
    Player* one = player();
    if (cost <= 0 || one == nullptr) { return; }
    Progress& progress = world().progress();
    if (progress.number("money") < cost) { note("That is $" + std::to_string(cost) + ", and you have not got it.", 4.0f); return; }
    progress.set("money", Studio::JsonValue{progress.number("money") - cost});
    Person* person = one->entity().get<Person>();
    Car* car = one->car();
    if (service.kind == "fuel" && car != nullptr) { car->fuel = Car::kTank; note("The tank is full."); }
    else if (service.kind == "repair" && car != nullptr) { car->mend(); note("As good as it left the works."); }
    else if (service.kind == "doctor" && person != nullptr) { person->health = 100.0f; note("Stitched, bandaged and sent home."); }
    else if (service.kind == "pistol") { one->give(Arm::Pistol, 35); note("Wrapped in brown paper."); }
    else if (service.kind == "shotgun") { one->give(Arm::Shotgun, 16); note("Wrapped in brown paper."); }
    else if (service.kind == "tommy") { one->give(Arm::Tommy, 100); note("In a violin case, as is the custom."); }
    playSound(entity(), "CoinSound");
}

void Game::earn(double dollars, const std::string& why)
{
    Progress& progress = world().progress();
    progress.set("money", Studio::JsonValue{progress.number("money") + dollars});
    note("$ " + std::to_string(static_cast<int>(dollars)) + "   " + why, 4.0f);
    playSound(entity(), "CoinSound");
}

void Game::blast(const Vector3& at, Entity* by, const Entity* source, float bounty)
{
    const auto burst = [&](int count, float life, float speed, float from, float to, Color begin, Color end, bool additive, float gravity, float angle) {
        Entity& made = world().createEntity("Blast");
        made.transform().position = at;
        ParticleEmitter& emitter = made.add<ParticleEmitter>();
        emitter.rate = 0.0f;
        emitter.burst = count;
        emitter.duration = 0.05f;
        emitter.removeWhenDone = true;
        emitter.lifetime = life;
        emitter.speed = speed;
        emitter.angle = angle;
        emitter.gravityScale = gravity;
        emitter.startSize = from;
        emitter.endSize = to;
        emitter.startColor = begin;
        emitter.endColor = end;
        emitter.additive = additive;
    };
    burst(36, 0.75f, 6.5f, 1.0f, 3.6f, Color{255, 196, 96, 255}, Color{130, 34, 10, 0}, true, -0.15f, 85.0f);    // The ball of fire,
    burst(28, 3.4f, 2.4f, 1.3f, 5.4f, Color{38, 38, 38, 225}, Color{72, 72, 72, 0}, false, -0.07f, 60.0f);       // the smoke that stands over it,
    burst(44, 1.2f, 13.0f, 0.09f, 0.02f, Color{255, 232, 160, 255}, Color{210, 90, 30, 0}, true, 1.0f, 80.0f);   // and what flies off.
    world().each<Person>([&](Person& one) {
        const float away = length(one.transform().worldPosition() - at);
        if (!one.isDead() && away < 9.0f) 
        {
            const float share = 1.0f - away / 9.0f;
            const Vector3 off = flat(one.transform().worldPosition() - at);
            one.hurt(170.0f * share, by, at, {(length(off) > 0.05f ? normalize(off) : Vector3{0.0f, 0.0f, 1.0f}) * (2.0f + 7.0f * share) + Vector3{0.0f, 1.5f + 4.0f * share, 0.0f}, std::nullopt});
        }
    });
    world().each<Car>([&](Car& other) {
        const float away = length(other.transform().worldPosition() - at);
        if (&other.entity() != source && away < 8.0f) { other.hurt(50.0f * (1.0f - away / 8.0f), by); }
    });
    world().each<Person>([&](Person& one) { one.hear(at, by); });
    frighten(at, 90.0f);
    if (const Entity* body = playerBody())
    {
        const float away = length(body->transform().worldPosition() - at);
        if (FollowCamera* camera = theOnly<FollowCamera>(world()); camera != nullptr && away < 45.0f) { camera->shake(3.0f * (1.0f - away / 45.0f)); }
    }
    if (const Person* who = by != nullptr ? by->get<Person>() : nullptr; who != nullptr && who->faction == Faction::Player)
    {
        if (bounty > 0.0f && freeRide) { earn(bounty, "for a car of the mob"); count("mob", 1.0); }
        else { crime(2, at, "a car blown up", true); }
    }
}

void Game::rouse(const Vector3& where, Entity& by)
{
    // Whoever of them is near takes it as meant for all of them: those on foot draw, those in a car come after.
    bool any = false;
    world().each<Person>([&](Person& one) {
        if (one.faction != Faction::Mob || one.isDead() || length(one.transform().worldPosition() - where) > 55.0f) { return; }
        one.faction = Faction::Rivals;
        any = true;
        one.take(dice().chance(0.25f) ? Arm::Tommy : Arm::Pistol);
        if (!one.isSeated()) { one.attack(by); }
    });
    Entity* prey = playerBody();
    world().each<Car>([&](Car& car) {
        if (car.bounty <= 0.0f || car.isWreck() || car.driver != Driver::Traffic || flatDistance(car.transform().worldPosition(), where) > 70.0f) { return; }
        for (Person* one : car.riders()) { if (one->faction == Faction::Mob) { one->faction = Faction::Rivals; one->take(Arm::Pistol); } }
        car.driver = Driver::Chase;
        car.chase(prey);
        any = true;
    });
    if (any) { note("They do not take that kindly.", 3.0f); }
}

void Game::sound(const std::string& name) const
{
    if (const Entity* found = world().find(name)) { if (AudioSource* source = found->get<AudioSource>()) { source->play(); } }
}

void Game::chat(Person& who, const Person& to)
{
    // One speaks first, as one does; what the town has to say comes back when one has done: how it is, where things
    // are, and to be let alone. The words are in City.hpp, where the tools that speak them put them.
    const bool police = who.faction == Faction::Police, mob = who.faction == Faction::Mob, lady = who.entity().name().starts_with("Lady");
    const int hello = dice().below(static_cast<int>(std::size(Talk::kHello)));
    const int line = dice().below(static_cast<int>(police ? std::size(Talk::kLaw) : mob ? std::size(Talk::kMob) : std::size(Talk::kTown)));
    const Vector3 towards = flat(to.transform().worldPosition() - who.transform().worldPosition());
    who.stop(5.5f, headingOf(length(towards) > 0.05f ? towards : aheadOf(who.heading())));
    chat_ = std::string{"Emil:  "} + Talk::kHello[hello];
    chatLeft_ = 1.6f;
    sound("Chat H" + std::to_string(hello));
    answer_ = std::string{police ? "Officer:  " : mob ? "Man in a dark coat:  " : "Passer-by:  "} + (police ? Talk::kLaw[line] : mob ? Talk::kMob[line] : Talk::kTown[line]);
    answerSound_ = std::string{"Chat "} + (police ? "L" : mob ? "M" : lady ? "F" : "T") + std::to_string(line);
    answerIn_ = 1.4f;
    answerer_ = who.entity().handle();
    askLeft_ = 0.0f;
    asked_ = -1;
    willing_ = true;
    if (!police && !mob) { for (const char* shy : Talk::kShy) { if (std::string_view{Talk::kTown[line]} == shy) { willing_ = false; } } }
}

void Game::ask(int question)
{
    const Entity* found = world().find(answerer_);
    Person* who = found != nullptr ? found->get<Person>() : nullptr;
    if (who == nullptr || who->isDead() || question < 0 || question >= static_cast<int>(std::size(Talk::kAsk))) { return; }
    const bool police = who->faction == Faction::Police, mob = who->faction == Faction::Mob, lady = found->name().starts_with("Lady");
    who->stop(8.0f, who->heading());
    chat_ = std::string{"Emil:  "} + Talk::kAsk[question];
    chatLeft_ = 2.2f;
    sound("Chat Q" + std::to_string(question));
    answer_ = std::string{police ? "Officer:  " : mob ? "Man in a dark coat:  " : "Passer-by:  "} + (police ? Talk::kBeat : mob ? Talk::kCoat : Talk::kWay)[question];
    answerSound_ = std::string{"Chat "} + (police ? "C" : mob ? "G" : lady ? "B" : "A") + std::to_string(question);
    answerIn_ = 1.9f;
    asked_ = question;
    askLeft_ = 0.0f;
}

void Game::point(int question)
{
    // An officer says nothing about guns, so there is nothing to show.
    const Entity* teller = world().find(answerer_);
    const Person* who = teller != nullptr ? teller->get<Person>() : nullptr;
    const Entity* body = playerBody();
    if (body == nullptr || who == nullptr || (question == 2 && who->faction == Faction::Police) || (marked_ && !shown_)) { return; }
    constexpr const char* kKinds[] = {"doctor", "repair", "pistol", "fuel"};
    const Vector3 here = body->transform().worldPosition();
    float best = 1.0e9f;
    Vector3 there;
    world().each<Service>([&](const Service& one) {
        const Vector3 at = one.entity().transform().worldPosition();
        if (one.kind == kKinds[question] && flatDistance(at, here) < best) { best = flatDistance(at, here); there = at; }
    });
    if (best > 1.0e8f) { return; }
    // The rooms lie deep under their houses: one is sent to the door in the street.
    if (there.y < -20.0f)
    {
        const Vector3 room = there;
        float nearest = 1.0e9f;
        world().each<Door>([&](const Door& door) {
            const Vector3 at = door.entity().transform().worldPosition();
            if (at.y > -20.0f && flatDistance(at, room) < nearest) { nearest = flatDistance(at, room); there = at; }
        });
    }
    marked_ = shown_ = true;
    markName_.clear();
    mark_ = there;
}

void Game::asking(float elapsed)
{
    const Entity* body = playerBody();
    const Entity* found = world().find(answerer_);
    const Person* who = found != nullptr ? found->get<Person>() : nullptr;
    askLeft_ = std::max(askLeft_ - elapsed, 0.0f);
    // Whoever walks away, sits down or is wanted has done with asking.
    if (body == nullptr || who == nullptr || who->isDead() || !playerActs() || wanted_ > 0 || flatDistance(body->transform().worldPosition(), found->transform().worldPosition()) > 4.0f) { askLeft_ = 0.0f; }
    std::string lines;
    for (int i = 0; askLeft_ > 0.0f && i < static_cast<int>(std::size(Talk::kAsk)); ++i)
    {
        const std::string key = keyFor(input(), (input().byGamepad() ? "Ask" : "Arm") + std::to_string(i + 1));
        lines.append(i > 0 ? "\n[" : "[").append(key).append("]  ").append(Talk::kAsk[i]);
    }
    write("HudAsk", lines);
    // Who has got there needs no arrow any more; and one the story puts up is not this one.
    if (shown_ && (!marked_ || !markName_.empty() || fare_ != Fare::None)) { shown_ = false; }
    if (shown_ && body != nullptr && flatDistance(body->transform().worldPosition(), mark_) < 9.0f) { marked_ = shown_ = false; }
}

void Game::cry(Person& who, int line)
{
    chat_ = std::string{"Driver:  "} + Talk::kOwner[line];
    chatLeft_ = 2.6f;
    answerIn_ = askLeft_ = 0.0f;
    asked_ = -1;
    willing_ = false;
    answerer_ = who.entity().handle();
    const std::string name = "Chat D" + std::to_string(line);
    sound(name);
    who.speak(1.6f, name);
}

void Game::count(const char* what, double more)
{
    if (!extreme) { return; }
    Progress& settings = world().settings();
    const std::string key = std::string{"extreme."} + what;
    settings.set(key, Studio::JsonValue{std::max(settings.number(key), more < 0.0 ? -more : settings.number(key) + more)});  // Below nought: a mark to reach, not something to add.
    (void)settings.save();
}

void Game::tasks(float)
{
    // Three things to do, each paid with a car that is fast and nothing else. What was done stays done.
    struct Task { const char* key; double needed; const char* car; const char* says; };
    constexpr Task kTasks[] = {{"fares", 3.0, "Ardent", "Three fares taken where they wanted to go"}, {"mob", 2.0, "Vandal", "Two cars of the mob sent up"}, {"speed", 100.0, "Brannock", "A hundred miles an hour"}};
    Progress& settings = world().settings();
    if (const Player* one = player(); one != nullptr && one->car() != nullptr) { count("speed", -static_cast<double>(std::fabs(one->car()->speed()) * 2.237f)); }
    std::string shown = "Free Ride Extreme.";
    for (const Task& task : kTasks)
    {
        const double done = settings.number(std::string{"extreme."} + task.key);
        const bool paid = settings.flag(std::string{"driven."} + task.car);
        shown += std::string{"   "} + (std::string_view{task.key} == "fares" ? "Fares " : std::string_view{task.key} == "mob" ? "Mob cars " : "Miles an hour ") + std::to_string(static_cast<int>(std::min(done, task.needed))) + "/" + std::to_string(static_cast<int>(task.needed));
        if (done < task.needed || paid) { continue; }
        settings.set(std::string{"driven."} + task.car, Studio::JsonValue{true});
        (void)settings.save();
        note(std::string{task.says} + ": the " + task.car + " is yours. Choose it as your car for a free ride.", 9.0f);
        playSound(entity(), "GoalSound");
    }
    if (fare_ == Fare::None) { goal_ = shown; }
}

void Game::settle(Person& one)
{
    // From the place on the pavement that is nearest: nobody vanishes round a corner.
    const Vector3 here = Roads::straight(one.transform().worldPosition());
    const int column = std::clamp(Roads::columnOf(here.x), 0, City::kColumns - 1), row = std::clamp(static_cast<int>(std::floor(here.z / City::kStepZ)), 0, City::kRows - 1);
    int side = 0;
    float along = 3.0f, best = 1.0e9f;
    for (int k = 0; k < 4 && Roads::hasPavement(column, row); ++k)
    {
        const Vector3 from = Roads::corner(column, row, k), to = Roads::corner(column, row, k + 1);
        const float far = length(to - from), at = std::clamp(dot(here - from, (to - from) * (1.0f / far)), 0.0f, far);
        if (const float away = flatDistance(here, from + (to - from) * (at / far)); away < best) { best = away; side = k; along = at; }
    }
    one.stroll(column, row, side, along, 1);
}

void Game::taxi(float elapsed)
{
    // Whoever drives a cab of the Merrow Cab Company is hailed: somebody on the pavement wants to be somewhere else, and
    // pays for it by the distance.
    struct Place { const char* mark; const char* name; };
    constexpr Place kPlaces[] = {{"church", "St. Brendan's church"}, {"orpheum", "the Orpheum"}, {"precinct", "the 9th Precinct"}, {"depot", "the car depot"}, {"heron", "the Blue Heron"}, {"hospital", "St. Bride's Hospital"},
                                 {"gunsmith", "Harlow's, the gunsmith"}, {"garageVoss", "Voss's garage"}, {"park", "Merrow Park"}, {"pumpsEast", "Market Street, east of the channel"}, {"StationUnionN", "Union Street station"},
                                 {"StationOrpheumS", "Orpheum Square station"}, {"TunnelEast", "the island end of the tunnel"}, {"Bridge4", "the Quay Street bridge"}, {"Bridge1East", "the Chapel Street bridge"}};
    Player* one = player();
    Car* car = one != nullptr ? one->car() : nullptr;
    const bool cab = car != nullptr && car->model == "Cab" && !car->isWreck();
    Entity* found = world().find(rider_);
    Person* rider = found != nullptr ? found->get<Person>() : nullptr;
    const auto over = [&](const char* why) {
        if (rider != nullptr && !rider->isDead())
        {
            const Entity* was = world().find(cab_);
            if (Car* theirs = was != nullptr ? was->get<Car>() : nullptr; theirs != nullptr && rider->isSeated()) { theirs->unseat(*rider); }
            settle(*rider);
        }
        fare_ = Fare::None;
        marked_ = false;
        goal_ = rideGoal_;
        fareWait_ = 8.0f;
        hurried_ = false;
        clock_ = 0.0f;
        if (why != nullptr) { note(why, 5.0f); }
    };
    if (fare_ != Fare::None && (!cab || rider == nullptr || rider->isDead() || wanted_ >= 2)) { over(rider != nullptr && !rider->isDead() ? "Your fare has had enough of you." : nullptr); return; }
    if (!cab) { return; }
    const Vector3 here = car->transform().worldPosition();
    if (fare_ == Fare::None)
    {
        fareWait_ -= elapsed;
        if (fareWait_ > 0.0f) { return; }
        fareWait_ = 4.0f;
        Person* waits = nullptr;
        float best = 90.0f;
        world().each<Person>([&](Person& other) {
            if (other.faction != Faction::Civilian || other.isDead() || other.isSeated() || other.mind != Mind::Stroll || other.keep) { return; }
            const float away = flatDistance(other.transform().worldPosition(), here);
            if (away > 18.0f && away < best) { best = away; waits = &other; }
        });
        if (waits == nullptr) { return; }
        rider_ = waits->entity().handle();
        cab_ = car->entity().handle();
        fare_ = Fare::Hailed;
        hailed_ = 0.0f;
        waits->stop(50.0f, headingOf(flat(here - waits->transform().worldPosition())));
        rideGoal_ = goal_;
        goal_ = "A fare: somebody on the pavement wants a cab. Stop beside them.";
        marked_ = true;
        markName_.clear();
        mark_ = waits->transform().worldPosition();
        playSound(entity(), "GoalSound");
    }
    else if (fare_ == Fare::Hailed)
    {
        mark_ = rider->transform().worldPosition();
        hailed_ += elapsed;
        if (flatDistance(here, mark_) < 7.5f && std::fabs(car->speed()) < 1.5f)
        {
            car->seat(*rider, 2);
            // Where to: one of the places with a name, and not round the corner.
            for (int tries = 0; tries < 24; ++tries)
            {
                const Place& place = kPlaces[dice().below(static_cast<int>(std::size(kPlaces)))];
                const Vector3 there = Roads::placeOf(place.mark);
                if (length(there) < 1.0f || flatDistance(there, here) < 240.0f) { continue; }
                fareTo_ = there;
                fareName_ = place.name;
                break;
            }
            if (fareName_.empty()) { over(nullptr); return; }
            fareFar_ = flatDistance(fareTo_, here);
            fare_ = Fare::Aboard;
            mark_ = fareTo_;
            goal_ = "Your fare wants " + fareName_ + ".";
            // One in three has a train to catch: the watch runs, and in time it is paid double.
            hurried_ = dice().chance(0.34f);
            if (hurried_) { clock_ = 30.0f + fareFar_ / 8.0f; late_.clear(); note("\"" + fareName_ + ", and quickly: double if you make it.\"", 5.0f); }
            else { note("\"" + fareName_ + ", driver. And I am in no hurry to die.\"", 5.0f); }
        }
        else if (hailed_ > 45.0f) { over("The fare has taken the streetcar instead."); }
    }
    else if (flatDistance(here, fareTo_) < 20.0f && std::fabs(car->speed()) < 1.5f)
    {
        car->unseat(*rider);
        settle(*rider);
        const double paid = (2.0 + std::round(fareFar_ / 70.0)) * (hurried_ && clock_ > 0.0f ? 2.0 : 1.0);
        hurried_ = false;
        clock_ = 0.0f;
        count("fares", 1.0);
        fare_ = Fare::None;
        marked_ = false;
        goal_ = rideGoal_;
        fareWait_ = 8.0f;
        earn(paid, "the fare to " + fareName_);
        fareName_.clear();
    }
}

void Game::standDown()
{
    world().each<Person>([&](Person& cop) {
        if (cop.faction != Faction::Police || cop.isDead() || cop.isSeated() || cop.keep) { return; }
        if (cop.mind != Mind::Follow && cop.mind != Mind::Guard && cop.mind != Mind::Attack) { return; }
        cop.take(Arm::Fists);
        settle(cop);  // Back to the beat.
    });
}

void Game::arrested()
{
    arresting_ = 0.0f;
    // In a chapter of the story that is the end of it. In a free ride it costs money and whatever one carried.
    if (!freeRide) { fail("You were arrested: " + reason_ + "."); return; }
    Player* one = player();
    if (one == nullptr) { return; }
    if (one->car() != nullptr) { one->getOut(); }
    Progress& progress = world().progress();
    const double bail = std::min(progress.number("money"), 50.0);
    progress.set("money", Studio::JsonValue{progress.number("money") - bail});
    one->disarm();
    one->entity().transform().setWorldPosition(Roads::placeOf("precinct") + Vector3{0.0f, 0.3f, 4.0f});
    wanted_ = 0;
    note("Arrested: " + reason_ + ". It cost you $" + std::to_string(static_cast<int>(bail)) + " and what you carried, and the 9th Precinct let you go.", 9.0f);
    playSound(entity(), "WhistleSound");
}

void Game::crime(int level, const Vector3& where, const char* what, bool heard)
{
    if (lawless_) { return; }
    if (level <= wanted_) { if (level == wanted_) { lost_ = 0.0f; } return; }
    // Only what an officer sees or hears: there is no law where there is nobody of it. A shot is heard down the
    // street and round the corner. Anything else has to be seen: by one who is near, who does not have his back to
    // it, and who has no house between him and it. From a patrol car they see what is close to it.
    bool near = false;
    const Entity* body = playerBody();
    world().each<Person>([&](const Person& cop) {
        if (near || cop.faction != Faction::Police || cop.isDead()) { return; }
        const Vector3 at = cop.transform().worldPosition();
        const float away = length(at - where);
        if (heard) { near = away < 70.0f; return; }
        if (cop.isSeated()) { near = away < 28.0f; return; }
        if (away > 45.0f) { return; }
        if (away > 6.0f && dot(normalize(flat(where - at)), aheadOf(cop.heading())) < -0.25f) { return; }
        near = cop.sees(where + Vector3{0.0f, 1.0f, 0.0f}, body);
    });
    if (!near) { return; }
    // What costs a fine three times costs more the fourth.
    if (level == 1 && ++offences_ >= 4) { level = 2; what = "one offence too many"; offences_ = 0; }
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

void Game::frighten(const Vector3& at, float within)
{
    // The farther away, the later it is there; and none starts at the same moment as its neighbour.
    world().each<Animal>([&](Animal& one) {
        const float away = flatDistance(one.entity().transform().worldPosition(), at);
        if (away < within) { one.startle(at, 0.1f + away * 0.012f); }
    });
}

void Game::shotFired(const Vector3& from, Entity& by)
{
    world().each<Person>([&](Person& one) { one.hear(from, &by); });
    frighten(from, 60.0f);
    if (const Person* who = by.get<Person>(); who != nullptr && who->faction == Faction::Player) { crime(wanted_ >= 2 ? 3 : 2, from, "gunfire", true); }
}

void Game::died(Person& who)
{
    if (who.faction == Faction::Player) { fail("You did not live to tell it."); return; }
    if (who.bounty && freeRide) { earn(40.0, "for one of the mob"); }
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

void Game::leave(const std::string& scene, float fade)
{
    loading_.leave(world(), scene, fade);
}

void Game::quarters(float elapsed)
{
    constexpr int kCount = static_cast<int>(std::size(City::kQuarterNames));
    constexpr float kLoud = 0.28f, kFade = 0.14f;  // As loud as the music of the road; two seconds from one to the other.
    if (!quarterMusic || world().find("Quarter Music 0") == nullptr) { return; }
    // Where one is: by the block one stands in or drives past. In a room under a house one is where its door is.
    if (const Entity* body = playerBody(); body != nullptr && body->transform().worldPosition().y > -20.0f)
    {
        const Vector3 here = Roads::straight(body->transform().worldPosition());
        const int column = Roads::columnOf(here.x), row = static_cast<int>(std::floor(here.z / City::kStepZ));
        const int found = column >= 0 && column < City::kColumns && row >= 0 && row < City::kRows ? City::kQuarters[row][column] - '0' : -1;
        quarterFor_ = found == quarterSeen_ ? quarterFor_ + elapsed : 0.0f;
        quarterSeen_ = found;
        // Not at every step over a border: once one has been in it for a moment. The first look counts at once.
        if (found != quarter_ && (quarterFor_ > 1.2f || quarter_ == -2))
        {
            const bool first = quarter_ == -2;
            quarter_ = found;
            if (found >= 0)
            {
                if (!first) { write("HudQuarter", City::kQuarterNames[found]); quarterShown_ = 4.0f; }
                if (const Entity* tune = world().find("Quarter Music " + std::to_string(found))) { if (AudioSource* source = tune->get<AudioSource>()) { source->play(); } }
            }
        }
    }
    if (quarterShown_ > 0.0f) { quarterShown_ -= elapsed; if (quarterShown_ <= 0.0f) { write("HudQuarter", ""); } }
    // The tune of where one is comes up, the others die away and stop; out of town it is the music of the road.
    const auto towards = [&](AudioSource& source, bool on, bool stops) {
        const float was = source.volume;
        source.volume = on ? std::min(was + kFade * elapsed, kLoud) : std::max(was - kFade * elapsed, 0.0f);
        if (stops && was > 0.0f && source.volume <= 0.0f) { source.stop(); }
    };
    for (int k = 0; k < kCount; ++k)
    {
        if (const Entity* tune = world().find("Quarter Music " + std::to_string(k))) { if (AudioSource* source = tune->get<AudioSource>()) { towards(*source, k == quarter_, true); } }
    }
    if (const Entity* road = world().find("Music")) { if (AudioSource* source = road->get<AudioSource>()) { towards(*source, quarter_ < 0, false); } }
    // What one hears of the place: the town in the town, wind and birds out of it.
    const Entity* town = world().find("Town Sound");
    const Entity* country = world().find("Country Sound");
    AudioSource* hum = town != nullptr ? town->get<AudioSource>() : nullptr;
    AudioSource* birds = country != nullptr ? country->get<AudioSource>() : nullptr;
    if (hum == nullptr || birds == nullptr) { return; }
    if (townLoud_ < 0.0f) { townLoud_ = hum->volume; }
    const bool out = quarter_ == -1;
    if (out && birds->volume <= 0.0f) { birds->play(); }
    hum->volume = out ? std::max(hum->volume - townLoud_ * 0.5f * elapsed, 0.0f) : std::min(hum->volume + townLoud_ * 0.5f * elapsed, townLoud_);
    const float before = birds->volume;
    birds->volume = out ? std::min(before + 0.2f * elapsed, 0.4f) : std::max(before - 0.2f * elapsed, 0.0f);
    if (before > 0.0f && birds->volume <= 0.0f) { birds->stop(); }
}

void Game::law(float elapsed)
{
    Entity* body = playerBody();
    Player* one = player();
    if (body == nullptr || one == nullptr) { return; }
    const Vector3 here = body->transform().worldPosition();
    Car* car = one->car();
    look_ -= elapsed;
    sought_ = wanted_ > 0 ? sought_ + elapsed : 0.0f;
    if (look_ <= 0.0f)
    {
        look_ = 0.5f;
        seen_ = false;
        Person* nearest = nullptr;
        float best = 60.0f;
        world().each<Person>([&](Person& cop) {
            if (cop.faction != Faction::Police || cop.isDead()) { return; }
            const float away = length(cop.transform().worldPosition() - here);
            // On foot nobody catches a car: an officer left far behind goes back to his beat, and the cars take it up.
            if (away > 80.0f && !cop.isSeated() && !cop.keep && (cop.mind == Mind::Follow || cop.mind == Mind::Guard || cop.mind == Mind::Attack)) { cop.take(Arm::Fists); settle(cop); }
            if (away > 60.0f) { return; }
            const auto wall = raycastOver(world(), cop.chest(), normalize(here + Vector3{0.0f, 1.0f, 0.0f} - cop.chest()), away, &cop.entity());
            bool clear = !wall || wall->distance > away - 2.5f;
            for (const Entity* at = wall ? wall->entity : nullptr; at != nullptr && !clear; at = at->parent()) { clear = at == body; }
            if (!clear) { return; }
            seen_ = true;
            if (away < best && !cop.isSeated()) { best = away; nearest = &cop; }
            // On foot they come when there is a reason to.
            if (cop.isSeated() || cop.mind == Mind::None) { return; }
            if (wanted_ >= 3) { if (cop.mind != Mind::Attack) { cop.take(Arm::Pistol); cop.mind = Mind::Guard; } }
            else if (wanted_ == 2 && cop.mind != Mind::Follow) { cop.take(Arm::Bat); cop.follows = EntityRef{one->entity()}; cop.mind = Mind::Follow; }
        });
        // The cars of the police come after whoever is wanted, and their men get out when they have him.
        // Not all of them at once: those who heard or saw it come now, those farther off when word has reached them, and
        // never more than the matter is worth. Who is after him already stays after him.
        std::vector<std::pair<float, Car*>> patrols;
        world().each<Car>([&](Car& patrol) {
            if (patrol.driver != Driver::Police || patrol.atWheel() == nullptr || patrol.atWheel()->isDead()) { return; }
            patrols.emplace_back(flatDistance(patrol.transform().worldPosition(), here) - (patrol.isChasing() ? 1000.0f : 0.0f), &patrol);
        });
        std::ranges::sort(patrols, {}, &std::pair<float, Car*>::first);
        constexpr std::size_t kSent[] = {0, 1, 2, 3};
        const float word = std::min(70.0f + sought_ * 6.0f, 260.0f);
        for (std::size_t i = 0; i < patrols.size(); ++i)
        {
            const float away = flatDistance(patrols[i].second->transform().worldPosition(), here);
            patrols[i].second->chase(i < kSent[std::clamp(wanted_, 0, 3)] && away < (patrols[i].second->isChasing() ? 260.0f : word) ? body : nullptr);
        }
        world().each<Car>([&](Car& patrol) {
            if (patrol.driver != Driver::Police) { return; }
            const float away = flatDistance(patrol.transform().worldPosition(), here);
            Person* cop = patrol.atWheel();
            if (cop == nullptr || cop->isDead()) { return; }
            if (away < 60.0f) { seen_ = true; }
            const float slow = car != nullptr ? std::fabs(car->speed()) : one->entity().get<Person>()->speed();
            if (wanted_ > 0 && away < 11.0f && slow < 2.5f && std::fabs(patrol.speed()) < 2.0f)
            {
                // Both of them get out: one car, two officers.
                for (Person* officer : patrol.riders())
                {
                    patrol.unseat(*officer);
                    officer->follows = EntityRef{one->entity()};
                    officer->take(wanted_ >= 3 ? Arm::Pistol : wanted_ == 2 ? Arm::Bat : Arm::Fists);
                    if (wanted_ >= 3) { officer->attack(one->entity()); }  // He knows whom he has come for, and looks for him.
                    else { officer->mind = Mind::Follow; }
                }
            }
        });
        // A gun in the hand, in the street, where an officer sees it.
        if (const Person* armed = one->entity().get<Person>(); seen_ && one->isOnFoot() && armed->arm >= Arm::Pistol) { crime(2, here, "going armed"); }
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
    // An arrest: who is wanted for one and lets an officer come up to him is taken in. Who runs is not; who shoots is shot at.
    if (wanted_ == 2 && one->ride() == nullptr)
    {
        bool close = false;
        world().each<Person>([&](const Person& cop) { close = close || (cop.faction == Faction::Police && !cop.isDead() && !cop.isSeated() && length(cop.transform().worldPosition() - here) < 3.6f); });
        const float slow = car != nullptr ? std::fabs(car->speed()) : one->entity().get<Person>()->speed();
        arresting_ = close && slow < 1.6f ? arresting_ + elapsed : 0.0f;
        if (arresting_ > 1.2f) { arrested(); }
    }
    else { arresting_ = 0.0f; }
    if (wanted_ == 0 && wasWanted_ > 0) { standDown(); }
    wasWanted_ = wanted_;
    // Over a crossing against the light, where they can see it: a fine, as for any other liberty taken with the rules.
    if (car != nullptr && here.y > -1.0f)
    {
        const Roads::Crossing at = Roads::nearest(here);
        const Vector3 middle = at.plan(), stands = Roads::straight(here);
        const bool inside = std::fabs(stands.x - middle.x) < City::kRoad * 0.5f && std::fabs(stands.z - middle.z) < City::kRoad * 0.5f;
        if (inside && !inCrossing_ && std::fabs(car->speed()) > 3.0f && seen_)
        {
            const Vector3 way = car->ahead();
            int streets = 0;
            for (int out = 0; out < 4; ++out) { streets += Roads::leads(at, out) ? 1 : 0; }
            // Where only two streets meet there is nothing to wait for.
            if (streets >= 3 && !Roads::isGreen(at, std::fabs(way.x) > std::fabs(way.z), world().time())) { crime(1, here, "a red light"); }
        }
        inCrossing_ = inside;
    }
    else { inCrossing_ = false; }
    // Faster than forty miles an hour in town, where they can see it.
    speeding_ = car != nullptr && std::fabs(car->speed()) > 18.0f && seen_ ? speeding_ + elapsed : 0.0f;
    if (speeding_ > 2.0f) { speeding_ = 0.0f; crime(std::fabs(car->speed()) > 35.8f ? 2 : 1, here, std::fabs(car->speed()) > 35.8f ? "driving at twice the limit" : "speeding"); }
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
        // The cars of the police and those of the mob, as far as the town is alive round one: blue and red.
        int cops = 0, mob = 0;
        world().each<Car>([&](const Car& other) {
            if (out || other.isWreck() || other.atWheel() == nullptr) { return; }
            const bool police = other.driver == Driver::Police, gang = other.bounty > 0.0f && other.driver != Driver::Player;
            if ((police && cops >= kMapCops) || (gang && mob >= kMapMob) || (!police && !gang)) { return; }
            const std::string name = police ? "MapCop" + std::to_string(cops++) : "MapMob" + std::to_string(mob++);
            enable(name.c_str(), true);
            put(name.c_str(), other.transform().worldPosition(), nullptr);
        });
        for (int k = cops; k < kMapCops; ++k) { enable(("MapCop" + std::to_string(k)).c_str(), false); }
        for (int k = mob; k < kMapMob; ++k) { enable(("MapMob" + std::to_string(k)).c_str(), false); }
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
        // The gear, in the middle of the dial: N for none, R for backwards; and a dot after it when it is changed by hand.
        const int gear = car->gear();
        write("HudGear", std::string{gear == 0 ? "N" : gear < 0 ? "R" : std::to_string(gear)} + (car->isManual() ? "." : ""));
        // And how much petrol there is: the bar under the needle turns red when little is left.
        if (const Entity* tank = world().find("HudFuel"))
        {
            if (UiProgress* shown = tank->get<UiProgress>()) { shown->value = car->fuel; shown->maximum = Car::kTank; shown->fill = car->fuel < 8.0f ? Color{200, 60, 44, 255} : Color{214, 172, 92, 255}; }
        }
    }
    // And the radar: one's own car in the middle looking up the window, and whatever else drives within ninety metres.
    enable("HudRadar", car != nullptr);
    if (car != nullptr)
    {
        const Vector3 here = car->transform().worldPosition(), ahead = normalize(flat(car->ahead())), right{-ahead.z, 0.0f, ahead.x};
        constexpr float kReach = 90.0f, kRim = 66.0f;
        int used = 0;
        const auto blip = [&](const Vector3& there, const Color& colour) {
            const Vector3 to = flat(there - here);
            if (used >= 20 || length(to) > kReach) { return; }
            Entity* spot = world().find("Radar" + std::to_string(used));
            UiImage* shown = spot != nullptr ? spot->get<UiImage>() : nullptr;
            if (shown == nullptr) { return; }
            ++used;
            spot->setEnabled(true);
            spot->transform().position = {dot(to, right) / kReach * kRim, dot(to, ahead) / kReach * kRim, 0.0f};
            shown->color = colour;
        };
        world().each<Car>([&](const Car& other) {
            if (&other == car || other.isWreck() || other.atWheel() == nullptr) { return; }
            const bool after = (other.driver == Driver::Police && wanted_ > 0) || other.driver == Driver::Chase;
            blip(other.transform().worldPosition(), after ? Color{214, 50, 40, 255} : other.driver == Driver::Police ? Color{60, 110, 230, 255} : Color{90, 190, 90, 255});
        });
        world().each<RailCar>([&](const RailCar& other) { if (other.line == "tram") { blip(other.transform().worldPosition(), Color{230, 200, 60, 255}); } });
        for (int k = used; k < 20; ++k) { enable(("Radar" + std::to_string(k)).c_str(), false); }
        // Where one is to go, once one is near it.
        const Vector3 to = flat(mark_ - here);
        const bool near = marked_ && length(to) < kReach;
        enable("RadarMark", near);
        if (Entity* cross = near ? world().find("RadarMark") : nullptr) { cross->transform().position = {dot(to, right) / kReach * kRim, dot(to, ahead) / kReach * kRim, 0.0f}; }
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
            // What is left of a picture's time once the game, physics, moving and drawing have had theirs was spent waiting
            // for the graphics card or for the screen: a large "card" says a smaller picture helps, a large "drawing" fewer things.
            const double card = std::max(0.0, static_cast<double>(counted_) - own - spent.physics - spent.effects - spent.drawing);
            write("HudFps", std::to_string(static_cast<int>(std::lround(frames_ / counted_))) + " FPS   " + each(counted_) + " ms a picture:  game " + each(own) + "  physics " + each(spent.physics) + "  moves " + each(spent.effects)
                                + "  drawing " + each(spent.drawing) + "  card " + each(card) + "   " + std::to_string(spent.draws) + " draws  " + std::to_string(spent.triangles / 1000) + "k triangles");
            counted_ = 0.0f;
            frames_ = 0;
        }
    }
    else if (frames_ != -1) { write("HudFps", ""); world().setProfiling(false); frames_ = -1; }
    // What one said is answered when one has done.
    if (answerIn_ > 0.0f)
    {
        answerIn_ -= elapsed;
        if (answerIn_ <= 0.0f)
        {
            chat_ = answer_;
            chatLeft_ = 4.4f;
            spoke_ = true;
            sound(answerSound_);
            if (const Entity* found = world().find(answerer_)) { if (Person* who = found->get<Person>()) { who->speak(2.8f, answerSound_); if (willing_) { who->stop(9.0f, who->heading()); } } }
            if (asked_ >= 0) { point(asked_); asked_ = -1; }
            if (willing_) { askLeft_ = 8.0f; }
        }
    }
    asking(elapsed);
    // What somebody in the street said stands where the story's lines stand, for a few seconds.
    if (chatLeft_ > 0.0f)
    {
        chatLeft_ -= elapsed;
        if (!held_) { write("Subtitle", chatLeft_ > 0.0f ? chat_ : ""); }
    }
    // Who does not want to read what is said does not have to.
    if (world().settings().flag("subtitlesOff")) { write("Subtitle", ""); }
    // What takes a moment of holding a button, as a bar that fills.
    const float held = one != nullptr && playerActs() ? one->bar() : -1.0f;
    enable("HudBar", held >= 0.0f);
    if (const Entity* bar = held >= 0.0f ? world().find("HudBar") : nullptr) { if (UiProgress* shown = bar->get<UiProgress>()) { shown->value = held; shown->maximum = 1.0f; } }
    // Those who are with one, and how they are.
    std::string friends;
    if (person != nullptr)
    {
        world().each<Person>([&](const Person& other) {
            if (other.faction != Faction::Friends || other.isDead() || !other.keep || length(other.transform().worldPosition() - person->transform().worldPosition()) > 80.0f) { return; }
            friends += (friends.empty() ? "" : "     ") + other.entity().name() + "  " + std::to_string(static_cast<int>(std::ceil(other.health)));
        });
    }
    write("HudFriends", friends);
    {
        const int left = static_cast<int>(std::ceil(clock_));
        char face[24];
        std::snprintf(face, sizeof face, "TIME  %d:%02d", left / 60, left % 60);
        write("HudWatch", clock_ > 0.0f ? face : "");
    }
    write("HudGoal", withKeys(input(), goal_));
    write("HudMoney", "$ " + std::to_string(static_cast<int>(progress.number("money"))));
    write("HudWanted", rounds_ > 0 ? race_ : wanted_ == 0 ? "" : wanted_ == 1 ? "POLICE:  A FINE" : wanted_ == 2 ? "POLICE:  ARREST" : "POLICE:  THEY SHOOT");
    write("HudPrompt", one != nullptr && !one->prompt().empty() && playerActs() ? "[" + keyFor(input(), "Use") + "]  " + one->prompt() : "");
    std::string ammo;
    if (person != nullptr && person->arm >= (car == nullptr ? Arm::Bat : Arm::Pistol))
    {
        const char* names[] = {"", "", "Bat", "Pistol", "Shotgun", "Tommy gun"};
        ammo = names[static_cast<int>(person->arm)];
        if (person->arm >= Arm::Pistol) { ammo += "  " + std::to_string(person->loaded()) + " / " + std::to_string(person->spare); }
    }
    write("HudAmmo", ammo);
    enable("HudCross", person != nullptr && playerActs() && (person->isAiming() || (person->isSeated() && person->arm >= Arm::Pistol)));
    noteLeft_ = std::max(noteLeft_ - elapsed, 0.0f);
    write("HudNote", noteLeft_ > 0.0f ? withKeys(input(), note_) : "");
    if (mapOpen_) { write("MapNote", withKeys(input(), "You are the red arrow.   Blue cross: where to go.   Blue dot: police.   Red dot: the mob.   {Map} folds the map.")); }
    if (paused_)
    {
        for (const auto& [sheet, list] : {std::pair{std::string{"PauseFoot"}, keysOnFoot(input())}, std::pair{std::string{"PauseWheel"}, keysAtTheWheel(input())}})
        {
            write((sheet + "Keys").c_str(), list.keys);
            write((sheet + "What").c_str(), list.what);
        }
    }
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
    // The first picture of a scene is the one that takes long, and the word about it is on it; then it is put away.
    // Only over the dark: a scene that begins with no curtain before it shows its picture at once.
    loading_.update(world());
    quarters(elapsed);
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
    // A free ride pays for nerve: a dollar for every second above sixty miles an hour, two above eighty, paid when one
    // lets up.
    if (freeRide && !paused_ && !over_)
    {
        const Player* one = player();
        const Car* car = one != nullptr ? one->car() : nullptr;
        const float mph = car != nullptr ? std::fabs(car->speed()) * 2.237f : 0.0f;
        if (mph > 60.0f) { fast_ += elapsed * (mph > 80.0f ? 2.0f : 1.0f); }
        else if (fast_ >= 1.0f) { earn(std::floor(fast_), "for fast driving"); fast_ = 0.0f; }
        else { fast_ = 0.0f; }
    }
    if (freeRide && !paused_ && !over_) { taxi(elapsed); }
    if (extreme && !paused_ && !over_) { tasks(elapsed); }
    // The watch: what is left of a time one was given. When it runs out the story is told, and may end there.
    if (clock_ > 0.0f && !paused_ && !over_ && !held_)
    {
        clock_ -= elapsed;
        if (clock_ <= 0.0f)
        {
            clock_ = 0.0f;
            Sequence::signal(world(), "late");
            if (!late_.empty()) { fail(late_); }
            else if (hurried_) { note("Too late for double: the fare pays what the meter says.", 5.0f); }
        }
    }
    if (!paused_ && !over_ && !held_) { cheat(); }
    // On a gamepad B leaves whatever stopped the game, and does nothing else then.
    const bool back = input().wasPressed("Cancel") && (paused_ || mapOpen_);
    if (back) { for (const std::string& key : input().keysOf("Cancel")) { input().swallow(key); } }
    if ((input().wasPressed("Pause") || back) && !over_) { if (mapOpen_) { mapOpen_ = false; enable("MapScreen", false); world().setTimeScale(1.0f); } else { pause(!paused_); } }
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
    // Whoever goes into the river or the lake over his head is not seen again in a chapter of the story; from a free ride he
    // is fished out where he went in. In a car nobody is: that is the car's to say.
    if (Player* one = player(); one != nullptr && !over_ && one->isOnFoot())
    {
        const Vector3 here = one->entity().transform().worldPosition();
        const Character* feet = one->entity().get<Character>();
        if (here.y > City::kWater + 0.3f && feet != nullptr && feet->onGround()) { shore_ = here; }
        if (here.y < City::kWater - 1.4f && Roads::isUnderWater(here))
        {
            Person* person = one->entity().get<Person>();
            const bool lake = here.z < City::kNorth;
            if (!freeRide || person == nullptr) { fail(lake ? "Loon Lake took you, and kept you." : "The Merrow took you, and kept you."); }
            else
            {
                one->entity().transform().setWorldPosition(shore_.value_or(Roads::nearest(here).at()) + Vector3{0.0f, 0.4f, 0.0f});
                person->health = std::max(person->health - 25.0f, 5.0f);
                note(lake ? "Fished out of Loon Lake, wet through." : "Fished out of the Merrow, wet through.", 5.0f);
            }
        }
    }
    show(world().realElapsed());
    if (!skipTo.empty() && !leaving_ && (input().wasPressed("Skip") || input().wasPressed("Pause"))) { leaving_ = true; leave(skipTo, 0.4f); return; }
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
        for (std::size_t i = 1; i < words.size(); ++i) { if (Car* car = carOf(words[i])) { car->race(course_); racers_.push_back(car->entity().handle()); } }
    });
    now("railway", [this](const Words& words) {
        // railway Seconds: puts the clock the trains of the lake country go by to so many seconds after the first of them.
        if (!words.empty()) { trainsAhead_ = static_cast<double>(numberOf(words[0], 0.0f)) - world().time(); }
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
        shown_ = false;
    });
    now("unmark", [this](const Words&) { marked_ = false; });
    // Scenes of the story: the player only watches.
    now("hold", [this](const Words&) { held_ = true; enable("HudBars", true); enable("HudPlay", false); });
    now("free", [this](const Words&) { held_ = false; enable("HudBars", false); enable("HudPlay", true); });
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
    now("clock", [this](const Words& words) {
        // clock Seconds ["What is said when they run out"]: a watch on the window. Without the words the story only
        // hears "late"; with them it ends there. clock 0 puts the watch away.
        clock_ = words.empty() ? 0.0f : numberOf(words[0]);
        late_ = words.size() > 1 ? words[1] : std::string{};
        Sequence::withdraw(world(), "late");
    });
    now("cabto", [this](const Words&) {
        // For a scene that tries the cab by itself: it is put into the street beside the fare that waits, or beside where
        // the fare aboard wants to go, as somebody who drives would have brought it there.
        Player* one = player();
        Car* car = one != nullptr ? one->car() : nullptr;
        const Entity* waits = world().find(rider_);
        if (car == nullptr || fare_ == Fare::None || waits == nullptr) { return; }
        Vector3 to = fare_ == Fare::Hailed ? waits->transform().worldPosition() : fareTo_;
        // Out of the block it lies in, towards the street that is nearest.
        to = Roads::straight(to);
        const int column = Roads::columnOf(to.x);
        const float wide = Roads::columnWide(column);
        const float middleX = Roads::streetX(column) + wide * 0.5f, middleZ = (std::floor(to.z / City::kStepZ) + 0.5f) * City::kStepZ;
        const float aside = (to.x - middleX) / wide, along = (to.z - middleZ) / City::kStepZ;
        if (std::fabs(aside) > std::fabs(along)) { to.x = middleX + (aside > 0.0f ? 1.0f : -1.0f) * (wide * 0.5f - 3.0f); }
        else { to.z = middleZ + (along > 0.0f ? 1.0f : -1.0f) * (City::kStepZ * 0.5f - 3.0f); }
        to = Roads::bend(to);
        to.y = 0.3f;
        car->entity().transform().setWorldPosition(to);
        if (RigidBody* body = car->entity().get<RigidBody>()) { body->velocity = {}; body->angularVelocity = {}; }
    });
    // For the tutorial: somebody was spoken to, a tank was filled, a dead man's gun was taken.
    now("listen", [this](const Words&) { spoke_ = false; });
    now("heard", [this](const Words&) { spoke_ = true; });
    until("spoken", [this](const Words&) { return spoke_; });
    now("fuel", [carOf](const Words& words) { if (Car* car = words.size() > 1 ? carOf(words[0]) : nullptr) { car->fuel = numberOf(words[1], Car::kTank); } });
    until("fuelled", [carOf](const Words& words) { const Car* car = words.empty() ? nullptr : carOf(words[0]); return car == nullptr || car->fuel > Car::kTank - 5.0f; });
    now("strip", [personOf](const Words& words) { if (Person* one = words.empty() ? nullptr : personOf(words[0])) { one->strip(); } });
    until("taken", [personOf](const Words& words) { const Person* one = words.empty() ? nullptr : personOf(words[0]); return one == nullptr || (one->isDead() && one->leaves() == Arm::None); });
    until("arrived", [carOf](const Words& words) { const Car* car = words.empty() ? nullptr : carOf(words[0]); return car == nullptr || car->hasArrived(); });
    // What is done to those in the scene.
    now("give", [this](const Words& words) { if (Player* one = player(); one != nullptr && !words.empty()) { one->give(armOf(words[0]), words.size() > 1 ? static_cast<int>(numberOf(words[1])) : 0); } });
    now("kill", [personOf](const Words& words) { for (const std::string& name : words) { if (Person* one = personOf(name)) { one->hurt(100000.0f, nullptr, one->transform().worldPosition() + Vector3{0.0f, 0.0f, 1.0f}); } } });
    // unwheel Car: every wheel of it is shot off, as two shots at each would do.
    now("unwheel", [carOf](const Words& words) { if (Car* car = words.empty() ? nullptr : carOf(words[0])) { for (std::size_t k = 0; k < 4; ++k) { car->strikeWheel(k); car->strikeWheel(k); } } });
    // shoot Who At: somebody fires what he holds at where something is, as exactly as he can: for trying what a shot does.
    now("shoot", [this, personOf](const Words& words) {
        Person* who = words.size() > 1 ? personOf(words[0]) : nullptr;
        const Entity* at = who != nullptr ? named(words[1]) : nullptr;
        if (at != nullptr) { who->accuracy = 1.0f; who->fire(at->transform().worldPosition()); }
    });
    now("hurt", [this, personOf, carOf](const Words& words) {
        // hurt Name Amount: as if whoever plays had done it, to somebody or to a car.
        const Player* one = player();
        if (words.size() < 2 || one == nullptr) { return; }
        Entity& by = const_cast<Entity&>(one->entity());
        if (Car* car = carOf(words[0])) { car->hurt(numberOf(words[1]), &by); }
        else if (Person* hit = personOf(words[0])) { hit->hurt(numberOf(words[1]), hit == by.get<Person>() ? nullptr : &by, by.transform().worldPosition()); }
    });
    now("heal", [personOf](const Words& words) { if (Person* one = personOf(words.empty() ? std::string{"Player"} : words[0])) { one->health = 100.0f; } });
    now("pay", [this](const Words& words) {
        Progress& progress = world().progress();
        progress.set("money", Studio::JsonValue{progress.number("money") + static_cast<double>(words.empty() ? 0.0f : numberOf(words[0]))});
        playSound(entity(), "CoinSound");
    });
    now("mind", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->become(mindOf(words[1])); } });
    now("arm", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->take(armOf(words[1])); } });
    now("side", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->faction = factionOf(words[1]); } });
    now("talk", [personOf](const Words& words) { if (Person* one = words.size() > 1 ? personOf(words[0]) : nullptr) { one->speak(numberOf(words[1], 3.0f), words.size() > 2 ? std::string_view{words[2]} : std::string_view{}); } });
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
    now("leave", [this](const Words& words) { if (!words.empty()) { leave(words[0], words.size() > 1 ? std::strtof(words[1].c_str(), nullptr) : 0.4f); } });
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

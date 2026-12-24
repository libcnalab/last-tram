// SPDX-License-Identifier: MIT
#include "Player.hpp"

#include "Car.hpp"
#include "FollowCamera.hpp"
#include "Game.hpp"
#include "Rail.hpp"

CNA_GAMEPLAY_COMPONENT(Player, "LastTram.Player")

void Player::describe(ComponentType<Player>& type)
{
    type.field("walkSpeed", &Player::walkSpeed).tooltip("Metres a second.");
    type.field("runSpeed", &Player::runSpeed).tooltip("Metres a second, with the Run key held.");
}

void Player::onStart()
{
    if (Person* person = entity().get<Person>()) { person->faction = Faction::Player; person->mind = Mind::None; person->keep = true; person->walk = "Quick"; if (person->arm == Arm::None) { person->arm = Arm::Fists; } }
    if (FollowCamera* camera = theOnly<FollowCamera>(world())) { camera->lookAlong(headingOf(rotate(transform().world().rotation, {0.0f, 0.0f, 1.0f}))); }
}

Car* Player::car() const
{
    const Entity* found = world().find(car_);
    return found != nullptr ? found->get<Car>() : nullptr;
}

RailCar* Player::ride() const
{
    const Entity* found = world().find(ride_);
    return found != nullptr ? found->get<RailCar>() : nullptr;
}

void Player::give(Arm arm, int rounds)
{
    owned_[static_cast<int>(arm)] = true;
    if (Person* person = entity().get<Person>())
    {
        if (person->arm == arm || person->arm <= Arm::Fists) { person->take(arm); }
        person->spare += rounds;
    }
}

void Player::getIn(Car& car)
{
    Person& person = *entity().get<Person>();
    // Whoever has the wheel is put out, and does not like it.
    if (Person* driver = car.atWheel(); driver != nullptr && driver != &person)
    {
        car.unseat(*driver);
        driver->mind = Mind::Flee;
        driver->hear(transform().worldPosition(), nullptr);
        if (Game* game = theOnly<Game>(world())) { game->crime(2, transform().worldPosition(), "took a car"); }
    }
    person.aim(std::nullopt);
    car.seat(person, 0);
    car.driver = Driver::Player;
    car_ = car.entity().handle();
    // The album of the menu shows what one has driven.
    if (Progress& settings = world().settings(); !settings.flag("driven." + car.model)) { settings.set("driven." + car.model, Studio::JsonValue{true}); (void)settings.save(); }
}

void Player::board(RailCar& car)
{
    // In at the door, and from there on its own feet: where it stood beside the car, brought inside.
    Person& person = *entity().get<Person>();
    const Studio::WorldTransform at = car.transform().world();
    const Vector3 to = rotate(Quaternion{-at.rotation.x, -at.rotation.y, -at.rotation.z, at.rotation.w}, transform().worldPosition() - at.position);
    person.aim(std::nullopt);
    person.take(Arm::Fists);
    person.walkIn(car.entity(), {to.x, car.floor + 0.03f, to.z}, car.aisle, car.halfLength - 0.7f);
    ride_ = car.entity().handle();
}

void Player::getOut()
{
    if (Car* in = car()) { in->unseat(*entity().get<Person>()); }
    car_ = {};
}

void Player::use(Person& person)
{
    // The nearest thing that can be used: something of the story first, then a car.
    const Vector3 here = transform().worldPosition();
    Usable* thing = nullptr;
    float best = 1000.0f;
    world().each<Usable>([&](Usable& one) {
        const float away = flatDistance(one.entity().transform().worldPosition(), here);
        if (away < one.reach && away < best && std::fabs(one.entity().transform().worldPosition().y - here.y) < 2.5f) { best = away; thing = &one; }
    });
    Car* near = nullptr;
    RailCar* stopped = nullptr;
    if (thing == nullptr)
    {
        world().each<RailCar>([&](RailCar& one) { if (one.isStanding() && flatDistance(one.door(), here) < 3.2f && std::fabs(one.door().y - here.y) < 1.6f) { stopped = &one; } });
    }
    if (thing == nullptr && stopped == nullptr)
    {
        best = 2.3f;
        world().each<Car>([&](Car& one) {
            if (one.isWreck() || std::fabs(one.speed()) > 4.0f) { return; }
            const float away = std::min(flatDistance(one.door(true), here), flatDistance(one.door(false), here));
            if (away < best && std::fabs(one.transform().worldPosition().y - here.y) < 1.5f) { best = away; near = &one; }
        });
    }
    prompt_ = thing != nullptr ? thing->prompt : stopped != nullptr ? "Board" : near != nullptr ? "Get in" : std::string{};
    if (!input().wasPressed("Use")) { return; }
    if (thing != nullptr)
    {
        Sequence::signal(world(), thing->signal);
        if (thing->once) { thing->setEnabled(false); }
    }
    else if (stopped != nullptr)
    {
        board(*stopped);
    }
    else if (near != nullptr) { getIn(*near); }
    (void)person;
}

void Player::onUpdate(float elapsed)
{
    Person* person = entity().get<Person>();
    Game* game = theOnly<Game>(world());
    if (person == nullptr || person->isDead()) { prompt_.clear(); return; }
    if (game != nullptr && !game->playerActs()) { person->go({}); person->aim(std::nullopt); prompt_.clear(); return; }
    // Put on a seat by the story, beside somebody who drives: one sits until the story says otherwise.
    if (person->isSeated() && car() == nullptr && ride() == nullptr) { prompt_.clear(); return; }
    if (Car* in = car())
    {
        prompt_ = std::fabs(in->speed()) < 3.0f ? "Get out" : "";
        if (input().wasPressed("Use") && std::fabs(in->speed()) < 3.0f) { getOut(); }
        return;
    }
    if (RailCar* on = ride())
    {
        // One walks about in it as on a pavement, only slower, and steps off where it stands.
        if (person->isInside())
        {
            const FollowCamera* eye = theOnly<FollowCamera>(world());
            const Vector3 front = aheadOf(eye != nullptr ? eye->heading() : person->heading()), side{-front.z, 0.0f, front.x};
            const Vector3 wish = front * input().axis("MoveY") + side * input().axis("MoveX");
            person->go(length(wish) > 0.1f ? normalize(wish) * walkSpeed : Vector3{});
        }
        prompt_ = on->isStanding() ? "Get off" : "";
        if (input().wasPressed("Use") && on->isStanding()) { person->go({}); person->standUp(on->door(), headingOf(on->ahead())); ride_ = {}; }
        return;
    }
    const FollowCamera* camera = theOnly<FollowCamera>(world());
    const float look = camera != nullptr ? camera->heading() : person->heading();
    const Vector3 ahead = aheadOf(look), right{-ahead.z, 0.0f, ahead.x};
    const Vector3 way = ahead * input().axis("MoveY") + right * input().axis("MoveX");
    const float size = std::min(length(way), 1.0f);
    // One runs unless one holds the key that walks, or has said with Caps Lock that one walks. A gun that is drawn is
    // held out; there is no key for taking aim.
    const bool aims = person->arm >= Arm::Pistol;
    if (input().wasPressed("WalkToggle")) { walks_ = !walks_; }
    if (input().wasPressed("Crouch")) { person->crouch(!person->isCrouched()); }
    const float pace = person->isCrouched() ? crouchSpeed : input().isDown("Walk") != walks_ ? walkSpeed : runSpeed;
    person->go(size > 0.1f ? normalize(way) * (size * pace) : Vector3{});
    if (Character* body = entity().get<Character>(); body != nullptr && input().wasPressed("Jump") && body->onGround())
    {
        if (person->isCrouched()) { person->crouch(false); } else { body->jump(3.4f); }
    }

    // What it holds.
    const Arm arms[] = {Arm::Fists, Arm::Pistol, Arm::Shotgun, Arm::Tommy};
    for (int i = 0; i < 4; ++i)
    {
        const char* keys[] = {"Arm1", "Arm2", "Arm3", "Arm4"};
        if (input().wasPressed(keys[i]) && has(arms[i])) { person->take(arms[i]); }
    }
    const float wheel = input().wheel();
    const int turn = input().wasPressed("NextArm") || wheel > 0.0f ? 1 : input().wasPressed("PrevArm") || wheel < 0.0f ? 3 : 0;
    if (turn != 0)
    {
        int at = 0;
        for (int i = 0; i < 4; ++i) { if (arms[i] == person->arm) { at = i; } }
        for (int step = 1; step <= 4; ++step) { const Arm next = arms[(at + step * turn) % 4]; if (has(next)) { person->take(next); break; } }
    }
    if (input().wasPressed("Reload")) { person->reload(); }
    // Put away and drawn again; thrown away for good; and what one has.
    if (input().wasPressed("Holster"))
    {
        if (person->arm != Arm::Fists) { hidden_ = person->arm; person->take(Arm::Fists); }
        else if (hidden_ != Arm::Fists && has(hidden_)) { person->take(hidden_); }
    }
    if (input().wasPressed("Drop") && person->arm >= Arm::Bat)
    {
        owned_[static_cast<int>(person->arm)] = false;
        hidden_ = Arm::Fists;
        person->take(Arm::Fists);
        if (game != nullptr) { game->note("Dropped."); }
    }
    if (input().wasPressed("Inventory") && game != nullptr)
    {
        std::string all = "Fists";
        for (const auto& [arm, name] : {std::pair{Arm::Bat, "a bat"}, std::pair{Arm::Pistol, "a pistol"}, std::pair{Arm::Shotgun, "a shotgun"}, std::pair{Arm::Tommy, "a tommy gun"}}) { if (has(arm)) { all += std::string{", "} + name; } }
        game->note("You carry: " + all + ".", 5.0f);
    }
    if (input().wasPressed("Objectives") && game != nullptr) { game->note(game->goal().empty() ? "Nothing is asked of you." : game->goal(), 6.0f); }
    const Vector3 point = camera != nullptr ? camera->aimPoint() : person->chest() + ahead * 30.0f;
    const bool pulls = person->arm == Arm::Tommy ? input().isDown("Fire") : input().wasPressed("Fire");
    hold_ = std::max(hold_ - elapsed, 0.0f);
    if (pulls)
    {
        if (person->arm >= Arm::Pistol) { hold_ = 0.6f; }
        else { person->face(look); }
        (void)person->fire(point);
    }
    person->aim(aims || hold_ > 0.0f ? std::optional<Vector3>{point} : std::nullopt);
    use(*person);
}

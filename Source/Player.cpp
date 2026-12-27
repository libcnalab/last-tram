// SPDX-License-Identifier: MIT
#include "Player.hpp"

#include "Car.hpp"
#include "FollowCamera.hpp"
#include "Game.hpp"
#include "Keys.hpp"
#include "Rail.hpp"
#include "Service.hpp"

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

void Player::disarm()
{
    for (const Arm arm : {Arm::Bat, Arm::Pistol, Arm::Shotgun, Arm::Tommy}) { owned_[static_cast<int>(arm)] = false; }
    hidden_ = Arm::Fists;
    if (Person* person = entity().get<Person>()) { person->aim(std::nullopt); person->take(Arm::Fists); person->spare = 0; }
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
    person.walkIn(car.entity(), {to.x, car.floor + 0.03f, to.z}, car.aisle, car.halfLength - 0.7f);
    ride_ = car.entity().handle();
}

void Player::walkTo(Car& car)
{
    boarding_ = car.entity().handle();
    boardFor_ = 0.0f;
    pulled_ = {};
    boardSide_ = car.sideOf(transform().worldPosition());
    if (Person* person = entity().get<Person>()) { person->crouch(false); person->aim(std::nullopt); }
}

bool Player::pullsOut(Person& person, Car& from)
{
    // Whoever is on his way out already: when he is through the door he stands in the street, and shows what he is made of.
    if (Entity* held = world().find(pulled_))
    {
        Person* out = held->get<Person>();
        if (out != nullptr && out->isSeated())
        {
            if (out->isSliding()) { return true; }
            from.unseat(*out, pulledTo_);
            out->shaken();
            if (out->faction == Faction::Police || out->faction == Faction::Mob) { out->attack(entity()); }
            // Not everybody lets go of what he has paid for; before a gun nearly everybody does.
            else if (out->faction == Faction::Civilian && person.arm < Arm::Pistol && dice().chance(out->grit)) { out->defend(entity(), from); }
            else { out->flee(transform().worldPosition(), dice().between(7.0f, 12.0f)); }
        }
        pulled_ = {};
        return false;
    }
    Person* driver = from.atWheel();
    if (driver == nullptr || driver == &person || driver->isDead()) { return false; }
    // Out of the door this one stands at, and past him: a pace towards the rear, where the door is not in the way.
    const Vector3 beside = from.door(boardSide_ == 0) - from.ahead() * 1.25f;
    const auto ground = raycast(world(), beside + Vector3{0.0f, 1.0f, 0.0f}, {0.0f, -1.0f, 0.0f}, 3.0f, &from.entity());
    pulledTo_ = ground ? Vector3{beside.x, ground->point.y, beside.z} : beside;
    pulled_ = driver->entity().handle();
    from.swing(boardSide_, 1.6f);
    driver->slideOut(pulledTo_);
    if (Game* game = theOnly<Game>(world())) { game->crime(2, transform().worldPosition(), "took a car"); }
    // Those with him do not stay to see who drives on: out by the other door, and at the thief or away.
    for (Person* rider : from.riders())
    {
        if (rider == driver || rider == &person || rider->faction == Faction::Friends) { continue; }
        from.unseat(*rider, from.door(boardSide_ != 0));
        if (rider->faction == Faction::Police || rider->faction == Faction::Mob) { rider->attack(entity()); }
        else { rider->flee(transform().worldPosition(), dice().between(7.0f, 12.0f)); }
    }
    return true;
}

bool Player::gettingIn(Person& person, float elapsed)
{
    const Entity* found = world().find(boarding_);
    Car* to = found != nullptr ? found->get<Car>() : nullptr;
    if (to == nullptr) { boarding_ = {}; return false; }
    const Vector3 here = transform().worldPosition(), place = to->door(boardSide_ == 0);
    const float away = flatDistance(place, here);
    // It drove off, it went up, or something has come between: then one stays where one is.
    if (to->isWreck() || std::fabs(to->speed()) > 4.0f || away > 6.0f) { boarding_ = {}; person.go({}); return false; }
    prompt_.clear();
    boardFor_ += elapsed;
    to->hold(0.4f);
    if (away < 1.7f || boardFor_ > 0.8f) { to->swing(boardSide_, 0.7f); }
    // As far as to the open door, and not for ever: a wall may stand there. Then it is in from where it stands.
    const bool there = away < 0.35f || boardFor_ > 1.5f;
    person.go(there ? Vector3{} : normalize(flat(place - here)) * std::clamp(away * 5.0f, 1.2f, runSpeed));
    if (!there || to->leafAt(boardSide_) < 0.65f) { return true; }
    if (pullsOut(person, *to)) { return true; }
    boarding_ = {};
    getIn(*to);
    return true;
}

void Player::getOut()
{
    if (Car* in = car()) { in->unseat(*entity().get<Person>()); }
    car_ = {};
    leaving_ = 0.0f;
    thrown_.reset();
}

bool Player::isHadOut(Person& by, int side)
{
    Car* in = car();
    Person& person = *entity().get<Person>();
    if (in == nullptr || leaving_ > 0.0f || person.isSliding() || person.isDead()) { return false; }
    leaving_ = 0.55f;
    in->hold(1.2f);
    in->swing(side, 1.4f);
    // Past whoever pulls, towards the rear, where the door is not in the way.
    thrown_ = in->door(side == 0) - in->ahead() * 1.3f;
    const auto ground = raycast(world(), *thrown_ + Vector3{0.0f, 1.0f, 0.0f}, {0.0f, -1.0f, 0.0f}, 3.0f, &in->entity());
    if (ground) { thrown_->y = ground->point.y; }
    person.aim(std::nullopt);
    person.slideOut(*thrown_);
    by.act("Punch");
    return true;
}

void Player::stepOut()
{
    Car* in = car();
    if (in == nullptr) { car_ = {}; return; }
    Person& person = *entity().get<Person>();
    // The door first, then out of it: `onUpdate` puts him on his feet when he has come through.
    if (leaving_ <= 0.0f)
    {
        leaving_ = 0.55f;
        in->hold(0.9f);
        const Vector3 middle = in->transform().worldPosition() + Vector3{0.0f, 0.9f, 0.0f}, way = flat(in->door(true) - middle);
        const bool wall = raycast(world(), middle, normalize(way), length(way) + 0.3f, &in->entity()).has_value();
        in->swing(wall ? 1 : 0, 1.0f);
        person.slideOut(in->door(!wall));
    }
}

void Player::leaveDoor()
{
    for (EntityHandle* one : {&entering_, &behind_})
    {
        if (const Entity* at = world().find(*one)) { if (const Door* door = at->get<Door>()) { door->open(0.0f); } }
        *one = {};
    }
    if (Entity* dark = world().find("HudDark")) { dark->setEnabled(false); }
}

void Player::lightRoom()
{
    const bool under = transform().worldPosition().y < -25.0f;  // The tunnel under the river is not so deep.
    if (under == outside_.has_value()) { return; }
    Studio::SceneEnvironment air = world().environment();
    if (under)
    {
        outside_ = air;
        air.environmentIntensity = std::min(air.environmentIntensity, 0.2f);  // Not none: it is what light the walls throw back.
        air.lightsPerSurface = 5;  // Its walls are lit by all of its lamps. There is little else to be drawn.
        air.glow = 1.0f;
        air.fogEnabled = false;
    }
    else
    {
        const float wet = air.wetness;  // It may have rained meanwhile.
        air = *outside_;
        air.wetness = wet;
        outside_.reset();
    }
    world().setEnvironment(air);
    if (Entity* sun = world().find("Sun")) { if (Light* light = sun->get<Light>()) { light->setEnabled(!under); } }
    if (Entity* town = world().find("Town Sound"))
    {
        if (AudioSource* sound = town->get<AudioSource>())
        {
            if (under) { townHeard_ = sound->volume; }
            sound->volume = under ? townHeard_ * 0.2f : townHeard_;
        }
    }
}

bool Player::goingIn(Person& person, float elapsed)
{
    constexpr float kOpens = 0.5f, kDark = 0.55f, kThrough = 0.9f, kLight = 0.35f, kShuts = 0.7f;  // Seconds.
    const auto doorOf = [this](EntityHandle which) { const Entity* at = world().find(which); return at != nullptr ? at->get<Door>() : nullptr; };
    const auto darken = [this](float share) {
        Entity* dark = world().find("HudDark");
        if (dark == nullptr) { return; }
        dark->setEnabled(share > 0.0f);
        if (UiImage* image = dark->get<UiImage>()) { image->color.a = static_cast<std::uint8_t>(std::lround(std::clamp(share, 0.0f, 1.0f) * 255.0f)); }
    };
    doorFor_ += elapsed;
    if (const Door* door = doorOf(entering_))
    {
        prompt_.clear();
        // Up to the threshold, and no further: the house behind it is a block, and the room is somewhere else.
        const Studio::WorldTransform place = door->entity().transform().world();
        const Vector3 way = flat(place.position + rotate(place.rotation, {0.0f, 0.0f, 0.65f}) - transform().worldPosition());
        person.go(length(way) > 0.15f ? normalize(way) * std::min(length(way) * 4.0f, 2.0f) : Vector3{});
        person.face(headingOf(length(way) > 0.6f ? way : rotate(place.rotation, {0.0f, 0.0f, -1.0f})));
        // The picture comes round behind whoever goes, or one would see no more than a face that waits.
        if (FollowCamera* camera = theOnly<FollowCamera>(world()))
        {
            const float to = headingOf(rotate(place.rotation, {0.0f, 0.0f, -1.0f})), off = std::remainder(to - camera->heading(), 6.2831853f);
            camera->lookAlong(camera->heading() + off * (1.0f - std::exp(-4.0f * elapsed)));
        }
        // It opens for one who stands before it, or who cannot come nearer.
        if (doorFor_ < 0.0f && length(way) < 0.45f) { doorFor_ = 0.0f; }
        if (doorFor_ >= 0.0f && doorFor_ - elapsed < 0.0f) { playSound(door->entity(), "DoorSound"); }
        door->open(doorFor_ / kOpens);
        darken((doorFor_ - kDark) / (kThrough - kDark));
        if (doorFor_ < kThrough) { return true; }
        door->open(0.0f);
        entering_ = {};
        person.go({});
        const Entity* at = world().find(door->to);
        if (at == nullptr) { darken(0.0f); return false; }
        // Where it leads, turned as what stands there is turned; and the picture looks the same way.
        const Studio::WorldTransform there = at->transform().world();
        transform().setWorldPosition(there.position);
        const float heading = headingOf(rotate(there.rotation, {0.0f, 0.0f, 1.0f}));
        person.face(heading);
        transform().rotation = turned(heading);
        if (FollowCamera* camera = theOnly<FollowCamera>(world())) { camera->lookAlong(heading); }
        // The other side of the same door falls shut behind whoever has come through it.
        float nearest = 3.0f;
        world().each<Door>([&](Door& one) {
            const float away = length(one.entity().transform().worldPosition() - there.position);
            if (away < nearest) { nearest = away; behind_ = one.entity().handle(); }
        });
        doorFor_ = 0.0f;
        if (const Door* other = doorOf(behind_)) { other->open(1.0f); }
        return true;
    }
    if (const Door* door = doorOf(behind_))
    {
        darken(1.0f - doorFor_ / kLight);
        door->open(1.0f - doorFor_ / kShuts);
        if (doorFor_ < kShuts) { return doorFor_ < kLight; }
        playSound(door->entity(), "DoorSound");
        leaveDoor();
    }
    return false;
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
    // A door, into a room or out of it.
    Door* door = nullptr;
    if (thing == nullptr)
    {
        float nearest = 1000.0f;
        world().each<Door>([&](Door& one) {
            const Vector3 there = one.entity().transform().worldPosition();
            const float away = flatDistance(there, here);
            if (away < one.reach && away < nearest && std::fabs(there.y - here.y) < 2.5f) { nearest = away; door = &one; }
        });
    }
    if (door != nullptr)
    {
        prompt_ = door->prompt;
        if (input().wasPressed("Use"))
        {
            leaveDoor();
            entering_ = door->entity().handle();
            doorFor_ = -1.2f;  // As long as it may take to walk up to it: see `goingIn`.
            person.aim(std::nullopt);
        }
        return;
    }
    // Then a counter where something is sold, if one needs what it sells.
    Game* game = theOnly<Game>(world());
    Service* shop = thing == nullptr && game != nullptr ? game->serviceAt(here, false) : nullptr;
    const std::string sold = shop != nullptr ? game->offer(*shop) : std::string{};
    if (sold.empty()) { shop = nullptr; }
    // Somebody who lies there with a gun; somebody who stands there and can be spoken to.
    Person* fallen = nullptr;
    Person* met = nullptr;
    if (thing == nullptr && shop == nullptr)
    {
        float nearest = 1.9f, close = 2.2f;
        world().each<Person>([&](Person& one) {
            if (&one == &person || one.isSeated() || std::fabs(one.transform().worldPosition().y - here.y) > 1.5f) { return; }
            const float away = flatDistance(one.transform().worldPosition(), here);
            if (one.leaves() != Arm::None && away < nearest) { nearest = away; fallen = &one; }
            if (!one.isDead() && away < close && (one.faction == Faction::Civilian || one.faction == Faction::Police || one.faction == Faction::Mob) && (one.mind == Mind::Stroll || one.mind == Mind::Stand || one.mind == Mind::Pace) && !one.keep) { close = away; met = &one; }
        });
    }
    if (fallen != nullptr) { met = nullptr; }
    if (thing == nullptr && shop == nullptr && fallen == nullptr && met == nullptr)
    {
        world().each<RailCar>([&](RailCar& one) { if (one.isStanding() && flatDistance(one.door(), here) < 3.2f && std::fabs(one.door().y - here.y) < 1.6f) { stopped = &one; } });
    }
    if (thing == nullptr && shop == nullptr && fallen == nullptr && met == nullptr && stopped == nullptr)
    {
        best = 2.3f;
        world().each<Car>([&](Car& one) {
            if (one.isWreck() || std::fabs(one.speed()) > 4.0f) { return; }
            const float away = std::min(flatDistance(one.door(true), here), flatDistance(one.door(false), here));
            if (away < best && std::fabs(one.transform().worldPosition().y - here.y) < 1.5f) { best = away; near = &one; }
        });
    }
    constexpr const char* kTake[] = {"", "", "Take the bat", "Take the pistol", "Take the shotgun", "Take the tommy gun"};
    // A car that stands beside somebody is got into; to talk, one stands before them with no car at hand.
    if (met != nullptr)
    {
        world().each<Car>([&](Car& one) { if (!one.isWreck() && std::fabs(one.speed()) < 4.0f && std::min(flatDistance(one.door(true), here), flatDistance(one.door(false), here)) < 1.2f) { near = &one; } });
        if (near != nullptr) { met = nullptr; }
    }
    // A car that stands at the kerb with nobody in it is shut: its door is forced by holding the button, the longer the
    // better the car. Letting go begins again.
    const bool shut = near != nullptr && near->locked && near->atWheel() == nullptr && thing == nullptr && shop == nullptr && fallen == nullptr && stopped == nullptr;
    if (shut)
    {
        float need = 1.6f;
        for (const Stock::CarModel& model : Stock::kCars) { if (near->model == model.name) { need = 1.0f + model.topSpeed / 25.0f; } }
        // A make one has sat in opens in that time; one that is new to one takes two and a half times as long, once.
        const bool known = world().settings().flag("driven." + near->model) || near->model == "Marlow";
        if (!known) { need *= 2.5f; }
        pick_ = input().isDown("Use") ? pick_ + world().realElapsed() : 0.0f;
        prompt_ = known ? "Hold, to force the door" : "Hold, to force the door: a make you do not know yet";
        if (pick_ > 0.0f) { bar_ = std::min(pick_ / need, 1.0f); }
        if (pick_ >= need)
        {
            pick_ = 0.0f;
            near->locked = false;
            if (game != nullptr) { game->crime(2, here, "took a car"); }
            walkTo(*near);
        }
        return;
    }
    pick_ = 0.0f;
    prompt_ = thing != nullptr ? thing->prompt : shop != nullptr ? sold : fallen != nullptr ? kTake[static_cast<int>(fallen->leaves())] : met != nullptr ? "Talk" : stopped != nullptr ? "Board" : near != nullptr ? "Get in" : std::string{};
    if (!input().wasPressed("Use")) { return; }
    if (thing != nullptr)
    {
        Sequence::signal(world(), thing->signal);
        if (thing->once) { thing->setEnabled(false); }
    }
    else if (shop != nullptr) { game->buy(*shop); }
    else if (fallen != nullptr)
    {
        // What he had, and what was in it.
        const Arm found = fallen->leaves();
        give(found, found == Arm::Tommy ? 50 : found == Arm::Shotgun ? 6 : 14);
        fallen->strip();
        playSound(entity(), "Reload");
    }
    else if (met != nullptr && game != nullptr) { game->chat(*met, person); }
    else if (stopped != nullptr)
    {
        board(*stopped);
    }
    else if (near != nullptr) { walkTo(*near); }
    (void)person;
}

void Player::arms(Person& personRef, Game* game, const FollowCamera* camera, float elapsed, bool seated)
{
    Person* person = &personRef;
    const float look = camera != nullptr ? camera->heading() : person->heading();
    const Vector3 ahead = aheadOf(look);
    const bool aims = person->arm >= Arm::Pistol && !seated;
    // What it holds.
    const Arm arms[] = {Arm::Fists, Arm::Pistol, Arm::Shotgun, Arm::Tommy};
    for (int i = 0; i < 4; ++i)
    {
        const char* keys[] = {"Arm1", "Arm2", "Arm3", "Arm4"};
        if (!input().wasPressed(keys[i])) { continue; }
        // Before somebody who waits to be asked something the same keys are the questions.
        if (game != nullptr && game->isAsking()) { game->ask(i); }
        else if (has(arms[i])) { person->take(arms[i]); }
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
    // From a car or a train one shoots where the picture looks, through whatever one sits in; and only with a gun.
    const Vector3 point = camera == nullptr ? person->chest() + ahead * 30.0f : seated ? camera->aimFar() : camera->aimPoint();
    // A blow with the fists or a bat is wound up by holding the button, and struck when it is let go: the longer, up to
    // a second, the harder. A gun fires when the button goes down; a tommy gun as long as it is down.
    // The trigger of a gamepad fires as well, but not at the wheel, where it is the gas.
    const bool trigger = car() == nullptr, holds = input().isDown("Fire") || (trigger && input().isDown("Trigger"));
    bool pulls = person->arm == Arm::Tommy ? holds : input().wasPressed("Fire") || (trigger && input().wasPressed("Trigger"));
    if (person->arm <= Arm::Bat && !seated)
    {
        pulls = false;
        if (holds) { winding_ = true; wind_ = std::min(wind_ + elapsed, 1.0f); bar_ = wind_; }
        else if (winding_) { winding_ = false; person->windUp(1.0f + 1.5f * wind_); wind_ = 0.0f; pulls = true; }
    }
    else { winding_ = false; wind_ = 0.0f; }
    hold_ = std::max(hold_ - elapsed, 0.0f);
    if (pulls && !(seated && person->arm < Arm::Pistol))
    {
        if (person->arm >= Arm::Pistol) { hold_ = 0.6f; }
        else { person->face(look); }
        if (person->fire(point) && person->arm >= Arm::Pistol)
        {
            if (FollowCamera* felt = theOnly<FollowCamera>(world())) { felt->feel(person->arm == Arm::Shotgun ? 0.9f : person->arm == Arm::Tommy ? 0.45f : 0.55f, 0.4f, person->arm == Arm::Shotgun ? 0.2f : 0.1f); }
        }
    }
    person->aim(aims || hold_ > 0.0f ? std::optional<Vector3>{point} : std::nullopt);
}

void Player::onUpdate(float elapsed)
{
    Person* person = entity().get<Person>();
    Game* game = theOnly<Game>(world());
    bar_ = -1.0f;
    lightRoom();
    const bool inDoor = world().find(entering_) != nullptr || world().find(behind_) != nullptr;
    if (person == nullptr || person->isDead()) { if (inDoor) { leaveDoor(); } prompt_.clear(); return; }
    if (game != nullptr && !game->playerActs()) { if (inDoor) { leaveDoor(); } person->go({}); person->aim(std::nullopt); prompt_.clear(); return; }
    if (inDoor && goingIn(*person, elapsed)) { return; }
    // On a gamepad the four ways of the D-pad are the questions, as long as somebody waits for one, and nothing else.
    for (int i = 0; i < 4 && game != nullptr && game->isAsking(); ++i)
    {
        const std::string way = "Ask" + std::to_string(i + 1);
        if (!input().wasPressed(way)) { continue; }
        for (const std::string& key : input().keysOf(way)) { input().swallow(key); }
        game->ask(i);
    }
    // Put on a seat by the story, beside somebody who drives: one sits until the story says otherwise.
    if (person->isSeated() && car() == nullptr && ride() == nullptr) { prompt_.clear(); return; }
    if (world().find(boarding_) != nullptr && gettingIn(*person, elapsed)) { return; }
    // Under water no door opens.
    if (const Car* in = car(); in != nullptr && in->isDrowned()) { leaving_ = 0.0f; prompt_.clear(); return; }
    if (Car* in = car(); in != nullptr && leaving_ > 0.0f)
    {
        prompt_.clear();
        leaving_ -= elapsed;
        if (leaving_ > 0.0f) { return; }
        leaving_ = 0.0f;
        in->unseat(*person, thrown_);
        car_ = {};
        if (thrown_)
        {
            person->hurt(12.0f, nullptr, in->transform().worldPosition());
            if (FollowCamera* camera = theOnly<FollowCamera>(world())) { camera->shake(0.8f); }
        }
        thrown_.reset();
        return;
    }
    leaving_ = 0.0f;
    if (Car* in = car())
    {
        // At a pump or before a garage, standing, the key buys what is sold there; anywhere else it gets one out.
        const bool slow = std::fabs(in->speed()) < 3.0f && !person->isSliding();  // Nor before one sits.
        Service* shop = slow && game != nullptr ? game->serviceAt(in->transform().worldPosition(), true) : nullptr;
        const std::string sold = shop != nullptr ? game->offer(*shop) : std::string{};
        prompt_ = !sold.empty() ? sold : slow ? "Get out" : "";
        if (input().wasPressed("Use") && slow) { if (!sold.empty()) { game->buy(*shop); } else { stepOut(); return; } }
        if (car() != nullptr) { arms(*person, game, theOnly<FollowCamera>(world()), elapsed, true); }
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
        if (input().wasPressed("Use") && on->isStanding()) { person->go({}); person->standUp(on->door(), headingOf(on->ahead())); ride_ = {}; return; }
        arms(*person, game, theOnly<FollowCamera>(world()), elapsed, true);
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

    arms(*person, game, camera, elapsed, false);
    use(*person);
}

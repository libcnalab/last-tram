// SPDX-License-Identifier: MIT
#include "Car.hpp"

#include "Game.hpp"
#include "Person.hpp"
#include "Player.hpp"
#include "Weather.hpp"
#include "Rail.hpp"
#include "Railway.hpp"

CNA_GAMEPLAY_COMPONENT(Car, "LastTram.Car")

void Car::describe(ComponentType<Car>& type)
{
    type.field("model", &Car::model).tooltip("Marlow, Lark, Comet, Regent, Cab, Patrol, Hauler or Parcel.");
    type.field("health", &Car::health);
    type.enumField("driver", &Car::driver, {{"None", Driver::None}, {"Player", Driver::Player}, {"Traffic", Driver::Traffic}, {"Police", Driver::Police}, {"Script", Driver::Script}, {"Chase", Driver::Chase}});
    type.field("cruise", &Car::cruise).tooltip("Metres a second, when the town drives it.");
    type.field("fuel", &Car::fuel).tooltip("Litres in the tank, of fifty.");
    type.field("dented", &Car::dented).tooltip("How much of it is pushed in, all four sides together.");
    type.field("locked", &Car::locked).tooltip("Its doors are shut: who wants it has to force one.");
}

void Car::onStart()
{
    for (const Stock::CarModel& known : Stock::kCars) { if (model == known.name) { length_ = known.length; } }
    for (const Entity* child : entity().children()) { if (const Wheel* wheel = child->get<Wheel>()) { grips_.push_back(wheel->grip); radii_.push_back(wheel->radius); drives_.push_back(wheel->driven); tyres_.push_back(0); } }
}

bool Car::shotAtWheel(const Vector3& from, const Vector3& way, float reach, Vector3& where)
{
    if (blown_ || flatDistance(transform().worldPosition(), from) > reach + 4.0f) { return false; }
    std::size_t at = 0, found = tyres_.size();
    float best = reach;
    Entity* node = nullptr;
    for (Entity* child : entity().children())
    {
        if (child->get<Wheel>() == nullptr) { continue; }
        const std::size_t index = at++;
        if (index >= tyres_.size() || tyres_[index] >= 2) { continue; }
        const Vector3 centre = child->transform().worldPosition();
        const float along = dot(centre - from, way);
        if (along <= 0.0f || along >= best || length(centre - (from + way * along)) > std::fabs(radii_[index]) + 0.03f) { continue; }
        best = along;
        found = index;
        node = child;
    }
    if (node == nullptr) { return false; }
    where = from + way * best;
    strikeWheel(found);
    return true;
}

void Car::strikeWheel(std::size_t found)
{
    Entity* node = nullptr;
    std::size_t at = 0;
    for (Entity* child : entity().children()) { if (child->get<Wheel>() != nullptr && at++ == found) { node = child; } }
    if (node == nullptr || found >= tyres_.size() || tyres_[found] >= 2) { return; }
    Wheel& wheel = *node->get<Wheel>();
    Game* told = driver == Driver::Player ? theOnly<Game>(world()) : nullptr;
    if (tyres_[found] == 0)
    {
        // Flat, it holds a third of what it held, and the car pulls to that side.
        tyres_[found] = 1;
        holdRoad();
        if (told != nullptr) { told->note("A tyre is shot flat. A garage puts a new one on.", 5.0f); }
        return;
    }
    // Off: the car comes down on its brake drum, which holds nothing, and the wheel goes its own way down the street.
    tyres_[found] = 2;
    holdRoad();
    wheel.radius = radii_[found] * 0.55f;
    wheel.driven = false;  // A drum that turns on the stones drives nothing.
    const Vector3 centre = node->transform().worldPosition(), out = normalize(flat(centre - transform().worldPosition()));
    for (Entity* rim : node->children())
    {
        const ModelRenderer* shown = rim->get<ModelRenderer>();
        if (shown == nullptr || !rim->isEnabled()) { continue; }
        Entity& loose = world().createEntity("Loose Wheel");
        loose.transform().position = centre + out * 0.25f;
        loose.transform().rotation = rim->transform().world().rotation;
        ModelRenderer& copy = loose.add<ModelRenderer>();
        copy.model = shown->model;
        copy.drawDistance = 120.0f;
        loose.add<SphereCollider>().radius = std::fabs(radii_[found]) * 0.92f;
        RigidBody& body = loose.add<RigidBody>();
        body.mass = 18.0f;
        const RigidBody* own = entity().get<RigidBody>();
        body.velocity = (own != nullptr ? own->velocity : Vector3{}) + out * 2.6f + Vector3{0.0f, 2.2f, 0.0f};
        lieFor(loose, 30.0f);
        rim->setEnabled(false);
    }
    playSound(entity(), "Crash");
    if (told != nullptr) { told->note(wheelsOff() >= 3 ? "The car is down on its drums: it goes nowhere." : "A wheel is shot off. A garage puts a new one on.", 5.0f); }
}

void Car::holdRoad()
{
    // A flat tyre holds a third of what it held, and a bare drum nothing to speak of; on a wet street every one holds less.
    constexpr float kHolds[] = {1.0f, 0.35f, 0.08f};
    std::size_t at = 0;
    for (Entity* child : entity().children())
    {
        Wheel* wheel = child->get<Wheel>();
        if (wheel == nullptr || at >= grips_.size()) { continue; }
        wheel->grip = grips_[at] * kHolds[std::clamp(tyres_[at], 0, 2)] * (1.0f - 0.3f * wet_);
        ++at;
    }
}

void Car::mend()
{
    health = 100.0f;
    leaking_ = false;
    if (shattered_)
    {
        shattered_ = false;
        glaze();
    }
    for (float& one : dents_) { one = 0.0f; }
    showDents();
    std::size_t at = 0;
    for (Entity* child : entity().children())
    {
        Wheel* wheel = child->get<Wheel>();
        if (wheel == nullptr || at >= grips_.size()) { continue; }
        wheel->radius = radii_[at];
        wheel->driven = drives_[at];
        tyres_[at++] = 0;
        for (Entity* rim : child->children()) { if (rim->get<ModelRenderer>() != nullptr) { rim->setEnabled(true); } }
    }
    holdRoad();
}

void Car::dent(const Vector3& lostHere, float lost)
{
    // What the car lost in speed, as the car itself has it: lost towards its back, it ran into something with its
    // front; towards its right, something came at it from the left.
    const int where = std::fabs(lostHere.z) >= std::fabs(lostHere.x) ? (lostHere.z > 0.0f ? 0 : 1) : (lostHere.x > 0.0f ? 2 : 3);
    dents_[where] = std::min(dents_[where] + (lost - 2.0f) / 11.0f, 1.0f);
    // A front that is pushed in far enough has no lamps left.
    showDents();
}

void Car::showDents()
{
    constexpr const char* kForms[] = {"Front", "Rear", "Left", "Right"};
    dented = dents_[0] + dents_[1] + dents_[2] + dents_[3];
    if (ModelAnimation* body = entity().get<ModelAnimation>()) { for (int k = 0; k < 4; ++k) { body->setShape(kForms[k], dents_[k]); } }
}

int Car::gear() const
{
    const Vehicle* vehicle = entity().get<Vehicle>();
    return vehicle != nullptr ? vehicle->gear() : 0;
}

float Car::speed() const
{
    const Vehicle* vehicle = entity().get<Vehicle>();
    return vehicle != nullptr ? vehicle->speed() : 0.0f;
}

Person* Car::atWheel() const
{
    const Entity* who = world().find(wheel_);
    return who != nullptr ? who->get<Person>() : nullptr;
}

std::vector<Person*> Car::riders() const
{
    std::vector<Person*> inside;
    for (const char* place : {"Seat", "Seat2", "Seat3"})
    {
        const Entity* seat = childOf(entity(), place);
        if (seat == nullptr) { continue; }
        for (Entity* one : seat->children()) { if (Person* person = one->get<Person>(); person != nullptr && !person->isDead()) { inside.push_back(person); } }
    }
    return inside;
}

Vector3 Car::door(bool left) const
{
    const Entity* place = childOf(entity(), left ? "Door" : "Door2");
    return place != nullptr ? place->transform().worldPosition() : transform().worldPosition();
}

void Car::seat(Person& who, int place)
{
    Entity* at = childOf(entity(), place == 0 ? "Seat" : place == 1 ? "Seat2" : "Seat3");
    if (at == nullptr) { at = childOf(entity(), "Seat2"); }
    if (at == nullptr) { return; }
    // Through the door he stands at. Whoever is put into a car as it is made was never outside of it.
    const bool stood = !grips_.empty() && flatDistance(who.transform().worldPosition(), at->transform().worldPosition()) < 3.0f;
    if (stood) { swing(sideOf(who.transform().worldPosition()), 0.45f); }
    who.sitIn(*at, place == 0);
    if (place == 0) { wheel_ = who.entity().handle(); }
}

int Car::sideOf(const Vector3& place) const
{
    const Vector3 f = ahead(), r{-f.z, 0.0f, f.x};
    return dot(place - transform().worldPosition(), r) < 0.0f ? 0 : 1;
}

void Car::swing(int side, float seconds)
{
    if (blown_ || side < 0 || side > 1) { return; }
    if (leaf_[side] <= 0.0f && swing_[side] <= 0.0f) { playSound(entity(), "DoorSound"); }
    swing_[side] = std::max(swing_[side], seconds);
}

void Car::leaves(float elapsed)
{
    hold_ = std::max(hold_ - elapsed, 0.0f);
    for (int side = 0; side < 2; ++side)
    {
        swing_[side] = std::max(swing_[side] - elapsed, 0.0f);
        const float was = leaf_[side];
        leaf_[side] = approach(was, swing_[side] > 0.0f && !blown_ ? 1.0f : 0.0f, elapsed * 3.2f);
        if (was > 0.0f && leaf_[side] <= 0.0f) { playSound(entity(), "DoorSound"); }
    }
    const bool apart = leaf_[0] > 0.0f || leaf_[1] > 0.0f;
    if (!apart && !apart_) { return; }
    ModelRenderer* body = entity().get<ModelRenderer>();
    const Entity* without = childOf(entity(), "Body Open");
    const ModelRenderer* other = without != nullptr ? without->get<ModelRenderer>() : nullptr;
    if (body == nullptr || other == nullptr) { return; }
    if (apart != apart_)
    {
        apart_ = apart;
        if (apart) { whole_ = body->model; body->model = other->model; } else { body->model = whole_; }
    }
    for (int side = 0; side < 2; ++side)
    {
        Entity* leaf = childOf(entity(), side == 0 ? "Leaf L" : "Leaf R");
        if (leaf == nullptr) { continue; }
        leaf->setEnabled(apart);
        // Open it stands a little less than square to the car; it starts and comes to rest softly.
        const float share = leaf_[side] * leaf_[side] * (3.0f - 2.0f * leaf_[side]);
        leaf->transform().rotation = turned((side == 0 ? -1.15f : 1.15f) * share);
        if (ModelRenderer* shown = leaf->get<ModelRenderer>()) { shown->partMaterials = body->partMaterials; }
    }
}

void Car::unseat(Person& who, const std::optional<Vector3>& at)
{
    const bool wasDriver = who.entity().handle() == wheel_;
    if (wasDriver) { wheel_ = {}; }
    // The driver's side first; the other when a wall is there.
    const Vector3 middle = transform().worldPosition() + Vector3{0.0f, 0.9f, 0.0f};
    Vector3 place = at.value_or(door(wasDriver));
    if (!at)
    {
        // Nor where somebody stands who has just got out: two in one place are in each other's way for good.
        const auto isFree = [&](const Vector3& there) {
            const Vector3 way = flat(there - middle);
            if (raycast(world(), middle, normalize(way), length(way) + 0.3f, &entity())) { return false; }
            bool alone = true;
            world().each<Person>([&](const Person& other) { alone = alone && (&other == &who || other.isSeated() || flatDistance(other.transform().worldPosition(), there) > 0.7f); });
            return alone;
        };
        const Vector3 back = ahead() * -1.1f;
        const std::array<Vector3, 4> places{door(wasDriver), door(!wasDriver), door(wasDriver) + back, door(!wasDriver) + back};
        const auto found = std::ranges::find_if(places, isFree);
        place = found != places.end() ? *found : places[1];
    }
    swing(sideOf(place), 0.5f);
    const auto ground = raycast(world(), place + Vector3{0.0f, 1.0f, 0.0f}, {0.0f, -1.0f, 0.0f}, 3.0f, &entity());
    if (ground) { place.y = ground->point.y; }
    who.standUp(place, headingOf(ahead()));
    if (wasDriver && driver == Driver::Player) { driver = Driver::None; }
}

void Car::hurt(float amount, Entity* by)
{
    const bool was = isWreck();
    health -= amount;
    // Those inside sit behind tin and glass, not armour: a shot at the car finds one of them as often as not, a hard
    // knock shakes them all, and when the car is done for none of them gets out unhurt.
    const std::vector<Person*> inside = riders();
    const Vector3 from = by != nullptr ? by->transform().worldPosition() : transform().worldPosition() + ahead() * 2.0f;
    if (by != nullptr && !inside.empty() && dice().chance(0.5f)) { inside[static_cast<std::size_t>(dice().below(static_cast<int>(inside.size())))]->hurt(amount * 2.0f, by, from); }
    else if (by == nullptr && amount > 10.0f) { for (Person* one : inside) { one->hurt(amount * 0.6f, nullptr, from); } }
    if (isWreck() && !was)
    {
        playSound(entity(), "Crash");
        for (Person* one : inside) { if (!one->isDead()) { one->hurt(40.0f, by, from); } }
        // Nobody stays in a car that is done for, but whoever plays, who decides that alone.
        for (Person* one : riders())
        {
            if (one->faction == Faction::Player) { continue; }
            unseat(*one);
            if (one->faction == Faction::Civilian) { one->flee(transform().worldPosition(), 12.0f); }
            else if (by != nullptr && one->mind != Mind::None) { if (const Person* shooter = by->get<Person>(); shooter != nullptr && one->isFoeOf(*shooter)) { one->attack(*by); } }
        }
    }
    // A shot goes through glass more often than through anything else of a car, and the glass shows it.
    if (by != nullptr && !shattered_ && !isWreck() && dice().chance(0.4f))
    {
        shattered_ = true;
        glaze();
        playSound(entity(), "Glass");
    }
    // A shot now and then finds the tank, and what is in it runs out on the road.
    if (by != nullptr && !leaking_ && !isWreck() && dice().chance(0.12f))
    {
        leaking_ = true;
        if (Game* told = theOnly<Game>(world()); told != nullptr && driver == Driver::Player) { told->note("The tank is hit: the petrol is running out. A garage mends it.", 6.0f); }
    }
    // Shot to pieces, the petrol catches: it burns for a moment, and then it goes up. A car that was only driven
    // into a wall does not; it is a wreck and stays one.
    if (isWreck() && by != nullptr && !blown_ && fuse_ <= 0.0f)
    {
        fuse_ = 1.8f;
        wrecker_ = by->handle();
    }
}

void Car::sink(float step)
{
    constexpr float kSeats = 0.8f, kSinks = 1.3f;  // Metres of water at which those inside have it over the seats; metres a second it goes down.
    const Vector3 here = transform().worldPosition();
    RigidBody* body = entity().get<RigidBody>();
    if (body == nullptr || !Roads::isUnderWater(here)) { wetted_ = false; return; }
    const float deep = City::kWater - here.y;
    if (!wetted_ && deep > 0.15f && length(body->velocity) > 3.0f)
    {
        wetted_ = true;
        playSound(entity(), "Splash");
        const float hard = std::min(length(body->velocity) / 14.0f, 1.0f);
        Entity& made = world().createEntity("Splash");
        made.transform().position = Vector3{here.x, City::kWater + 0.05f, here.z} + flat(body->velocity) * 0.12f;
        ParticleEmitter& spray = made.add<ParticleEmitter>();
        spray.rate = 0.0f;
        spray.burst = 60 + static_cast<int>(80.0f * hard);
        spray.duration = 0.05f;
        spray.removeWhenDone = true;
        spray.lifetime = 1.1f;
        spray.speed = 3.5f + 4.0f * hard;
        spray.angle = 42.0f;
        spray.area = {2.2f, 0.0f, 2.2f};
        spray.gravityScale = 0.9f;
        spray.startSize = 0.28f;
        spray.endSize = 0.7f;
        spray.startColor = Color{206, 218, 224, 170};
        spray.endColor = Color{206, 218, 224, 0};
    }
    // By and by, and no blow: it is water, not a wall.
    const float held = std::exp(-1.8f * std::min(deep, 1.5f) * step);
    body->velocity = {body->velocity.x * held, body->velocity.y < -kSinks ? std::min(body->velocity.y + 16.0f * step, -kSinks) : body->velocity.y, body->velocity.z * held};
    body->angularVelocity = body->angularVelocity * held;
    if (deep > 16.0f) { body->velocity = {}; body->angularVelocity = {}; body->gravityScale = 0.0f; }  // The river of the town has no bed.
    if (drowned_ || deep < kSeats) { return; }
    drowned_ = true;
    drowns_ = 1.5f;
    fuse_ = 0.0f;
    health = std::min(health, 0.0f);
    for (const char* name : {"Fire", "Smoke", "Trail", "Lamps"}) { if (Entity* part = childOf(entity(), name)) { part->setEnabled(false); } }
}

void Car::explode()
{
    blown_ = true;
    burning_ = 30.0f;
    health = std::min(health, -100.0f);
    Entity* by = world().find(wrecker_);
    const Vector3 here = transform().worldPosition();
    for (Person* one : riders()) { one->hurt(100000.0f, by, here); }
    if (RigidBody* body = entity().get<RigidBody>())
    {
        body->velocity = body->velocity + Vector3{dice().between(-1.0f, 1.0f), 5.5f, dice().between(-1.0f, 1.0f)};
        body->angularVelocity = body->angularVelocity + Vector3{dice().between(-2.0f, 2.0f), dice().between(-1.0f, 1.0f), dice().between(-2.0f, 2.0f)};
    }
    playSound(entity(), "Boom");
    // Nothing of it keeps its form,
    for (float& one : dents_) { one = std::max(one, 0.85f); }
    showDents();
    // and what is left is black: tin, glass and tyres alike.
    const AssetRef burnt{Uuid::parse(Stock::kBurnt)};
    std::vector<Entity*> all{&entity()};
    for (std::size_t i = 0; i < all.size(); ++i)
    {
        // The soft dark under it is a picture on the ground: burnt it would be a black board, and go up with the car.
        if (all[i]->name() == "Shade") { all[i]->setEnabled(false); continue; }
        if (ModelRenderer* shown = all[i]->get<ModelRenderer>()) { shown->material = burnt; }
        for (Entity* child : all[i]->children()) { if (child->get<Person>() == nullptr && childOf(*all[i], "Seat") != child && childOf(*all[i], "Seat2") != child && childOf(*all[i], "Seat3") != child) { all.push_back(child); } }
    }
    if (Entity* lamps = childOf(entity(), "Lamps")) { lamps->setEnabled(false); }
    if (Game* game = theOnly<Game>(world())) { game->blast(here + Vector3{0.0f, 0.8f, 0.0f}, by, &entity(), bounty); }
    bounty = 0.0f;
}

void Car::chase(Entity* whom)
{
    const EntityHandle whose = whom != nullptr ? whom->handle() : EntityHandle{};
    if (chased_ == whose) { return; }
    chased_ = whose;
    // Which way to turn at the next crossing was made up before there was anybody to go after.
    if (whom != nullptr && routed_ && next_ <= line_) { route(from_, way_, dot(Roads::straight(transform().worldPosition()) - from_.plan(), Roads::wayOf(way_)) + 6.0f); }
}

void Car::route(const Roads::Crossing& from, int way, float begin)
{
    from_ = from;
    way_ = way;
    const Roads::Crossing to = Roads::next(from, way);
    const Entity* prey = world().find(chased_);
    then_ = prey != nullptr ? Roads::towards(to, way, prey->transform().worldPosition()) : hasGoal_ ? Roads::towards(to, way, goal_) : Roads::choose(to, way, dice());
    points_.clear();
    line_ = Roads::lane(points_, from, way, then_, begin);
    next_ = 0;
    routed_ = true;
}

void Car::follow(std::vector<Vector3> trail, bool round, float lane)
{
    lane_ = lane;
    races_ = false;
    pass_ = 0.0f;
    trail_ = std::move(trail);
    round_ = round;
    passed_ = 0;
    arrived_ = false;
    // From the point that is nearest and before it.
    trailAt_ = 0;
    float best = 1.0e9f;
    const Vector3 here = transform().worldPosition();
    for (std::size_t i = 0; i < trail_.size(); ++i) { if (const float away = flatDistance(trail_[i], here); away < best) { best = away; trailAt_ = i; } }
    trailAt_ = trail_.empty() ? 0 : (trailAt_ + 1) % trail_.size();
    if (driver == Driver::None || driver == Driver::Traffic) { driver = Driver::Script; }
}

float Car::roomAhead(float reach, bool& left) const
{
    // The nearest thing in the way: another car, somebody on foot.
    const Vector3 here = transform().worldPosition(), f = ahead(), r{-f.z, 0.0f, f.x};
    float room = reach;
    left = false;
    const auto consider = [&](const Vector3& there, float half, float wide, bool empty) {
        const Vector3 to = there - here;
        const float before = dot(to, f) - half - length_ * 0.5f, beside = std::fabs(dot(to, r));
        if (before > -1.0f && before < room && beside < wide && std::fabs(to.y) < 3.0f) { room = std::max(before, 0.0f); left = empty; }
    };
    world().each<Car>([&](const Car& other) { if (&other != this) { consider(other.transform().worldPosition(), other.length_ * 0.5f, 1.9f, other.atWheel() == nullptr); } });
    world().each<Person>([&](const Person& other) { if (!other.isSeated() && !other.isDead()) { consider(other.transform().worldPosition(), 0.3f, 1.5f, false); } });
    world().each<RailCar>([&](const RailCar& other) { if (other.line != "el") { consider(other.transform().worldPosition(), 5.6f, 2.2f, false); } });
    return room;
}

bool Car::turnAbout(Vehicle& vehicle, const Vector3& way, float room, float step)
{
    const Vector3 here = transform().worldPosition(), f = ahead(), r{-f.z, 0.0f, f.x};
    const float along = dot(way, f), now = vehicle.speed();
    if (about_ == 0)
    {
        if (along > -0.25f) { return false; }
        about_ = 1;
        aboutTo_ = dot(way, r) >= 0.0f ? 1.0f : -1.0f;
        aboutFor_ = stood_ = 0.0f;
        aboutFrom_ = here;
    }
    aboutFor_ += step;
    if (along > 0.75f || aboutFor_ > 14.0f) { about_ = 0; return false; }
    // Forward with the wheel hard over until something is before it, back with it the other way, and so on: each time
    // the nose comes round some more.
    stood_ = std::fabs(now) < 0.3f ? stood_ + step : 0.0f;
    const auto [onLeft, onRight] = clearAhead(length_ * 0.5f + 2.2f + std::max(now, 0.0f) * 0.5f);
    const bool ends = about_ > 0 ? std::min(onLeft, onRight) < length_ * 0.5f + 0.9f + std::max(now, 0.0f) * 0.35f || room < 1.0f || stood_ > 0.7f
                                 : flatDistance(here, aboutFrom_) > 6.0f || stood_ > 0.7f;
    if (ends) { about_ = -about_; aboutFrom_ = here; stood_ = 0.0f; }
    vehicle.handBrake = 0.0f;
    // On until it stands, before it goes the other way.
    if (now * static_cast<float>(about_) < -0.4f) { vehicle.throttle = 0.0f; vehicle.brake = 1.0f; vehicle.steering = aboutTo_ * static_cast<float>(about_); return true; }
    vehicle.brake = 0.0f;
    vehicle.steering = aboutTo_ * static_cast<float>(about_);
    vehicle.throttle = about_ > 0 ? (now < 5.5f ? 0.8f : 0.0f) : (now > -4.5f ? -0.9f : 0.0f);
    return true;
}

std::pair<float, float> Car::clearAhead(float reach) const
{
    const Vector3 f = ahead(), r{-f.z, 0.0f, f.x}, from = transform().worldPosition() + Vector3{0.0f, 0.7f, 0.0f};
    const auto free = [&](float aside) {
        const auto hit = raycast(world(), from + r * aside, f, reach, &entity());
        if (!hit) { return reach; }
        for (const Entity* one = hit->entity; one != nullptr; one = one->parent()) { if (one->get<Car>() != nullptr || one->get<Person>() != nullptr) { return reach; } }
        return hit->normal.y > 0.6f ? reach : hit->distance;  // A rise in the road is no wall.
    };
    return {free(-0.85f), free(0.85f)};
}

float Car::wayPast(const Vector3& along, const Vector3& middle, float now, const Entity* but) const
{
    const Vector3 here = transform().worldPosition(), side{-along.z, 0.0f, along.x};
    float nearest = 1.0e9f, past = 0.0f;
    world().each<Car>([&](const Car& other) {
        if (&other == this || &other.entity() == but) { return; }
        const Vector3 there = other.transform().worldPosition(), to = there - here;
        const float before = dot(to, along), long_ = (length_ + other.length_) * 0.5f;
        if (std::fabs(to.y) > 3.0f || std::fabs(dot(to, side)) > 5.0f || before < -long_ - 1.0f || before > long_ + 8.0f + now * 1.4f || before > nearest) { return; }
        const float theirs = dot(other.ahead(), along) * other.speed();
        if (before > long_ + 6.0f && theirs > now + 0.5f) { return; }  // It draws away.
        nearest = before;
        // One that comes the other way is met on the right. One that goes the same way is passed where there is more
        // road beside it, or on the side one is on already.
        const float at = dot(there - middle, side);
        const bool right = theirs < -1.0f || (std::fabs(pass_) > 0.8f ? pass_ > at : at < 0.0f);
        past = std::clamp(at + (right ? 2.7f : -2.7f), -2.9f, 2.9f);
    });
    return past;
}

void Car::steer(float step)
{
    Vehicle& vehicle = *entity().get<Vehicle>();
    const Vector3 here = transform().worldPosition(), f = ahead(), r{-f.z, 0.0f, f.x};
    const float now = vehicle.speed();
    const Entity* prey = world().find(chased_);
    const Game* game = theOnly<Game>(world());

    float wanted = cruise;
    atLight_ = false;
    Vector3 target = here + f * 10.0f;
    // After somebody who is near: straight at them. Otherwise by the streets.
    const bool direct = prey != nullptr && flatDistance(prey->transform().worldPosition(), here) < 30.0f;
    if (direct)
    {
        target = prey->transform().worldPosition();
        const float away = flatDistance(target, here);
        wanted = away < 9.0f ? 0.0f : 20.0f;
        routed_ = false;
        // Round to one who is behind it slowly, or the bow is as wide as the street and ends in a wall; and past what
        // stands between them: cars, and the posts of the elevated.
        const Vector3 way = normalize(flat(target - here));
        wanted *= std::clamp(1.3f - 0.6f * std::acos(std::clamp(dot(way, f), -1.0f, 1.0f)), 0.3f, 1.0f);
        if (away > 9.0f)
        {
            target = here + way * std::min(away, 12.0f);
            target += Vector3{-way.z, 0.0f, way.x} * wayPast(way, here, now, prey);
            const float reach = length_ * 0.5f + 3.0f + std::max(now, 0.0f) * 0.8f;
            const auto [onLeft, onRight] = clearAhead(reach);
            if (const float least = std::min(onLeft, onRight); least < reach)
            {
                target += r * (onLeft < onRight ? 5.0f : -5.0f);
                wanted = std::min(wanted, std::max(least - length_ * 0.5f, 1.5f) * 1.6f);
            }
        }
    }
    else if (!trail_.empty())
    {
        // A road in the country: from point to point, slower where it bends.
        while (flatDistance(trail_[trailAt_], here) < 9.0f + now * 0.25f)
        {
            ++passed_;
            if (trailAt_ + 1 >= trail_.size() && !round_) { arrived_ = true; break; }
            trailAt_ = (trailAt_ + 1) % trail_.size();
        }
        target = trail_[trailAt_];
        if (lane_ != 0.0f)
        {
            const Vector3 along = normalize(flat(target - trail_[(trailAt_ + trail_.size() - 1) % trail_.size()]));
            target += Vector3{-along.z, 0.0f, along.x} * lane_;
        }
        if (races_)
        {
            const Vector3 along = normalize(flat(target - trail_[(trailAt_ + trail_.size() - 1) % trail_.size()]));
            const float past = wayPast(along, target, now);
            pass_ += std::clamp(past - pass_, -step * 3.5f, step * 3.5f);
            target += Vector3{-along.z, 0.0f, along.x} * pass_;
        }
        const Vector3 after = trail_[(trailAt_ + 3) % trail_.size()];
        const float bend = std::fabs(std::remainder(headingOf(after - target) - headingOf(target - here), 2.0f * kPi));
        wanted = arrived_ ? 0.0f : (prey != nullptr ? std::max(cruise, 24.0f) : cruise) * std::clamp(1.0f - bend * 0.9f, 0.45f, 1.0f);  // After somebody, faster.
        routed_ = false;
    }
    else if (hasGoal_ && flatDistance(goal_, here) < 16.0f)
    {
        target = goal_;
        const float away = flatDistance(goal_, here);
        wanted = std::min(away * 0.6f, 6.0f);
        if (away < 3.5f) { wanted = 0.0f; arrived_ = true; }
        routed_ = false;
    }
    else
    {
        if (!routed_)
        {
            // Into the nearest lane that leads away from here.
            const Roads::Crossing near = Roads::nearest(here);
            int best = 0;
            float most = -2.0f;
            // Below the ground there are only two ways: on through the tunnel, or back.
            const bool below = here.y < -1.2f;
            for (int way = 0; way < 4; ++way)
            {
                if (!Roads::leads(near, way) || (below && way % 2 == 1)) { continue; }
                if (const float along = dot(Roads::bentWay(near.plan(), Roads::wayOf(way)), f); along > most) { most = along; best = way; }
            }
            route(near, best, std::max(dot(Roads::straight(here) - near.plan(), Roads::wayOf(best)) + 6.0f, 9.0f));
        }
        while (next_ < points_.size() && (flatDistance(points_[next_], here) < 4.5f || dot(points_[next_] - here, f) < 0.0f && flatDistance(points_[next_], here) < 12.0f)) { ++next_; }
        if (next_ >= points_.size())
        {
            route(Roads::next(from_, way_), then_, City::kRoad * 0.5f + 6.0f);
        }
        target = points_[std::min(next_, points_.size() - 1)];
        // Who was pushed past his turning, or took it too wide, does not wait there for a light he does not drive to, nor
        // turn on the spot across the pavement: he drives on the way he looks, by the next turning.
        if (const Vector3 off = flat(target - here); length(off) > 5.0f && dot(normalize(off), f) < -0.15f && evade_ <= 0.0f && prey == nullptr) { routed_ = false; }
        const bool turning = next_ > line_ && way_ != then_;
        if (prey != nullptr || hasGoal_) { wanted = hasGoal_ ? cruise : 21.0f; }
        if (turning || (next_ == line_ && way_ != then_ && flatDistance(points_[line_], here) < 12.0f)) { wanted = std::min(wanted, 5.0f); }
        // A red light, for those who are not in a hurry.
        atLight_ = false;
        if (next_ <= line_ && prey == nullptr && game != nullptr && !Roads::isGreen(Roads::next(from_, way_), way_ % 2 == 0, world().time()))
        {
            const Vector3 there = points_[line_] - here;
            const bool towards = length(flat(there)) < 8.0f || dot(normalize(flat(there)), f) > 0.5f;
            const float line = towards ? dot(there, f) - length_ * 0.5f : 1000.0f;
            if (line < 30.0f) { wanted = std::min(wanted, std::max(line - 0.5f, 0.0f) * 0.75f); }
            atLight_ = line < 45.0f;
        }
    }
    // The bell at the railway, for all who are not after somebody.
    if (prey == nullptr)
    {
        if (const float line = Railway::room(world(), here, f, length_ * 0.5f); line < 60.0f) { wanted = std::min(wanted, std::max(line - 0.5f, 0.0f) * 0.7f); atLight_ = line < 45.0f; }
    }
    if (const int off = wheelsOff(); off > 0) { wanted = off > 2 ? 0.0f : std::min(wanted, off > 1 ? 2.5f : 7.0f); }
    if (shaken_ > 0.0f) { shaken_ -= step; wanted = 0.0f; }
    if (hold_ > 0.0f) { wanted = 0.0f; }
    bool left = false;
    const float room = roomAhead(8.0f + now * 2.2f, left);
    if (direct && wanted > 0.5f) { if (turnAbout(vehicle, normalize(flat(prey->transform().worldPosition() - here)), room, step)) { evade_ = held_ = 0.0f; return; } }
    else { about_ = 0; }
    const float meant = wanted;
    wanted = std::min(wanted, std::max(room - 2.5f, 0.0f) * 0.8f);
    // A car that stands where it meant to drive, behind a wreck, a car left in the road, another that waits for it, or
    // with its nose against a wall, would stand there for good. After some seconds it does what a driver does: backs
    // off with the wheel turned, and goes round. Not at a red light, where standing is what one does; unless it is a
    // car nobody sits in that keeps it from there.
    const bool standing = std::fabs(now) < 0.4f && meant > 2.0f && !arrived_ && (!atLight_ || (left && room < 6.0f));
    evaded_ += step;
    held_ = standing ? held_ + step : std::max(held_ - step * 2.0f, 0.0f);
    if (held_ > (prey != nullptr ? 1.2f : left ? 2.5f : 5.0f) && evade_ <= 0.0f)
    {
        held_ = jammed_ = 0.0f;
        evade_ = 9.0f;
        // To where the road is: back to its lane when it is out of it, else to the middle and not over the kerb. Who is
        // after somebody has no lane: he goes to the side on which he meant to pass. When that has just been tried, the other way.
        const float lies = dot(target - here, r);
        evadeTo_ = evaded_ < 20.0f ? -evadeTo_ : lies > (direct ? 0.0f : 1.0f) ? 1.0f : -1.0f;
        evaded_ = 0.0f;
        backs_ = true;
        evadeFrom_ = here;
        evadeWas_ = headingOf(f);
    }
    if (evade_ > 0.0f)
    {
        evade_ -= step;
        const float gone = flatDistance(here, evadeFrom_), askew = std::remainder(headingOf(f) - evadeWas_, 2.0f * kPi);
        if (backs_)
        {
            // Backwards with the wheel one way brings the nose round to the other: until it points past what stood in
            // the way, or until there is something behind too.
            jammed_ = std::fabs(now) < 0.25f ? jammed_ + step : 0.0f;
            if (std::fabs(askew) > 0.62f || gone > 6.5f || jammed_ > 1.1f || evade_ < 4.5f) { backs_ = false; evadeFrom_ = here; }
            vehicle.steering = -evadeTo_;
            vehicle.throttle = now > 0.5f ? 0.0f : now > -2.6f ? -0.8f : 0.0f;
            vehicle.brake = now > 0.5f ? 0.8f : 0.0f;
            vehicle.handBrake = 0.0f;
            return;
        }
        // Out beside it, and there straight again. The streets take it from where it is past.
        const bool out = gone < 4.0f;
        vehicle.steering = now < -0.3f ? 0.0f : out ? 0.0f : std::fabs(askew) > 0.08f ? -evadeTo_ * 0.8f : 0.0f;
        vehicle.throttle = room > 1.2f && now < 4.5f ? 0.7f : 0.0f;
        vehicle.brake = room <= 1.2f && now > 0.3f ? 0.8f : 0.0f;
        vehicle.handBrake = 0.0f;
        if ((!out && std::fabs(askew) <= 0.08f && gone > 9.0f) || (room <= 1.2f && std::fabs(now) < 0.2f)) { evade_ = 0.0f; }
        return;
    }

    const Vector3 to = flat(target - here);
    const float aside = dot(to, r), before = dot(to, f);
    vehicle.steering = std::clamp(std::atan2(aside, std::max(before, 0.5f)) * 1.8f, -1.0f, 1.0f);
    if (now < wanted - 0.4f) { vehicle.throttle = std::clamp((wanted - now) * 0.5f, 0.15f, prey != nullptr || !trail_.empty() ? 1.0f : 0.7f); vehicle.brake = 0.0f; vehicle.handBrake = 0.0f; }
    else if (now > wanted + 0.8f) { vehicle.throttle = 0.0f; vehicle.brake = std::clamp((now - wanted) * 0.35f, 0.1f, 1.0f); vehicle.handBrake = 0.0f; }
    else { vehicle.throttle = 0.0f; vehicle.brake = wanted < 0.3f ? 0.6f : 0.0f; vehicle.handBrake = wanted < 0.3f && now < 0.4f ? 1.0f : 0.0f; }
    stuck_ = wanted > 2.0f && now < 0.4f ? stuck_ + step : room < 3.0f || wanted <= 2.0f ? stuck_ * 0.98f : 0.0f;
    if (wanted < 0.5f && room < 4.0f) { horn_ += step; if (horn_ > 5.0f) { horn_ = -dice().between(2.0f, 9.0f); playSound(entity(), "Horn"); } }
}

void Car::scare(Person& one, const Vector3& from, float seconds)
{
    // People of the street only, and only those who were going about their own business: not whoever the story has put
    // somewhere. `from` is on the car's path, a little beyond its middle as seen from them: so they go to their own side.
    if (one.faction != Faction::Civilian || one.keep || (one.mind != Mind::Stroll && one.mind != Mind::Stand)) { return; }
    one.flee(from, seconds);
}

void Car::knockDown()
{
    const float now = speed();
    if (std::fabs(now) < 2.5f) { return; }
    const Vector3 here = transform().worldPosition(), f = ahead() * (now > 0.0f ? 1.0f : -1.0f), r{-f.z, 0.0f, f.x};
    Game* game = theOnly<Game>(world());
    world().each<Person>([&](Person& one) {
        if (one.isSeated() || one.isDead()) { return; }
        const Vector3 to = one.transform().worldPosition() - here;
        const float before = dot(to, f), beside = std::fabs(dot(to, r));
        // Whoever sees a car come at him at speed gets out of its way: to the side, the shortest way off its path.
        if (std::fabs(now) > 4.5f && before > length_ * 0.5f + 0.7f && before < 3.0f + std::fabs(now) * 0.9f && beside < 1.7f && std::fabs(to.y) < 1.6f) { scare(one, here + f * before - r * (dot(to, r) >= 0.0f ? 0.6f : -0.6f), 1.2f); }
        if (before < 0.4f || before > length_ * 0.5f + 0.7f || beside > 1.05f || std::fabs(to.y) > 1.6f) { return; }
        Person* by = atWheel();
        const float fast = std::min(std::fabs(now), 18.0f);
        one.hurt(std::fabs(now) * 7.0f, by != nullptr ? &by->entity() : nullptr, here, {f * (fast * 0.75f) + Vector3{0.0f, 0.8f + fast * 0.14f, 0.0f}, std::nullopt});
        playSound(entity(), "Bump");
        if (driver == Driver::Player && game != nullptr) { game->crime(2, here, "ran somebody down"); }
    });
}

void Car::raise(const Vector3& seenFrom)
{
    Entity* trail = childOf(entity(), "Trail");
    ParticleEmitter* emitter = trail != nullptr ? trail->get<ParticleEmitter>() : nullptr;
    if (emitter == nullptr) { return; }
    const Vector3 here = transform().worldPosition();
    const float fast = std::fabs(speed()), wet = world().environment().wetness;
    // Out in the country the roads are gravel and dry ones are dust. In town they are paved, and throw up water when there
    // is some; not in the tunnel, where it does not rain.
    const bool gravel = here.z < -6.0f, spray = wet > 0.35f && here.y > -1.0f;
    bool raises = fast > 5.0f && (spray || (gravel && wet < 0.2f)) && flatDistance(here, seenFrom) < 90.0f;
    if (raises) { raises = std::ranges::any_of(entity().children(), [](const Entity* one) { const Wheel* wheel = one->get<Wheel>(); return wheel != nullptr && wheel->onGround(); }); }
    if (trail->isEnabled() != raises) { trail->setEnabled(raises); }
    if (!raises) { return; }
    const float share = std::clamp((fast - 5.0f) / (spray ? 8.0f : 17.0f), 0.0f, 1.0f);
    // A slow machine draws half of it: large faint pictures over each other are what costs it most.
    emitter->rate = (spray ? 45.0f : 32.0f) * (0.3f + 0.7f * share) * (world().settings().integer("detail", 1) <= 0 ? 0.5f : 1.0f);
    emitter->lifetime = spray ? 0.6f : 2.4f;
    emitter->startSize = spray ? 0.3f : 0.8f;
    emitter->endSize = (spray ? 1.3f : 4.2f) * (0.5f + 0.5f * share);
    emitter->speed = spray ? 1.0f : 1.2f;
    emitter->gravityScale = spray ? 0.12f : -0.01f;
    const auto thick = static_cast<std::uint8_t>((spray ? 120.0f : 150.0f) * (0.35f + 0.65f * share));
    emitter->startColor = spray ? Color{196, 204, 212, thick} : Color{216, 200, 172, thick};
    emitter->endColor = spray ? Color{206, 212, 218, 0} : Color{224, 212, 190, 0};
}

void Car::onFixedUpdate(float step)
{
    Vehicle* vehicle = entity().get<Vehicle>();
    const RigidBody* body = entity().get<RigidBody>();
    if (vehicle == nullptr || body == nullptr) { return; }
    sink(step);
    if (const float wet = world().environment().wetness; wet != wet_) { wet_ = wet; holdRoad(); }
    // A blow is a speed that is gone within one step.
    const float lost = length(body->velocity - lastVelocity_);
    blow_ = body->velocity - lastVelocity_;
    lastVelocity_ = body->velocity;
    if (lost > 2.2f && noise_ <= 0.0f)
    {
        noise_ = 0.35f;
        playSound(entity(), lost > 5.0f ? "Crash" : "Bump");
        hurt((lost - 2.0f) * 4.0f, nullptr);
        const Quaternion turned = transform().world().rotation;
        dent(rotate(Quaternion{-turned.x, -turned.y, -turned.z, turned.w}, blow_), lost);
        if (Game* game = theOnly<Game>(world()); game != nullptr && driver == Driver::Player && lost > 4.0f) { game->crashed(lost); }
        // Somebody of the town who is knocked lets it be heard, and after a hard knock sits for a moment before he drives on.
        if (driver == Driver::Traffic && atWheel() != nullptr) { playSound(entity(), "Horn"); if (lost > 5.0f) { shaken_ = 3.5f; } }
    }
    noise_ = std::max(noise_ - step, 0.0f);
    knockDown();
    if (isWreck()) { vehicle->throttle = 0.0f; vehicle->brake = 0.4f; return; }
    const bool driven = driver == Driver::Traffic || driver == Driver::Police || driver == Driver::Script || driver == Driver::Chase;
    if (driven && atWheel() != nullptr && !atWheel()->isDead()) { steer(step); }
    else if (driver != Driver::Player) { vehicle->throttle = 0.0f; vehicle->steering = 0.0f; vehicle->brake = 0.0f; vehicle->handBrake = 1.0f; }
}

void Car::glaze()
{
    ModelRenderer* shown = entity().get<ModelRenderer>();
    if (shown == nullptr || blown_) { return; }
    std::erase_if(shown->partMaterials, [](const auto& one) { return one.first == "glass"; });
    if (shattered_ || within_) { shown->partMaterials.emplace_back("glass", AssetRef{Uuid::parse(shattered_ ? Stock::kShattered : Stock::kPane)}); }
}

void Car::showInside(bool on)
{
    if (within_ == on) { return; }
    within_ = on;
    if (Entity* inside = childOf(entity(), "Inside")) { inside->setEnabled(on); }
    glaze();
}

void Car::showHelm(const Vehicle& vehicle, float elapsed)
{
    // No more than hands go without letting go of it.
    turned_ = approach(turned_, -0.6f * vehicle.steering, elapsed * 2.6f);
    if (const Entity* column = childOf(entity(), "Column")) { if (Entity* wheel = childOf(*column, "Steer")) { wheel->transform().rotation = axisAngle({0.0f, 0.0f, 1.0f}, turned_); } }
    const Entity* inside = within_ ? childOf(entity(), "Inside") : nullptr;
    if (inside == nullptr) { return; }
    // From nought at the lower left over two thirds of the circle, as the dial on the picture does.
    const auto point = [&](const char* name, float share) {
        if (Entity* needle = childOf(*inside, name)) { needle->transform().rotation = axisAngle({0.0f, 0.0f, 1.0f}, (120.0f - 240.0f * std::clamp(share, 0.0f, 1.0f)) * kPi / 180.0f); }
    };
    point("Speedo", std::fabs(speed()) * 2.237f / 100.0f);
    point("Petrol", fuel / kTank);
    // The wiper goes while it rains, and lies at the side when it does not.
    const Weather* weather = theOnly<Weather>(world());
    const bool rains = weather != nullptr && weather->rain > 0.05f && !blown_;
    if (rains || std::fmod(wipes_, 2.0f) > 0.05f) { wipes_ += elapsed * 1.7f; }
    if (Entity* drops = childOf(*inside, "Wet Glass")) { drops->setEnabled(rains && !shattered_); }
    if (const Entity* hung = childOf(*inside, "Wiper")) { if (Entity* blade = childOf(*hung, "Blade")) { blade->transform().rotation = axisAngle({0.0f, 0.0f, 1.0f}, 1.15f * std::cos(wipes_ * kPi)); } }
}

void Car::onUpdate(float elapsed)
{
    leaves(elapsed);
    Vehicle* vehicle = entity().get<Vehicle>();
    if (vehicle == nullptr || elapsed <= 0.0f) { return; }
    showHelm(*vehicle, elapsed);
    if (drowns_ > 0.0f)
    {
        // A moment in which one sees what one has done, and then it is over for all who sit in it.
        drowns_ -= elapsed;
        if (drowns_ <= 0.0f)
        {
            const std::vector<Person*> inside = riders();
            const bool played = std::ranges::any_of(inside, [](const Person* one) { return one->faction == Faction::Player; });
            // Said first: what `died` has to say is less.
            if (Game* told = theOnly<Game>(world()); told != nullptr && played) { told->fail("The water closed over the car, and over you."); }
            for (Person* one : inside) { one->hurt(100000.0f, nullptr, transform().worldPosition()); }
        }
    }
    const Game* game = theOnly<Game>(world());
    const bool manned = atWheel() != nullptr && !atWheel()->isDead() && !isWreck();
    if (driver == Driver::Player && manned)
    {
        const bool free = (game == nullptr || game->playerActs()) && hold_ <= 0.0f;
        // Gears by hand, for whoever wants them: G takes them over and gives them back, B and V go up and down, X is the
        // clutch. Then forwards is the gas and backwards the brake, and reverse is a gear.
        if (free && input().wasPressed("Gears"))
        {
            manual_ = !manual_;
            gear_ = std::max(vehicle->gear(), 1);
            if (Game* told = theOnly<Game>(world())) { told->note(manual_ ? "Gears by hand: {GearUp} up, {GearDown} down, {Clutch} the clutch. N is no gear, R goes backwards." : "The gears change by themselves again.", 6.0f); }
        }
        if (manual_ && free)
        {
            if (input().wasPressed("GearUp")) { gear_ = std::min(gear_ + 1, 5); }
            if (input().wasPressed("GearDown")) { gear_ = std::max(gear_ - 1, -1); }
        }
        vehicle->manual = manual_;
        vehicle->shift = gear_;
        vehicle->clutch = manual_ && free && input().isDown("Clutch") ? 1.0f : 0.0f;
        // On a gamepad the pedals are the triggers, and the stick that steers is not one of them as well.
        const float pedals = !free ? 0.0f : input().byGamepad() ? input().axis("Pedals") : input().axis("MoveY");
        vehicle->throttle = manual_ ? std::max(pedals, 0.0f) : pedals;
        // The limiter keeps it under what the police of Port Merrow let pass: no more gas from there on.
        if (free && input().wasPressed("Limiter")) { limited_ = !limited_; }
        if (limited_ && vehicle->throttle > 0.0f) { vehicle->throttle *= std::clamp((kLimit - vehicle->speed()) / 1.5f, 0.0f, 1.0f); }
        // On three wheels nobody goes fast.
        if (const int off = wheelsOff(); off > 0 && vehicle->throttle > 0.0f) { vehicle->throttle *= std::clamp(((off > 1 ? 4.0f : 10.0f) - vehicle->speed()) / 1.5f, 0.0f, 1.0f); }
        vehicle->steering = free ? input().axis("MoveX") : 0.0f;
        vehicle->handBrake = !free || input().isDown("HandBrake") ? 1.0f : 0.0f;
        vehicle->brake = manual_ ? std::max(-pedals, 0.0f) : 0.0f;
        // A wheel that is gone drives nothing, and its drum drags on the road. With one wheel left, or none, the car
        // lies on its belly: the engine may turn, the car goes nowhere.
        if (const int off = wheelsOff(); off > 0)
        {
            vehicle->brake = std::max(vehicle->brake, off >= 3 ? 1.0f : 0.25f * static_cast<float>(off));
            if (off >= 3) { vehicle->throttle = 0.0f; vehicle->handBrake = 1.0f; }
        }
        // The horn sounds for as long as it is held down, and is heard as at the wheel, not from where the picture is taken.
        if (const bool held = free && input().isDown("Horn"); held != honking_)
        {
            honking_ = held;
            if (const Entity* child = childOf(entity(), "Horn"))
            {
                if (AudioSource* horn = child->get<AudioSource>()) { horn->is3D = false; horn->loop = true; if (held) { horn->play(); } else { horn->stop(); } }
            }
            // And it is what a horn is for: those on foot before the car step out of its way.
            if (held)
            {
                const Vector3 here = transform().worldPosition(), f = ahead(), r{-f.z, 0.0f, f.x};
                world().each<Person>([&](Person& one) {
                    if (one.isSeated() || one.isDead()) { return; }
                    const Vector3 to = one.transform().worldPosition() - here;
                    if (const float before = dot(to, f); before > 1.5f && before < 24.0f && std::fabs(dot(to, r)) < 2.6f && std::fabs(to.y) < 1.6f) { scare(one, here + f * before - r * (dot(to, r) >= 0.0f ? 0.6f : -0.6f), 1.6f); }
                });
            }
        }
        // Petrol: a little while the engine turns, much more with the foot down. A full tank is a quarter of an hour of hard driving.
        fuel = std::max(fuel - elapsed * (0.012f + 0.05f * std::fabs(vehicle->throttle)), 0.0f);
        if (fuel <= 0.0f)
        {
            vehicle->throttle = 0.0f;
            if (!dry_) { dry_ = true; if (Game* told = theOnly<Game>(world())) { told->note("The tank is dry. A filling station sells petrol.", 6.0f); } }
        }
        else { dry_ = false; }
    }
    if (leaking_ && fuel > 0.0f) { fuel = std::max(fuel - elapsed * 0.6f, 0.0f); }
    // What was shot to pieces burns, and then goes up.
    if (fuse_ > 0.0f && !blown_)
    {
        fuse_ -= elapsed;
        if (Entity* fire = childOf(entity(), "Fire")) { fire->setEnabled(true); }
        if (fuse_ <= 0.0f) { explode(); }
    }
    else if (blown_ && burning_ > 0.0f)
    {
        burning_ -= elapsed;
        // The wreck has its dark again once it lies on its wheels. On its side or its roof it has none.
        if (Entity* shade = childOf(entity(), "Shade"); shade != nullptr && burning_ < 28.0f)
        {
            const RigidBody* body = entity().get<RigidBody>();
            shade->setEnabled(rotate(transform().world().rotation, {0.0f, 1.0f, 0.0f}).y > 0.97f && (body == nullptr || std::fabs(body->velocity.y) < 0.3f));
        }
        if (burning_ <= 0.0f) { if (Entity* fire = childOf(entity(), "Fire")) { fire->setEnabled(false); } }
    }
    // Nobody but whoever plays changes gears by hand: the town's drivers get the car as it shifts by itself.
    if (driver != Driver::Player || !manned) { vehicle->manual = false; }
    // The engine is heard from when somebody starts it.
    if (const Entity* engine = childOf(entity(), "Engine"))
    {
        // Two voices: the engine that only turns, and the engine that is given petrol. The foot goes from one to the
        // other; the turns make both higher. One's own engine is heard as at the wheel, not from where the picture is taken.
        const Entity* under = childOf(entity(), "EngineLoad");
        AudioSource* light = engine->get<AudioSource>();
        AudioSource* heavy = under != nullptr ? under->get<AudioSource>() : nullptr;
        if (manned != running_)
        {
            running_ = manned;
            for (AudioSource* source : {light, heavy})
            {
                if (source == nullptr) { continue; }
                source->is3D = driver != Driver::Player;
                if (manned) { source->play(); } else { source->stop(); }
            }
            if (manned && driver == Driver::Player) { playSound(entity(), "Starter"); }
        }
        foot_ = approach(foot_, manned ? std::clamp(std::fabs(vehicle->throttle), 0.0f, 1.0f) : 0.0f, elapsed * 3.5f);
        const float turns = std::clamp(vehicle->engine(), 0.0f, 1.0f), loud = (driver == Driver::Player ? 0.4f : 0.28f) + 0.5f * turns;
        // From two thirds of the speed it was made at, when it idles, to twice that: lower, and a small loudspeaker loses it.
        const float pitch = std::clamp(-0.6f + 1.6f * std::pow(turns, 0.8f), -1.0f, 1.0f);
        if (light != nullptr) { light->volume = loud * (1.0f - 0.8f * foot_); light->pitch = pitch; }
        if (heavy != nullptr) { heavy->volume = loud * (0.1f + 0.9f * foot_); heavy->pitch = pitch; }
    }
    float sliding = 0.0f;
    for (const Entity* child : entity().children()) { if (const Wheel* wheel = child->get<Wheel>()) { sliding = std::max(sliding, wheel->onGround() ? wheel->sliding() : 0.0f); } }
    if (const Entity* skid = childOf(entity(), "Skid"))
    {
        if (AudioSource* source = skid->get<AudioSource>())
        {
            const float loud = std::clamp((sliding - 2.5f) * 0.15f, 0.0f, 0.6f);
            if (loud > 0.0f && source->volume <= 0.0f) { source->play(); }
            if (loud <= 0.0f && source->volume > 0.0f) { source->stop(); }
            source->volume = loud;
        }
    }
    // Those who are after somebody shoot from the window when they are near enough, if the man beside the driver has a gun;
    // officers when they have been told to.
    const Entity* place = childOf(entity(), "Seat2");
    Person* gunman = place != nullptr && !place->children().empty() ? place->children().front()->get<Person>() : nullptr;
    if (gunman != nullptr && gunman->faction != Faction::Player && !gunman->isDead())
    {
        volley_ -= elapsed;
        const Entity* prey = manned && (driver == Driver::Chase || (driver == Driver::Police && game != nullptr && game->wanted() >= 3)) ? world().find(chased_) : nullptr;
        const Vector3 at = prey != nullptr ? prey->transform().worldPosition() : Vector3{};
        const float away = prey != nullptr ? flatDistance(at, transform().worldPosition()) : 1000.0f;
        if (away < 40.0f && driver == Driver::Police && gunman->arm < Arm::Pistol) { gunman->take(Arm::Pistol); }
        if (away < 40.0f && gunman->arm >= Arm::Pistol)
        {
            // At the windows, not at the wheels.
            const Vector3 point = at + Vector3{0.0f, prey->get<Car>() != nullptr ? 1.15f : 1.2f, 0.0f};
            gunman->aim(point);
            if (volley_ <= 0.0f && away < 30.0f)
            {
                // A few one after the other, and then he looks where they went.
                if (burst_ <= 0) { burst_ = gunman->arm == Arm::Tommy ? 4 + dice().below(4) : 1 + dice().below(2); }
                gunman->force = 0.2f;
                const bool fired = gunman->fire(point);
                gunman->force = 1.0f;  // On his feet he shoots as anybody does.
                if (fired) { --burst_; }
                if (burst_ <= 0) { volley_ = gunman->arm == Arm::Tommy ? dice().between(1.0f, 1.9f) : dice().between(0.7f, 1.4f); }
            }
        }
        else if (gunman->isAiming()) { gunman->aim(std::nullopt); burst_ = 0; }
    }
    // And when they have him standing, they get out and finish it on foot. Those of the town, that is: who chases in a
    // chapter of the story gets out when the story says so.
    if (driver == Driver::Chase && manned && bounty > 0.0f)
    {
        Entity* prey = world().find(chased_);
        const float theirs = prey == nullptr ? 99.0f : prey->get<Car>() != nullptr ? std::fabs(prey->get<Car>()->speed()) : prey->get<Person>() != nullptr ? prey->get<Person>()->speed() : 0.0f;
        near_ = prey != nullptr && std::fabs(speed()) < 1.5f && theirs < 2.5f && flatDistance(prey->transform().worldPosition(), transform().worldPosition()) < 16.0f ? near_ + elapsed : 0.0f;
        if (near_ > 1.5f)
        {
            near_ = 0.0f;
            Entity* whom = prey;
            if (const Car* theirCar = prey->get<Car>()) { if (Person* at = theirCar->atWheel()) { whom = &at->entity(); } }
            for (Person* one : riders()) { unseat(*one); if (one->arm < Arm::Pistol) { one->take(Arm::Pistol); } one->attack(*whom); }
            driver = Driver::None;
        }
    }
    if (Entity* lamps = childOf(entity(), "Lamps")) { lamps->setEnabled(manned && game != nullptr && game->isDark() && dents_[0] < 0.55f); }  // A front pushed in that far has no lamps left.
    if (Entity* smoke = childOf(entity(), "Smoke")) { smoke->setEnabled(health < 45.0f && !drowned_); }
    raise(game != nullptr && game->player() != nullptr ? game->player()->entity().transform().worldPosition() : transform().worldPosition());
    if (Entity* siren = childOf(entity(), "Siren"))
    {
        if (AudioSource* source = siren->get<AudioSource>())
        {
            const bool wails = manned && world().find(chased_) != nullptr;
            if (wails && source->volume < 0.5f) { source->volume = 0.6f; source->play(); }
            if (!wails && source->volume > 0.5f) { source->volume = 0.4f; source->stop(); }
        }
    }
}

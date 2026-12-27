// SPDX-License-Identifier: MIT
#include "Traffic.hpp"

#include "Car.hpp"
#include "Game.hpp"
#include "Person.hpp"
#include "Railway.hpp"
#include "Roads.hpp"
#include "Country.hpp"

CNA_GAMEPLAY_COMPONENT(Traffic, "LastTram.Traffic")
CNA_GAMEPLAY_COMPONENT(Signal, "LastTram.Signal")

void Signal::describe(ComponentType<Signal>& type)
{
    type.field("column", &Signal::column).tooltip("Which street from the west its crossing is on.");
    type.field("row", &Signal::row).tooltip("Which street from the north.");
    type.field("eastWest", &Signal::eastWest).tooltip("Whether it is for those who drive east or west.");
}

void Signal::onUpdate(float)
{
    const int green = Roads::isGreen({column, row}, eastWest, world().time()) ? 1 : 0;
    if (green == shown_) { return; }
    shown_ = green;
    if (Entity* lamp = childOf(entity(), "Red")) { lamp->setEnabled(green == 0); }
    if (Entity* lamp = childOf(entity(), "Green")) { lamp->setEnabled(green == 1); }
}

namespace
{
    const Stock::CarModel* modelOf(std::string_view name)
    {
        for (const Stock::CarModel& model : Stock::kCars) { if (name == model.name) { return &model; } }
        return nullptr;
    }
    const char* prefabOf(std::string_view figure)
    {
        for (const Stock::Figure& one : Stock::kPeople) { if (figure == one.name) { return one.prefab; } }
        return nullptr;
    }
    /** @brief One of the colours a model comes in. */
    AssetRef colourOf(const Stock::CarModel& model, std::uint32_t pick)
    {
        int count = 0;
        while (count < 6 && model.prefabs[count] != nullptr) { ++count; }
        return AssetRef{Uuid::parse(model.prefabs[pick % static_cast<std::uint32_t>(std::max(count, 1))])};
    }
    constexpr const char* kPassers[] = {"Man1", "Man2", "Man3", "Man4", "Man5", "Man6", "Lady1", "Lady2", "Lady3", "Lady4", "Man1", "Man3", "Lady1", "Man4"};
    constexpr const char* kDrivers[] = {"Man1", "Man2", "Man3", "Man6", "Man4"};
    // How often each model is seen in the streets.
    constexpr std::pair<const char*, int> kMix[] = {{"Marlow", 22}, {"Delmar", 16}, {"Lark", 10}, {"Cab", 12}, {"Hauler", 10}, {"Parcel", 8}, {"Wren", 6}, {"Regent", 4}, {"Baron", 3}, {"Sovereign", 2}, {"Comet", 1},
                                                    {"Calder", 9}, {"Harrow", 6}, {"Tolland", 7}, {"Ardent", 1}, {"Vandal", 1}};
    std::uint32_t mixed(std::uint32_t a, std::uint32_t b, std::uint32_t c, std::uint32_t d)
    {
        std::uint32_t h = a * 0x9e3779b1u ^ (b + 0x7f4a7c15u) * 0x85ebca6bu ^ (c + 0x165667b1u) * 0xc2b2ae35u ^ (d + 0x27d4eb2fu) * 0x9e3779b1u;
        h ^= h >> 15; h *= 0x2c1b3c6du; h ^= h >> 12; h *= 0x297a2d39u; h ^= h >> 15;
        return h;
    }
}

void Traffic::describe(ComponentType<Traffic>& type)
{
    type.field("cars", &Traffic::cars).tooltip("How many drive about the player at most.");
    type.field("walkers", &Traffic::walkers).tooltip("How many walk about the player at most.");
    type.field("parked", &Traffic::parked).tooltip("Whether cars stand at the kerbs.");
    type.field("police", &Traffic::police).range(0.0f, 1.0f).tooltip("Of the cars and of those on foot, how many are of the police.");
    type.field("gang", &Traffic::gang).range(0.0f, 1.0f).tooltip("Of the cars and of those on foot, how many are gangsters of the town.");
    type.field("reach", &Traffic::reach).tooltip("Metres round the player in which the town is alive.");
}

void Traffic::adopt(const Car& car)
{
    if (std::ranges::find(driving_, car.entity().handle()) == driving_.end()) { driving_.push_back(car.entity().handle()); }
}

bool Traffic::isUnseen(const Vector3& eye, const Vector3& look, const Vector3& place, float wide) const
{
    const Vector3 to = place - eye;
    if (dot(normalize(flat(to)), look) < 0.25f) { return true; }
    // Past both its sides: a lamp post before it hides nobody.
    const Vector3 side = normalize(Vector3{-to.z, 0.0f, to.x});
    for (const float aside : {-wide, wide})
    {
        const Vector3 way = place + side * aside + Vector3{0.0f, 1.2f, 0.0f} - eye;
        const float far = length(way);
        if (far < 2.0f || !raycast(world(), eye, way * (1.0f / far), far - 1.5f)) { return false; }
    }
    return true;
}

// How many cars of the police there are at a time where so many of a hundred are theirs; of officers on foot, twice that.
static int most(float police) { return police >= 0.1f ? 3 : police >= 0.06f ? 2 : 1; }

void Traffic::drive(const Vector3& centre, const Vector3& look)
{
    std::erase_if(driving_, [&](const EntityHandle& handle) {
        Entity* entity = world().find(handle);
        const Car* car = entity != nullptr ? entity->get<Car>() : nullptr;
        if (car == nullptr) { return true; }
        // Taken by the player, it is no longer the town's.
        // The mob's stay the town's whatever they do, until somebody else sits in them.
        if (car->driver == Driver::Player || (car->bounty <= 0.0f && car->driver != Driver::Traffic && car->driver != Driver::Police)) { return true; }
        const float away = flatDistance(entity->transform().worldPosition(), centre);
        const bool behind = dot(normalize(flat(entity->transform().worldPosition() - centre)), look) < 0.2f;
        if (away > reach + 30.0f || (away > reach * 0.75f && behind && car->driver == Driver::Traffic) || ((car->isWreck() || car->stuckFor() > 20.0f || car->atWheel() == nullptr) && away > 70.0f && behind)) { world().destroy(*entity); return true; }
        return false;
    });
    int patrols = 0;
    for (const EntityHandle& handle : driving_) { if (const Entity* entity = world().find(handle)) { if (const Car* car = entity->get<Car>()) { patrols += car->driver == Driver::Police ? 1 : 0; } } }
    const Game* game = theOnly<Game>(world());
    const int wanted = game != nullptr ? game->wanted() : 0;
    // A call to the precinct takes its time, and so does the way from there: the first car is sent after a quarter of a
    // minute where they shoot, after nearly half a one for an arrest, for a fine none; the others each a while later.
    const float waited = wanted >= 2 ? game->soughtFor() - (wanted >= 3 ? 14.0f : 24.0f) : -1.0f;
    const bool called = cars > 0 && police > 0.0f && waited > 0.0f && patrols < std::min({wanted, most(police), 1 + static_cast<int>(waited / 20.0f)});
    if (static_cast<int>(driving_.size()) >= cars + (called ? 1 : 0)) { return; }
    // A place in a lane, far enough not to be seen coming into being.
    const Roads::Crossing near = Roads::nearest(centre);
    for (int attempt = 0; attempt < 10; ++attempt)
    {
        const Roads::Crossing from{near.i + dice_.below(5) - 2, near.j + dice_.below(5) - 2};
        const int way = dice_.below(4);
        // On the level only: who is put on a bridge would be put inside it, and who is put over the tunnel falls into it.
        if (!Roads::leads(from, way) || !Roads::isLevel(from, way)) { continue; }
        // As long as the stretch of street is: between two crossings that are not everywhere equally far apart.
        const float span = (way % 2 == 0 ? Roads::columnWide(way == 0 ? from.i : from.i - 1) : City::kStepZ) - 28.0f, along = 14.0f + dice_.share() * span;
        const Vector3 plan = from.plan() + Roads::wayOf(way) * along + Roads::rightOf(way) * City::kLane, place = Roads::bend(plan);
        const float away = flatDistance(place, centre);
        // When the scene begins nobody has seen the street yet: it may be full at once, near too.
        const bool fresh = age_ < 3.0f;
        if (away < (fresh ? 30.0f : 60.0f) || away > reach || (!fresh && away < 150.0f && !isUnseen(centre, look, place, 2.5f))) { continue; }
        bool taken = false;
        world().each<Car>([&](const Car& other) { taken = taken || flatDistance(other.transform().worldPosition(), place) < 16.0f; });
        if (taken) { continue; }
        // The police do not come out of the air when they are wanted. A patrol car enters the street a good way off, there
        // are never many of them, and while somebody is sought only those come that were called from the precinct.
        if (called && (away < 120.0f || flatDistance(Roads::next(from, way).at(), centre) > flatDistance(from.at(), centre))) { continue; }
        const bool patrol = called || (dice_.chance(police) && (fresh || away > 120.0f) && patrols < most(police) && wanted == 0), mob = !patrol && dice_.chance(gang);
        // Of the police's cars one in three is the faster kind the 9th Precinct got in 1930.
        const char* name = dice_.chance(0.35f) ? "Pursuit" : "Patrol";
        constexpr const char* kMobCars[] = {"Regent", "Sovereign", "Baron", "Calder"};
        if (mob) { name = kMobCars[dice_.below(4)]; }
        else if (!patrol)
        {
            int all = 0;
            for (const auto& [model, share] : kMix) { all += share; }
            int pick = dice_.below(all);
            for (const auto& [model, share] : kMix) { name = model; if ((pick -= share) < 0) { break; } }
        }
        const Stock::CarModel* model = modelOf(name);
        Entity* made = model != nullptr ? world().instantiate(colourOf(*model, dice_.next())) : nullptr;
        Car* car = made != nullptr ? made->get<Car>() : nullptr;
        if (car == nullptr) { return; }
        made->transform().position = place + Vector3{0.0f, 0.06f, 0.0f};
        made->transform().rotation = pointed(Roads::bentWay(plan, Roads::wayOf(way)));
        car->driver = patrol ? Driver::Police : Driver::Traffic;
        car->cruise = patrol ? 9.0f : dice_.between(8.5f, 12.0f);
        car->fuel = dice_.between(14.0f, Car::kTank);
        car->bounty = mob ? 100.0f : 0.0f;
        if (called) { car->chase(game->playerBody()); }  // First, as the way it takes follows from it.
        car->route(from, way, along + 8.0f);
        // Who sits in it: one at the wheel; in a car of the police always two; in one of the mob two or three.
        constexpr const char* kMobsters[] = {"Gunman1", "Gunman2", "Gunman3"};
        const int riders = patrol ? 2 : mob ? 2 + dice_.below(2) : 1;
        for (int place = 0; place < riders; ++place)
        {
            const char* figure = prefabOf(patrol ? (place == 0 ? "Cop1" : "Cop2") : mob ? kMobsters[(dice_.below(3) + place) % 3] : kDrivers[dice_.below(5)]);
            Entity* rider = figure != nullptr ? world().instantiate(AssetRef{Uuid::parse(figure)}) : nullptr;
            Person* person = rider != nullptr ? rider->get<Person>() : nullptr;
            if (person == nullptr) { continue; }
            if (patrol) { person->faction = Faction::Police; person->arm = Arm::Fists; person->accuracy = 0.5f; }
            if (mob) { person->faction = Faction::Mob; person->arm = Arm::None; person->accuracy = 0.5f; person->bounty = true; person->mind = Mind::Stand; }
            car->seat(*person, place);
        }
        driving_.push_back(made->handle());
        return;
    }
}

void Traffic::park(const Vector3& centre)
{
    // Places at the kerb are the same in every game: which are taken, and by what, follows from where they are.
    const Roads::Crossing near = Roads::nearest(centre);
    for (int i = near.i - 2; i <= near.i + 2; ++i)
    {
        for (int j = near.j - 2; j <= near.j + 2; ++j)
        {
            for (int way = 0; way < 2; ++way)
            {
                const Roads::Crossing from{i, j};
                if (!Roads::leads(from, way) || !Roads::isLevel(from, way)) { continue; }
                const float span = way == 0 ? Roads::columnWide(i) : City::kStepZ;
                for (int side = 0; side < 2; ++side)
                {
                    for (int k = 0; 18.0f + static_cast<float>(k) * 8.6f < span - 18.0f; ++k)
                    {
                        const std::uint32_t spot = static_cast<std::uint32_t>(((i + 4) * 16 + (j + 4)) * 512 + way * 256 + side * 128 + k);
                        const std::uint32_t lot = mixed(static_cast<std::uint32_t>(i + 9), static_cast<std::uint32_t>(j + 9), static_cast<std::uint32_t>(way * 2 + side), static_cast<std::uint32_t>(k));
                        if (lot % 100 >= 24) { continue; }
                        const int heading = side == 0 ? way : way + 2;  // On its own side of the street, as it would drive.
                        const Vector3 plan = from.plan() + Roads::wayOf(way) * (18.0f + static_cast<float>(k) * 8.6f) + Roads::rightOf(heading) * (City::kRoad * 0.5f - 1.08f), place = Roads::bend(plan);
                        const float away = flatDistance(place, centre);
                        const auto known = standing_.find(spot);
                        Entity* entity = known != standing_.end() ? world().find(known->second) : nullptr;
                        if (entity != nullptr)
                        {
                            const Car* car = entity->get<Car>();
                            // Driven off: it is somebody's now, and the place stays empty.
                            if (car == nullptr || car->driver != Driver::None || flatDistance(entity->transform().worldPosition(), place) > 3.0f) { known->second = EntityHandle{0xffffffffu, 1}; continue; }
                            if (away > 150.0f) { world().destroy(*entity); standing_.erase(known); }
                            continue;
                        }
                        if (known != standing_.end() || away > 120.0f) { continue; }
                        const char* names[] = {"Marlow", "Marlow", "Lark", "Hauler", "Parcel", "Regent", "Marlow", "Lark", "Comet"};
                        const Stock::CarModel* model = modelOf(names[(lot >> 8) % 9]);
                        Entity* made = model != nullptr ? world().instantiate(colourOf(*model, lot >> 16)) : nullptr;
                        if (made == nullptr) { continue; }
                        made->transform().position = place + Vector3{0.0f, 0.06f, 0.0f};
                        made->transform().rotation = pointed(Roads::bentWay(plan, Roads::wayOf(heading)));
                        if (Car* parked_ = made->get<Car>()) { parked_->fuel = 10.0f + static_cast<float>((lot >> 4) % 40); parked_->locked = true; }
                        standing_[spot] = made->handle();
                        return;  // One in a moment: a model that is read for the first time takes its time.
                    }
                }
            }
        }
    }
}

void Traffic::walk(const Vector3& centre, const Vector3& look)
{
    std::erase_if(walking_, [&](const EntityHandle& handle) {
        Entity* entity = world().find(handle);
        const Person* person = entity != nullptr ? entity->get<Person>() : nullptr;
        if (person == nullptr) { return true; }
        const float away = flatDistance(entity->transform().worldPosition(), centre);
        // Nobody on foot is drawn beyond ninety metres, so few need to be there: a street is full as far as one sees people.
        // Who is at one's back and a good way off is missed there less than he would be before one.
        const bool behind = dot(normalize(flat(entity->transform().worldPosition() - centre)), look) < 0.0f;
        if (away > (behind ? 70.0f : 122.0f) || (person->isDead() && person->deadFor() > 30.0f && away > 25.0f)) { world().destroy(*entity); return true; }
        return false;
    });
    if (static_cast<int>(walking_.size()) >= walkers) { return; }
    int beats = 0;
    for (const EntityHandle& handle : walking_) { if (const Entity* entity = world().find(handle)) { if (const Person* one = entity->get<Person>()) { beats += one->faction == Faction::Police ? 1 : 0; } } }
    const Game* game = theOnly<Game>(world());
    const bool sought = game != nullptr && game->wanted() > 0;
    const Vector3 middle = Roads::straight(centre);
    const int column = std::clamp(Roads::columnOf(middle.x), 0, City::kColumns - 1), row = std::clamp(static_cast<int>(std::floor(middle.z / City::kStepZ)), 0, City::kRows - 1);
    const bool here = dice_.chance(0.65f);  // In the streets one is in, and not in those behind the houses.
    for (int attempt = 0; attempt < 14; ++attempt)
    {
        const int c = column + dice_.below(5) - 2, r = row + dice_.below(5) - 2, side = dice_.below(4);
        if (!Roads::hasPavement(c, r)) { continue; }
        const Vector3 from = Roads::corner(c, r, side), to = Roads::corner(c, r, side + 1);
        const float along = dice_.share() * length(to - from);
        const Vector3 plan = from + normalize(to - from) * along, place = Roads::bend(plan);
        if (here && std::fabs(plan.x - middle.x) > 15.0f && std::fabs(plan.z - middle.z) > 15.0f) { continue; }
        const float away = flatDistance(place, centre);
        const bool fresh = age_ < 3.0f;
        const bool ahead = dot(normalize(flat(place - centre)), look) > 0.0f;
        if (away < (fresh ? 7.0f : 25.0f) || away > (ahead ? 112.0f : 65.0f) || (!fresh && away < 91.0f && !isUnseen(centre, look, place, 0.8f))) { continue; }
        const bool cop = dice_.chance(police), mobster = !cop && dice_.chance(gang);
        // An officer does not step out of the air at one's back: those who come into the street do it a good way off, not
        // while somebody is sought there, and never more of them than walk a beat.
        if (cop && ((!fresh && away < 90.0f) || sought || beats >= 2 * most(police))) { continue; }
        constexpr const char* kMobsters[] = {"Gunman1", "Gunman2", "Gunman3"};
        const char* figure = prefabOf(cop ? (dice_.chance(0.5f) ? "Cop1" : "Cop2") : mobster ? kMobsters[dice_.below(3)] : kPassers[dice_.below(14)]);
        Entity* made = figure != nullptr ? world().instantiate(AssetRef{Uuid::parse(figure)}) : nullptr;
        Person* person = made != nullptr ? made->get<Person>() : nullptr;
        if (person == nullptr) { return; }
        if (cop) { person->faction = Faction::Police; person->arm = Arm::Fists; person->accuracy = 0.5f; person->walk = "WalkStern"; }
        if (mobster) { person->faction = Faction::Mob; person->arm = Arm::None; person->accuracy = 0.5f; person->bounty = true; person->walk = "WalkStern"; }
        const int direction = dice_.chance(0.5f) ? 1 : -1;
        person->stroll(c, r, side, direction > 0 ? along : length(to - from) - along, direction);
        walking_.push_back(made->handle());
        return;
    }
}

void Traffic::onStart()
{
    Vector3 centre;
    world().each<Camera>([&](const Camera& camera) { if (camera.isPrimary) { centre = camera.entity().transform().worldPosition(); } });
    const auto show = [&](const char* prefab, float below) {
        Entity* made = prefab != nullptr ? world().instantiate(AssetRef{Uuid::parse(prefab)}) : nullptr;
        if (made == nullptr) { return; }
        made->transform().position = {centre.x, centre.y - below, centre.z};
        // Only to be drawn: it neither falls nor thinks.
        std::vector<Entity*> all{made};
        for (std::size_t i = 0; i < all.size(); ++i)
        {
            for (const std::unique_ptr<Component>& component : all[i]->components())
            {
                if (dynamic_cast<ModelRenderer*>(component.get()) == nullptr) { component->setEnabled(false); }
            }
            // One by one: of `insert` the compiler says, wrongly, that it writes where there is no room.
            const std::vector<Entity*> children = all[i]->children();
            for (Entity* child : children) { all.push_back(child); }
        }
        shown_.push_back(made->handle());
    };
    // Near, for the model itself; far, for the simpler one that stands for it at a distance.
    for (const Stock::CarModel& model : Stock::kCars) { for (const char* prefab : model.prefabs) { show(prefab, 9.0f); show(prefab, 75.0f); } }
    for (const Stock::Figure& figure : Stock::kPeople) { show(figure.prefab, 9.0f); show(figure.prefab, 75.0f); }
    showing_ = 4;
}

void Traffic::roam(const Vector3& centre)
{
    // Out of town there is the road round the lake, and now and then somebody on it: a farmer, a traveller, each
    // keeping to the right, one way or the other.
    std::erase_if(roaming_, [&](const EntityHandle& handle) {
        Entity* entity = world().find(handle);
        if (entity == nullptr) { return true; }
        if (flatDistance(entity->transform().worldPosition(), centre) > 560.0f) { world().destroy(*entity); return true; }
        return false;
    });
    if (road_.empty())
    {
        road_ = Game::countryRoad();
        std::size_t at = 0;
        for (const int count : Country::kWayPoints)
        {
            std::vector<Vector3>& way = ways_.emplace_back();
            for (int k = 0; k < count; ++k, ++at) { way.push_back({Country::kWays[at][0], Country::kWays[at][1], Country::kWays[at][2]}); }
        }
    }
    // Who has come to the end of a road between the town and the lake goes on: into the streets, or round the lake.
    for (const EntityHandle& handle : roaming_)
    {
        Entity* entity = world().find(handle);
        Car* car = entity != nullptr ? entity->get<Car>() : nullptr;
        if (car == nullptr || !car->hasArrived() || car->isWreck()) { continue; }
        if (entity->transform().worldPosition().z > City::kNorth - 40.0f) { car->joinTown(); driving_.push_back(handle); }
        else { car->follow(road_, true, 1.7f); }
    }
    std::erase_if(roaming_, [&](const EntityHandle& handle) { const Entity* entity = world().find(handle); const Car* car = entity != nullptr ? entity->get<Car>() : nullptr; return car != nullptr && car->driver == Driver::Traffic; });
    if (roaming_.size() >= 7) { return; }
    for (int attempt = 0; attempt < 6 && !road_.empty(); ++attempt)
    {
        // On the road round the lake, or on one of those between it and the town: to market, or home from it.
        const bool between = !ways_.empty() && dice_.chance(0.45f);
        const std::vector<Vector3>& line = between ? ways_[static_cast<std::size_t>(dice_.below(static_cast<int>(ways_.size())))] : road_;
        if (line.size() < 8) { continue; }
        const std::size_t at = static_cast<std::size_t>(between ? 2 + dice_.below(static_cast<int>(line.size()) - 6) : dice_.below(static_cast<int>(line.size())));
        const float away = flatDistance(line[at], centre);
        if (away < (between ? 200.0f : 280.0f) || away > 460.0f || flatDistance(line[at], Railway::crossing()) < 30.0f) { continue; }
        bool taken = false;
        world().each<Car>([&](const Car& other) { taken = taken || flatDistance(other.transform().worldPosition(), line[at]) < 40.0f; });
        if (taken) { continue; }
        // One in five out there is the highway patrol of the county, in a car that is larger and faster than the town's.
        const bool trooper = dice_.chance(std::min(police * 2.0f, 0.5f));
        const char* names[] = {"Tolland", "Tolland", "Delmar", "Marlow", "Hauler", "Calder", "Harrow"};
        const Stock::CarModel* model = modelOf(trooper ? "Trooper" : names[dice_.below(7)]);
        Entity* made = model != nullptr ? world().instantiate(colourOf(*model, dice_.next())) : nullptr;
        Car* car = made != nullptr ? made->get<Car>() : nullptr;
        if (car == nullptr) { return; }
        const bool back = dice_.chance(0.5f);
        std::vector<Vector3> trail = line;
        if (back) { std::reverse(trail.begin(), trail.end()); }
        const std::size_t here = back ? line.size() - 1 - at : at;
        const Vector3 way = normalize(flat(trail[(here + 1) % trail.size()] - trail[here]));
        made->transform().position = trail[here] + Vector3{-way.z, 0.0f, way.x} * 1.7f + Vector3{0.0f, 0.35f, 0.0f};
        made->transform().rotation = pointed(way);
        car->cruise = dice_.between(11.0f, 16.0f);
        if (trooper) { car->driver = Driver::Police; }
        for (int place = 0; place < (trooper ? 2 : 1); ++place)
        {
            Entity* rider = world().instantiate(AssetRef{Uuid::parse(prefabOf(trooper ? (place == 0 ? "Cop2" : "Cop1") : kDrivers[dice_.below(5)]))});
            Person* person = rider != nullptr ? rider->get<Person>() : nullptr;
            if (person == nullptr) { continue; }
            if (trooper) { person->faction = Faction::Police; person->arm = Arm::Fists; person->accuracy = 0.55f; }
            car->seat(*person, place);
        }
        car->follow(std::move(trail), !between, 1.7f);
        roaming_.push_back(made->handle());
        return;
    }
}

void Traffic::onUpdate(float elapsed)
{
    if (showing_ > 0 && --showing_ == 0)
    {
        for (const EntityHandle& handle : shown_) { if (Entity* entity = world().find(handle)) { world().destroy(*entity); } }
        shown_.clear();
    }
    wait_ -= elapsed;
    if (wait_ > 0.0f) { return; }
    wait_ = 0.25f;
    const Game* game = theOnly<Game>(world());
    const Entity* body = game != nullptr ? game->playerBody() : nullptr;
    Vector3 centre, look{0.0f, 0.0f, 1.0f};
    world().each<Camera>([&](const Camera& camera) {
        if (!camera.isPrimary) { return; }
        centre = camera.entity().transform().worldPosition();
        look = normalize(flat(rotate(camera.entity().transform().world().rotation, {0.0f, 0.0f, -1.0f})));
    });
    if (body != nullptr) { centre = body->transform().worldPosition(); }
    // Several at a time while the scene is new, one at a time afterwards.
    for (int more = age_ < 3.0f ? 5 : 1; more > 0; --more) { drive(centre, look); walk(centre, look); }
    age_ += 0.25f;
    if (parked) { park(centre); }
    if (centre.z < City::kNorth - 60.0f) { roam(centre); }
}

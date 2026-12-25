// SPDX-License-Identifier: MIT
#include "Railway.hpp"

#include "Car.hpp"
#include "Country.hpp"
#include "Game.hpp"
#include "Person.hpp"

CNA_GAMEPLAY_COMPONENT(Rolling, "LastTram.Rolling")
CNA_GAMEPLAY_COMPONENT(LevelCrossing, "LastTram.LevelCrossing")

namespace Railway
{
    namespace
    {
        struct Line
        {
            std::vector<Vector3> points;
            std::vector<float> far;
        };
        const Line& line()
        {
            static const Line made = [] {
                Line one;
                for (const auto& point : Country::kTrack)
                {
                    const Vector3 at{point[0], point[1], point[2]};
                    one.far.push_back(one.points.empty() ? 0.0f : one.far.back() + length(at - one.points.back()));
                    one.points.push_back(at);
                }
                return one;
            }();
            return made;
        }
        constexpr float kNotice = 11.0f;  // Seconds the bell rings before a train is there.
    }

    double clock(const World& world)
    {
        const Game* game = theOnly<Game>(world);
        if (game == nullptr) { return world.time(); }
        return game->isRacing() ? -1.0 : world.time() + game->trainsAhead();
    }

    float total() { return line().far.back(); }

    float nose(int train, double clock)
    {
        const Country::Train& one = Country::kTrains[train];
        const double since = std::fmod(clock - static_cast<double>(one.first) + 8.0 * Country::kTrainsEvery, static_cast<double>(Country::kTrainsEvery));
        return clock < 0.0 ? 1.0e6f : static_cast<float>(since) * one.speed;
    }

    Vector3 at(float along, Vector3* way)
    {
        const Line& one = line();
        const std::size_t next = std::clamp<std::size_t>(static_cast<std::size_t>(std::upper_bound(one.far.begin(), one.far.end(), along) - one.far.begin()), 1, one.points.size() - 1);
        const Vector3 from = one.points[next - 1], to = one.points[next];
        if (way != nullptr) { *way = normalize(to - from); }
        return from + (to - from) * ((along - one.far[next - 1]) / (one.far[next] - one.far[next - 1]));
    }

    Vector3 crossing() { return at(Country::kLevelCrossing); }

    bool isShut(double clock)
    {
        for (int train = 0; train < static_cast<int>(std::size(Country::kTrains)); ++train)
        {
            const Country::Train& one = Country::kTrains[train];
            const float before = (one.east ? Country::kLevelCrossing : total() - Country::kLevelCrossing) - nose(train, clock);
            if (before < one.speed * kNotice && before > -one.length - 6.0f) { return true; }
        }
        return false;
    }

    float room(const World& world, const Vector3& here, const Vector3& ahead, float nose)
    {
        constexpr float kFree = 1.0e6f;
        const Vector3 to = flat(crossing() - here);
        const float before = dot(to, ahead), beside = std::fabs(dot(to, Vector3{-ahead.z, 0.0f, ahead.x}));
        // The line to stop at is before the post, six metres and a half from the middle of the track.
        const float line = before - 7.0f - nose;
        if (line < -1.0f || line > 60.0f || beside > 9.0f || !isShut(clock(world))) { return kFree; }
        return std::max(line, 0.0f);
    }
}

void Rolling::describe(ComponentType<Rolling>& type)
{
    type.field("train", &Rolling::train).tooltip("Which train it belongs to: 0 the goods, 1 the express.");
    type.field("behind", &Rolling::behind).tooltip("Metres from the nose of the train to the middle of this car.");
    type.field("half", &Rolling::half).tooltip("Metres from its middle to either bogie.");
    type.field("engine", &Rolling::engine);
}

void Rolling::onStart()
{
    for (Entity* child : entity().children())
    {
        if (child->name().rfind("Axle", 0) == 0) { axles_.push_back(child->handle()); }
        if (child->name() == "Rods") { rods_ = child->handle(); }
        if (child->name() == "Steam") { steam_ = child->handle(); }
    }
}

void Rolling::onUpdate(float)
{
    const Country::Train& timetable = Country::kTrains[std::clamp(train, 0, static_cast<int>(std::size(Country::kTrains)) - 1)];
    const float nose = Railway::nose(train, Railway::clock(world())), middle = nose - behind, total = Railway::total();
    const float along = timetable.east ? middle : total - middle;
    // In the hill at either end nobody sees it, and there it stays until its hour comes again.
    const bool out = middle > half && middle < total - half;
    if (out)
    {
        const float sign = timetable.east ? 1.0f : -1.0f;
        const Vector3 front = Railway::at(along + half * sign), back = Railway::at(along - half * sign), way = normalize(front - back);
        transform().position = (front + back) * 0.5f;
        transform().rotation = multiply(pointed(way), axisAngle({1.0f, 0.0f, 0.0f}, std::asin(std::clamp(way.y, -1.0f, 1.0f))));
        if (engine)
        {
            // The wheels go as far as the train does; the rods go round with the cranks and stay level.
            constexpr float kWheel = 0.74f, kCrank = 0.32f;
            const float turn = nose / kWheel;
            for (const EntityHandle& handle : axles_) { if (Entity* axle = world().find(handle)) { axle->transform().rotation = axisAngle({1.0f, 0.0f, 0.0f}, -turn); } }
            if (Entity* rods = world().find(rods_)) { rods->transform().position = {0.0f, kWheel + std::cos(turn) * kCrank, -std::sin(turn) * kCrank}; }
            strike(way, timetable.speed);
            const float before = (timetable.east ? Country::kLevelCrossing : total - Country::kLevelCrossing) - nose;
            if (!whistled_ && before < timetable.speed * 9.0f && before > 0.0f) { whistled_ = true; playSound(entity(), "Whistle"); }
            if (before < -100.0f) { whistled_ = false; }
        }
    }
    else if (out_) { transform().position = {0.0f, -60.0f, 0.0f}; }
    out_ = out;
    if (Entity* steam = world().find(steam_))
    {
        // As it comes out of the hill it is heard, and not all at once.
        const float loud = out ? std::clamp(std::min(middle, total - middle) / 60.0f, 0.0f, 1.0f) * (engine ? 1.0f : 0.8f) : 0.0f;
        if (AudioSource* source = steam->get<AudioSource>(); source != nullptr && std::fabs(loud - loud_) > 0.01f)
        {
            if (loud > 0.0f && loud_ <= 0.0f) { source->play(); }
            if (loud <= 0.0f && loud_ > 0.0f) { source->stop(); }
            source->volume = loud;
            loud_ = loud;
        }
    }
}

void Rolling::strike(const Vector3& way, float speed)
{
    // Four hundred tons do not stop for what is on the rails.
    const Vector3 here = transform().worldPosition(), f = normalize(flat(way)), r{-f.z, 0.0f, f.x};
    world().each<Car>([&](Car& car) {
        const Vector3 to = car.transform().worldPosition() - here;
        const float before = dot(to, f), beside = dot(to, r);
        RigidBody* body = car.entity().get<RigidBody>();
        if (body == nullptr || before < 2.0f || before > 7.6f || std::fabs(beside) > 2.5f || std::fabs(to.y) > 3.0f || dot(body->velocity, f) > speed * 0.7f) { return; }
        const float side = beside < 0.0f ? -1.0f : 1.0f;
        body->velocity = f * (speed * 1.15f) + r * (side * 7.0f) + Vector3{0.0f, 4.5f, 0.0f};
        body->angularVelocity = Vector3{0.0f, side * -2.6f, 0.0f} + f * (side * 2.2f);
        playSound(car.entity(), "Crash");
        car.hurt(55.0f, nullptr);
    });
    world().each<Person>([&](Person& one) {
        if (one.isSeated() || one.isDead()) { return; }
        const Vector3 to = one.transform().worldPosition() - here;
        const float before = dot(to, f);
        if (before > 3.5f && before < 6.4f && std::fabs(dot(to, r)) < 1.6f && std::fabs(to.y) < 2.5f)
        {
            const float side = dot(to, r) < 0.0f ? -1.0f : 1.0f;
            one.hurt(1000.0f, nullptr, here, {f * (std::min(speed, 16.0f) * 0.9f) + r * (side * 4.0f) + Vector3{0.0f, 3.0f, 0.0f}, std::nullopt});
        }
    });
}

void LevelCrossing::describe(ComponentType<LevelCrossing>&) {}

void LevelCrossing::onUpdate(float elapsed)
{
    const bool shut = Railway::isShut(Railway::clock(world()));
    if (shut != shut_)
    {
        shut_ = shut;
        since_ = 0.0f;
        if (const Entity* bell = childOf(entity(), "Bell")) { if (AudioSource* source = bell->get<AudioSource>()) { if (shut) { source->play(); } else { source->stop(); } } }
    }
    if (!shut_ && swing_ <= 0.0f) { return; }
    since_ += elapsed;
    // It takes a second or two to swing as far as it does, and some more to come to rest.
    swing_ = approach(swing_, shut_ ? 1.0f : 0.0f, elapsed * (shut_ ? 0.9f : 0.35f));
    const float lean = std::sin(since_ * 2.0f * kPi * 0.62f) * swing_ * 0.62f;
    for (Entity* child : entity().children())
    {
        if (child->name().rfind("Disc", 0) == 0)
        {
            // Turned as its post is, and about the way that one looks.
            const auto known = childOf(entity(), child->name() == "Disc 0" ? "Post 0" : "Post 1");
            if (known != nullptr) { child->transform().rotation = multiply(known->transform().rotation, axisAngle({0.0f, 0.0f, 1.0f}, lean)); }
        }
        if (child->name().rfind("Lamp", 0) == 0) { child->setEnabled(shut_ && std::fabs(lean) > 0.12f); }
    }
}

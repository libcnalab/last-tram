// SPDX-License-Identifier: MIT
#include "Rail.hpp"

#include "Car.hpp"
#include "Person.hpp"

CNA_GAMEPLAY_COMPONENT(RailCar, "LastTram.RailCar")

void RailCar::describe(ComponentType<RailCar>& type)
{
    type.field("line", &RailCar::line).tooltip("tram, the streetcar of line 6; or el, the elevated.");
    type.field("begin", &RailCar::begin).tooltip("Metres along the line where it is when the scene begins.");
    type.field("speed", &RailCar::speed).tooltip("Metres a second between stops.");
    type.field("follows", &RailCar::follows).tooltip("The car before it in a train.");
    type.field("gap", &RailCar::gap).tooltip("How far behind that one it runs.");
    type.field("floor", &RailCar::floor);
    type.field("halfLength", &RailCar::halfLength);
    type.field("aisle", &RailCar::aisle);
}

Vector3 RailCar::at(float along, Vector3* way) const
{
    along = std::fmod(std::fmod(along, total_) + total_, total_);
    for (std::size_t i = 0; i < points_.size(); ++i)
    {
        if (along > lengths_[i]) { along -= lengths_[i]; continue; }
        const Vector3 from = points_[i], to = points_[(i + 1) % points_.size()];
        if (way != nullptr) { *way = normalize(to - from); }
        return from + (to - from) * (along / lengths_[i]);
    }
    return points_.front();
}

void RailCar::onStart()
{
    const bool el = line == "el";
    height_ = el ? City::kElDeck - 0.95f + 0.3f : 0.03f;
    const auto take = [&](const float (*loop)[2], std::size_t count) { for (std::size_t i = 0; i < count; ++i) { points_.push_back({loop[i][0], height_, loop[i][1]}); } };
    if (el) { take(City::kEl, std::size(City::kEl)); } else { take(City::kTram, std::size(City::kTram)); }
    for (std::size_t i = 0; i < points_.size(); ++i) { lengths_.push_back(length(points_[(i + 1) % points_.size()] - points_[i])); total_ += lengths_.back(); }
    // A stop is where the line comes nearest to it.
    const auto stopAt = [&](float x, float z) {
        float best = 1.0e9f, where = 0.0f;
        for (float along = 0.0f; along < total_; along += 1.0f) { const float away = flatDistance(at(along), {x, 0.0f, z}); if (away < best) { best = away; where = along; } }
        stops_.push_back(where);
    };
    if (el) { for (const auto& stop : City::kElStops) { stopAt(stop[0], stop[1]); } } else { for (const auto& stop : City::kTramStops) { stopAt(stop[0], stop[1]); } }
    along_ = begin;
    if (!el) { speed = std::min(speed, 8.0f); }
    place();
    // Those who ride in it: one on every bench the scene has given it, each somebody else.
    int number = static_cast<int>(entity().name().size()) * 3 + (el ? 5 : 0);
    for (Entity* bench : entity().children())
    {
        if (bench->name().rfind("Bench", 0) != 0) { continue; }
        static constexpr const char* kRiders[] = {"Man1", "Lady1", "Man3", "Lady2", "Man5", "Man4", "Lady3", "Man2", "Lady4", "Man6"};
        const char* who = kRiders[static_cast<std::size_t>(number++) % std::size(kRiders)];
        for (const Stock::Figure& figure : Stock::kPeople)
        {
            if (std::string_view{figure.name} != who) { continue; }
            Entity* made = world().instantiate(AssetRef{Uuid::parse(figure.prefab)});
            Person* person = made != nullptr ? made->get<Person>() : nullptr;
            if (person == nullptr) { break; }
            person->idle = "Sit";
            person->mind = Mind::None;
            person->keep = true;
            person->sitIn(*bench, false, true);
            break;
        }
    }
}

void RailCar::place()
{
    // Its ends on the line, and the body between them: so it goes round a bend as a car on two bogies does.
    const Vector3 front = at(along_ + 3.6f), back = at(along_ - 3.6f), way = normalize(front - back);
    transform().position = (front + back) * 0.5f;
    transform().rotation = pointed(way);
}

Vector3 RailCar::door() const
{
    const Vector3 f = ahead(), right{-f.z, 0.0f, f.x};
    return transform().worldPosition() + right * (line == "el" ? 3.1f : 2.3f) + Vector3{0.0f, line == "el" ? 0.72f : 0.15f, 0.0f};
}

void RailCar::hurt(float amount, Entity* by)
{
    // Glass all round: whoever walks about in it, or sits on its benches, is behind nothing.
    std::vector<Person*> inside;
    for (Entity* one : entity().children())
    {
        if (Person* person = one->get<Person>(); person != nullptr && !person->isDead()) { inside.push_back(person); }
        for (Entity* below : one->children()) { if (Person* person = below->get<Person>(); person != nullptr && !person->isDead()) { inside.push_back(person); } }
    }
    if (inside.empty() || !dice().chance(0.4f)) { return; }
    inside[static_cast<std::size_t>(dice().below(static_cast<int>(inside.size())))]->hurt(amount, by, by != nullptr ? by->transform().worldPosition() : transform().worldPosition());
}

void RailCar::callTo(const Vector3& where, float before)
{
    if (stops_.empty() || total_ <= 0.0f) { return; }
    float best = 1.0e9f, stop = 0.0f;
    for (const float one : stops_) { if (const float away = flatDistance(at(one), where); away < best) { best = away; stop = one; } }
    float to = stop - std::fmod(along_, total_);
    if (to < 0.0f) { to += total_; }
    if (to <= before) { return; }
    along_ = stop - before;
    if (along_ < 0.0f) { along_ += total_; }
    pace_ = speed;
    wait_ = 0.0f;
    leaving_ = false;
    place();
}

void RailCar::onUpdate(float elapsed)
{
    if (elapsed <= 0.0f || total_ <= 0.0f) { return; }
    if (const Entity* leader = follows.get())
    {
        if (const RailCar* before = leader->get<RailCar>()) { along_ = before->along_ - gap; pace_ = before->pace_; place(); }
        return;
    }
    // How far the next stop is; and whether something stands on the rails.
    float next = 1.0e9f;
    const float here = std::fmod(along_, total_);
    for (const float stop : stops_) { float to = stop - here; if (to < -0.5f) { to += total_; } next = std::min(next, to); }
    float room = 60.0f;
    if (line != "el")
    {
        const Vector3 at_ = transform().worldPosition(), f = ahead(), r{-f.z, 0.0f, f.x};
        const auto consider = [&](const Vector3& there, float half) {
            const Vector3 to = there - at_;
            const float before = dot(to, f) - half - 5.6f, beside = std::fabs(dot(to, r));
            if (before > -2.0f && before < room && beside < 1.9f) { room = std::max(before, 0.0f); }
        };
        world().each<Car>([&](const Car& car) { consider(car.transform().worldPosition(), 2.2f); });
        world().each<Person>([&](const Person& one) { if (!one.isSeated() && !one.isDead()) { consider(one.transform().worldPosition(), 0.3f); } });
        world().each<RailCar>([&](const RailCar& other) { if (&other != this && other.line == line) { consider(other.transform().worldPosition(), 5.6f); } });
    }
    float wanted = speed;
    if (wait_ > 0.0f)
    {
        wait_ -= elapsed;
        wanted = 0.0f;
        if (wait_ <= 0.0f) { leaving_ = true; playSound(entity(), "Bell"); }
    }
    else if (!leaving_ && next < 0.6f) { wanted = 0.0f; if (pace_ < 0.15f) { wait_ = 7.0f; } }
    else
    {
        if (leaving_ && next > 3.0f) { leaving_ = false; }
        if (!leaving_) { wanted = std::min(wanted, std::sqrt(std::max(2.0f * 1.1f * (next - 0.3f), 0.04f))); }
    }
    wanted = std::min(wanted, std::max(room - 2.0f, 0.0f) * 0.7f);
    pace_ = approach(pace_, wanted, elapsed * (wanted > pace_ ? 0.9f : 2.2f));
    along_ += pace_ * elapsed;
    place();
    if (const Entity* rumble = childOf(entity(), "Rumble"))
    {
        if (AudioSource* source = rumble->get<AudioSource>())
        {
            const float loud = std::clamp(pace_ / 9.0f, 0.0f, 1.0f) * 0.7f;
            if (loud > 0.02f && source->volume <= 0.02f) { source->play(); }
            if (loud <= 0.02f && source->volume > 0.02f) { source->stop(); }
            source->volume = loud;
            source->pitch = std::clamp(-0.3f + pace_ / 12.0f, -1.0f, 1.0f);
        }
    }
}

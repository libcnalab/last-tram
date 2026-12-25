// SPDX-License-Identifier: MIT
#include "Animal.hpp"

#include "Car.hpp"
#include "Person.hpp"
#include "Player.hpp"

#include <array>

CNA_GAMEPLAY_COMPONENT(Animal, "LastTram.Animal")

struct Animal::Nature
{
    float walk, run;            ///< Metres a second.
    float stride, swing;        ///< Metres it goes with one round of its legs, and how far they swing, in radians.
    float turning;              ///< Radians a second.
    float neck, head;           ///< How far its neck bends to feed, and its head on that.
    float bows;                 ///< How far its body leans forward with it.
    float shy;                  ///< How near one comes before it goes out of one's way.
    float seen;                 ///< From how far away one sees it at all.
    float half;                 ///< From its middle to its feet before and behind; nought for a bird.
};

const Animal::Nature& Animal::nature() const
{
    static const std::array<Nature, 5> all{{
        {0.75f, 4.2f, 1.7f, 0.36f, 0.9f, 1.5f, 0.2f, 0.0f, 1.3f, 270.0f, 0.6f},      // A cow has time.
        {1.1f, 7.0f, 2.1f, 0.42f, 1.4f, 2.05f, -0.45f, 0.0f, 1.8f, 270.0f, 0.55f},
        {1.3f, 5.2f, 0.85f, 0.55f, 5.0f, 0.9f, 0.1f, 0.0f, 0.0f, 95.0f, 0.22f},
        {0.45f, 2.6f, 0.22f, 0.6f, 6.0f, 1.9f, 0.0f, 0.35f, 1.6f, 65.0f, 0.0f},
        {0.4f, 1.6f, 0.13f, 0.6f, 7.0f, 1.8f, 0.0f, 0.4f, 1.3f, 85.0f, 0.0f},
    }};
    return all[static_cast<std::size_t>(kind)];
}

void Animal::describe(ComponentType<Animal>& type)
{
    type.enumField("kind", &Animal::kind, {{"Cow", Beast::Cow}, {"Horse", Beast::Horse}, {"Dog", Beast::Dog}, {"Hen", Beast::Hen}, {"Pigeon", Beast::Pigeon}});
    type.field("reach", &Animal::reach).tooltip("How far from where it stands at the beginning it goes, in metres.");
}

void Animal::onStart()
{
    // Its own numbers, from its place: no two of a herd do the same, and none changes what else happens in a scene that is played by a script.
    home_ = transform().worldPosition();
    dice_ = Dice{static_cast<std::uint32_t>(static_cast<std::int32_t>(home_.x * 131.0f) * 7919 + static_cast<std::int32_t>(home_.z * 137.0f) * 104729) | 1u};
    for (int k = 0; k < 4; ++k) { (void)dice_.next(); }
    heading_ = headingOf(transform().forward() * -1.0f);
    high_ = home_.y;
    mood_ = dice_.chance(0.7f) ? Mood::Feed : Mood::Stand;
    left_ = dice_.between(1.0f, 9.0f);
    bow_ = mood_ == Mood::Feed ? 1.0f : 0.0f;
    clock_ = dice_.between(0.0f, 20.0f);
    voice_ = dice_.between(4.0f, 60.0f);
    spread_ = dice_.between(0.0f, 2.0f * kPi);
}

void Animal::startle(const Vector3& from, float after)
{
    if (mood_ == Mood::Fly || fright_ >= 0.0f) { return; }
    from_ = from;
    fright_ = std::max(after, 0.0f);
}

std::optional<float> Animal::ground(const Vector3& at) const
{
    const auto hit = raycast(world(), {at.x, high_ + 1.6f, at.z}, {0.0f, -1.0f, 0.0f}, 5.0f, &entity());
    // Higher or lower than one step of its own is a car, a wall, somebody's head, or the edge of a quay.
    return hit && std::abs(hit->point.y - high_) < 0.75f ? std::optional<float>{hit->point.y} : std::nullopt;
}

void Animal::turn(std::string_view piece, float pitch, float yaw, float roll)
{
    Entity* one = childOf(entity(), piece);
    if (one == nullptr && piece == "Head") { if (Entity* neck = childOf(entity(), "Neck")) { one = childOf(*neck, piece); } }
    if (one == nullptr) { return; }
    one->transform().rotation = combine(combine(axisAngle({1.0f, 0.0f, 0.0f}, pitch), axisAngle({0.0f, 0.0f, 1.0f}, roll)), axisAngle({0.0f, 1.0f, 0.0f}, yaw));
}

void Animal::call() { playSound(entity(), "Call"); }

void Animal::choose()
{
    const bool bird = kind == Beast::Hen || kind == Beast::Pigeon;
    left_ = bird ? dice_.between(1.2f, 5.0f) : dice_.between(6.0f, 26.0f);
    const float lot = dice_.share();
    mood_ = lot < (bird ? 0.5f : kind == Beast::Dog ? 0.25f : 0.62f) ? Mood::Feed : lot < (kind == Beast::Dog ? 0.65f : 0.78f) ? Mood::Stand : Mood::Walk;
    if (mood_ != Mood::Walk) { return; }
    const float way = dice_.between(0.0f, 2.0f * kPi), far = reach * std::sqrt(dice_.share());
    goal_ = home_ + aheadOf(way) * far;
    // Not all the way at once: a herd drifts over its pasture.
    const Vector3 off = flat(goal_ - transform().worldPosition());
    const float most = bird ? 2.5f : 7.0f;
    if (length(off) > most) { goal_ = transform().worldPosition() + normalize(off) * most; }
    left_ = 14.0f;
}

/** Who is near, a few times a second: whoever plays, others who walk there, and cars. */
void Animal::look()
{
    const Nature& own = nature();
    const Vector3 here = transform().worldPosition();
    const bool bird = kind == Beast::Hen || kind == Beast::Pigeon;
    Vector3 worst;
    float near = 1.0e9f;
    bool car = false;
    const auto tell = [&](const Vector3& at, float distance, bool drives) { if (distance < near) { near = distance; worst = at; car = drives; } };
    world().each<Person>([&](const Person& one) {
        const Vector3 at = one.entity().transform().worldPosition();
        if (std::abs(at.y - here.y) < 2.5f) { tell(at, flatDistance(at, here), false); }
    });
    world().each<Car>([&](const Car& one) {
        const Vector3 at = one.entity().transform().worldPosition();
        const float fast = std::abs(one.speed());
        // A car is as near as it will be in a moment.
        if (fast > 1.5f && std::abs(at.y - here.y) < 3.0f) { const float away = flatDistance(at, here) - 1.5f - fast * 0.35f; if (away < (bird ? 3.0f : 5.0f)) { tell(at, std::max(away, 0.1f) * 0.3f, true); } }
    });
    glance_ = near < 9.0f ? std::remainder(headingOf(worst - here) - heading_, 2.0f * kPi) : 0.0f;
    if (mood_ == Mood::Fly) { return; }

    if (kind == Beast::Dog)
    {
        const Player* player = theOnly<Player>(world());
        const float away = player != nullptr && player->isOnFoot() ? flatDistance(player->entity().transform().worldPosition(), here) : 1.0e9f;
        if (car && near < own.shy + 1.0f) { startle(worst); }
        else if (mood_ != Mood::Greet && mood_ != Mood::Run && tired_ <= 0.0f && away < 16.0f && flatDistance(home_, here) < reach + 12.0f) { mood_ = Mood::Greet; left_ = dice_.between(9.0f, 15.0f); barks_ = 3 + dice_.below(4); voice_ = 0.2f; }
        if (mood_ == Mood::Greet && player != nullptr) { goal_ = player->entity().transform().worldPosition(); if (away > 26.0f) { left_ = 0.0f; } }
        return;
    }
    if (near >= own.shy) { return; }
    if (kind == Beast::Pigeon)
    {
        // One that is nearly trodden on runs aside; when somebody runs at them, or drives, all of them go up.
        const Player* player = theOnly<Player>(world());
        const bool runs = player != nullptr && flatDistance(player->entity().transform().worldPosition(), here) < own.shy + 0.4f;
        if (car || runs)
        {
            startle(worst);
            if (Entity* flock = entity().parent()) { for (Entity* other : flock->children()) { if (Animal* one = other->get<Animal>(); one != nullptr && one != this) { one->startle(worst, dice_.between(0.03f, 0.55f)); } } }
            return;
        }
    }
    if (mood_ == Mood::Run) { return; }
    if (car) { startle(worst); return; }
    // Out of the way of whoever comes: a few steps, no more.
    const Vector3 off = flat(here - worst);
    mood_ = Mood::Walk;
    goal_ = here + (length(off) > 0.01f ? normalize(off) : aheadOf(heading_)) * (bird ? 1.6f : 2.5f);
    left_ = bird ? 1.2f : 4.0f;
    pace_ = std::max(pace_, bird ? own.run * 0.5f : 0.0f);
}

void Animal::step(float elapsed)
{
    const Nature& own = nature();
    Vector3 here = transform().worldPosition();
    const Vector3 off = flat(goal_ - here);
    const float far = length(off), stop = mood_ == Mood::Greet ? 1.9f : own.half * 0.4f + 0.12f;
    float wanted = 0.0f;
    if (mood_ == Mood::Walk) { wanted = far > stop ? own.walk : 0.0f; }
    else if (mood_ == Mood::Run) { wanted = far > stop ? own.run : 0.0f; }
    else if (mood_ == Mood::Greet) { wanted = far > stop + 3.0f ? own.run : far > stop ? own.walk : 0.0f; }
    if (mood_ == Mood::Greet || wanted > 0.0f)
    {
        const float to = far > 0.05f ? headingOf(off) : heading_, wrong = std::abs(std::remainder(to - heading_, 2.0f * kPi));
        heading_ = turnTowards(heading_, to, own.turning * (mood_ == Mood::Run ? 2.2f : 1.0f) * elapsed);
        if (wrong > 1.1f) { wanted = std::min(wanted, own.walk * 0.45f); }      // Round first, and then away.
    }
    if ((mood_ == Mood::Walk || mood_ == Mood::Run) && far <= stop) { left_ = 0.0f; }
    pace_ = approach(pace_, wanted, elapsed * (own.run * 1.6f));
    if (pace_ < 0.02f) { return; }

    // The ground a little further on, and what stands there: a few times a second.
    const Vector3 ahead = aheadOf(heading_);
    watch_ -= elapsed;
    if (watch_ <= 0.0f)
    {
        watch_ = own.half > 0.0f ? 0.2f : 0.1f;
        const float before = own.half + 0.25f + pace_ * 0.3f;
        const auto floor = ground(here + ahead * before);
        if (!floor || raycast(world(), here + Vector3{0.0f, own.half > 0.4f ? 0.7f : 0.18f, 0.0f}, ahead, before + 0.3f, &entity()))
        {
            pace_ = 0.0f;
            left_ = mood_ == Mood::Greet ? left_ : 0.0f;
            goal_ = mood_ == Mood::Run ? home_ : here;
            return;
        }
        if (own.half > 0.0f)
        {
            if (const auto behind = ground(here - ahead * own.half)) { lean_ = std::atan2(*behind - *floor, before + own.half); }
        }
    }
    here = here + ahead * (pace_ * elapsed);
    const auto under = ground(here);
    if (under) { high_ = approach(high_, *under, elapsed * (0.6f + pace_)); }
    transform().setWorldPosition({here.x, high_, here.z});
    stride_ = std::fmod(stride_ + pace_ / own.stride * elapsed * (mood_ == Mood::Run ? 0.62f : 1.0f), 1.0f);
}

void Animal::fly(float elapsed)
{
    Vector3 here = transform().worldPosition();
    Vector3 to;
    if (mood_ == Mood::Fly)
    {
        // Round the place, each on a ring of its own; the birds of one flock keep together.
        spread_ += elapsed * 0.62f;
        const float ring = 11.0f + std::fmod(home_.x * 3.7f + home_.z, 1.0f) * 4.0f;
        to = home_ + Vector3{std::sin(spread_ * 0.15f + clock_ * 0.55f) * ring, 10.0f + 2.5f * std::sin(clock_ * 0.4f + spread_), std::cos(spread_ * 0.15f + clock_ * 0.55f) * ring};
        if (left_ <= 0.0f)
        {
            const Player* player = theOnly<Player>(world());
            if (player == nullptr || flatDistance(player->entity().transform().worldPosition(), home_) > reach + 6.0f) { mood_ = Mood::Land; goal_ = home_ + aheadOf(dice_.between(0.0f, 2.0f * kPi)) * (reach * std::sqrt(dice_.share())); goal_.y = home_.y; left_ = 12.0f; }
            else { left_ = 3.0f; }
        }
    }
    else { to = goal_; }
    const Vector3 off = to - here;
    const float far = length(off);
    // Down more slowly the nearer the ground is.
    const float fast = mood_ == Mood::Land ? std::clamp(far * 1.3f, 0.9f, 7.5f) : 8.5f;
    if (far > 0.01f) { speed_ = speed_ + (off * (fast / far) - speed_) * std::min(elapsed * (mood_ == Mood::Land ? 3.2f : 1.7f), 1.0f); }
    here = here + speed_ * elapsed;
    if (mood_ == Mood::Land && (far < 0.25f || left_ <= 0.0f || here.y <= home_.y + 0.02f))
    {
        high_ = home_.y;
        if (const auto floor = ground(here)) { high_ = *floor; }
        here.y = high_;
        mood_ = Mood::Stand;
        left_ = dice_.between(0.5f, 2.0f);
        speed_ = {};
    }
    if (length(flat(speed_)) > 0.4f) { heading_ = turnTowards(heading_, headingOf(speed_), 6.0f * elapsed); }
    transform().setWorldPosition(here);
}

void Animal::pose(float elapsed)
{
    const Nature& own = nature();
    const bool bird = kind == Beast::Hen || kind == Beast::Pigeon, aloft = mood_ == Mood::Fly || mood_ == Mood::Land;
    // The neck: down to what it eats, up when something comes.
    const bool feeds = mood_ == Mood::Feed && pace_ < 0.05f;
    float wanted = feeds ? 1.0f : 0.0f;
    if (bird && feeds) { const float beat = std::fmod(clock_ * 1.9f, 3.0f); wanted = beat < 2.0f ? 0.55f + 0.45f * std::cos(beat * 2.0f * kPi) : 0.1f; }      // Two pecks, and a look round.
    bow_ = approach(bow_, wanted, elapsed * (bird ? 9.0f : 0.75f));
    const float chews = feeds && !bird ? 0.05f * std::sin(clock_ * 5.0f) : 0.0f;
    float side = 0.0f;
    if (!feeds && !aloft) { side = std::clamp(glance_, -0.9f, 0.9f) + 0.12f * std::sin(clock_ * 0.7f); }
    const float nod = !bird ? 0.05f * std::sin(stride_ * 4.0f * kPi) * std::min(pace_, 1.0f) : pace_ > 0.05f ? 0.35f * std::sin(stride_ * 2.0f * kPi) : 0.0f;
    const float smooth = bow_ * bow_ * (3.0f - 2.0f * bow_);
    turn("Neck", smooth * own.neck + nod + (mood_ == Mood::Greet ? -0.25f : 0.0f), feeds ? 0.25f * std::sin(clock_ * 0.35f) : side * 0.5f);
    turn("Head", smooth * own.head + chews, side * 0.5f);

    // The legs: at a walk one after another, at a run crosswise.
    const float most = own.swing * std::clamp(pace_ / std::max(own.walk, 0.1f), 0.0f, 1.0f) * (mood_ == Mood::Run ? 1.35f : 1.0f);
    const auto swing = [&](float offset) { return most * std::sin((stride_ + offset) * 2.0f * kPi); };
    if (bird) { turn("LegL", aloft ? 1.2f : swing(0.0f)); turn("LegR", aloft ? 1.2f : swing(0.5f)); }
    else
    {
        const bool trots = pace_ > own.walk * 1.6f;
        turn("LegFL", swing(0.25f)); turn("LegHL", swing(trots ? 0.75f : 0.0f));
        turn("LegFR", swing(0.75f)); turn("LegHR", swing(trots ? 0.25f : 0.5f));
        // Flies are kept off, a master is greeted.
        const float beat = kind == Beast::Dog ? (mood_ == Mood::Greet ? 0.75f * std::sin(clock_ * 17.0f) : 0.2f * std::sin(clock_ * 3.0f)) : 0.4f * std::max(0.0f, std::sin(clock_ * 0.8f)) * std::sin(clock_ * 4.3f);
        turn("Tail", pace_ > own.walk * 1.6f ? 0.7f : 0.0f, kind == Beast::Dog ? beat : 0.0f, kind == Beast::Dog ? 0.0f : beat);
    }
    if (bird)
    {
        const bool beats = aloft || (kind == Beast::Hen && mood_ == Mood::Run);
        const float up = beats ? 0.15f + 0.95f * std::sin(clock_ * (mood_ == Mood::Land ? 38.0f : 46.0f)) : 0.0f;
        for (const std::string_view name : {std::string_view{"WingL"}, std::string_view{"WingR"}}) { if (Entity* wing = childOf(entity(), name); wing != nullptr && wing->isEnabled() != beats) { wing->setEnabled(beats); } }
        if (beats) { turn("WingL", 0.0f, 0.0f, up); turn("WingR", 0.0f, 0.0f, -up); }
    }
    const float pitch = aloft ? -0.15f : lean_ + smooth * own.bows;
    transform().rotation = combine(axisAngle({1.0f, 0.0f, 0.0f}, pitch), turned(heading_));
}

void Animal::onUpdate(float elapsed)
{
    Vector3 eye;
    world().each<Camera>([&](const Camera& camera) { if (camera.isPrimary) { eye = camera.entity().transform().worldPosition(); } });
    const Vector3 here = transform().worldPosition();
    if (length(here - eye) > nature().seen) { return; }

    if (!stands_)
    {
        stands_ = true;
        if (const auto floor = ground(here)) { home_.y = high_ = *floor; transform().setWorldPosition({here.x, high_, here.z}); }
    }
    clock_ += elapsed;
    left_ -= elapsed;
    feel_ -= elapsed;
    voice_ -= elapsed;
    tired_ = std::max(tired_ - elapsed, 0.0f);
    const bool aloft = mood_ == Mood::Fly || mood_ == Mood::Land;
    if (feel_ <= 0.0f) { feel_ = 0.22f; look(); }
    if (fright_ >= 0.0f && (fright_ -= elapsed) < 0.0f)
    {
        fright_ = -1.0f;
        const Vector3 off = flat(here - from_), away = length(off) > 0.05f ? normalize(off) : aheadOf(heading_);
        if (kind == Beast::Pigeon)
        {
            mood_ = Mood::Fly;
            left_ = dice_.between(9.0f, 16.0f);
            speed_ = away * 2.5f + Vector3{0.0f, 3.6f, 0.0f};
            if (dice_.chance(0.4f)) { call(); }
        }
        else
        {
            mood_ = Mood::Run;
            left_ = kind == Beast::Hen ? 1.6f : 4.5f;
            goal_ = here + away * (kind == Beast::Hen ? 5.0f : 18.0f);
            // Not out of its pasture: along the edge of it, then.
            if (flatDistance(goal_, home_) > reach * 1.25f) { goal_ = home_ + normalize(flat(goal_ - home_)) * reach; }
            if (kind == Beast::Hen) { call(); }
        }
    }
    else if (left_ <= 0.0f && !aloft)
    {
        if (mood_ == Mood::Greet) { tired_ = 25.0f; mood_ = Mood::Walk; goal_ = home_; left_ = 20.0f; }
        else { choose(); }
    }
    if (aloft || mood_ == Mood::Fly) { fly(elapsed); } else { step(elapsed); }
    if (voice_ <= 0.0f)
    {
        if (kind == Beast::Dog) { if (mood_ == Mood::Greet && barks_ > 0) { --barks_; call(); voice_ = dice_.between(0.35f, 0.9f); } else { voice_ = 1.0f; } }
        else { if (kind != Beast::Pigeon && kind != Beast::Horse) { call(); } voice_ = kind == Beast::Cow ? dice_.between(35.0f, 150.0f) : dice_.between(5.0f, 22.0f); }
    }
    pose(elapsed);
}

// SPDX-License-Identifier: MIT
#include "Person.hpp"
#include "Lips.hpp"

#include "Rail.hpp"

#include "Car.hpp"
#include "FollowCamera.hpp"
#include "Game.hpp"
#include "Moves.hpp"
#include "Player.hpp"
#include "Roads.hpp"
#include "Traffic.hpp"
#include "Weather.hpp"

CNA_GAMEPLAY_COMPONENT(Person, "LastTram.Person")
CNA_GAMEPLAY_COMPONENT(Usable, "LastTram.Usable")

namespace
{
    struct ArmInfo { const char* held; const char* sound; float damage, every, spread, reach; int rounds, pellets; float reload; };
    constexpr ArmInfo kArms[] = {
        {"", "", 0, 1, 0, 0, 0, 0, 0},
        {"", "Blow", 10, 0.55f, 0, 1.3f, 0, 0, 0},
        {"Bat", "Blow", 28, 0.8f, 0, 1.8f, 0, 0, 0},
        {"Pistol", "Shot", 30, 0.42f, 0.02f, 70, 7, 1, 1.4f},
        {"Shotgun", "Blast", 15, 0.9f, 0.075f, 40, 2, 8, 2.0f},
        {"Tommy", "Burst", 20, 0.095f, 0.045f, 70, 50, 1, 2.6f},
    };
    const ArmInfo& infoOf(Arm arm) { return kArms[static_cast<int>(arm)]; }
    float paceOf(std::string_view clip)
    {
        for (const MoveInfo& move : kMoves) { if (clip == move.name) { return move.speed; } }
        return 1.0f;
    }
}

void Person::describe(ComponentType<Person>& type)
{
    type.field("health", &Person::health);
    type.enumField("faction", &Person::faction, {{"Civilian", Faction::Civilian}, {"Police", Faction::Police}, {"Friends", Faction::Friends}, {"Rivals", Faction::Rivals}, {"Player", Faction::Player}, {"Mob", Faction::Mob}});
    type.enumField("arm", &Person::arm, {{"None", Arm::None}, {"Fists", Arm::Fists}, {"Bat", Arm::Bat}, {"Pistol", Arm::Pistol}, {"Shotgun", Arm::Shotgun}, {"Tommy", Arm::Tommy}});
    type.enumField("mind", &Person::mind, {{"None", Mind::None}, {"Stroll", Mind::Stroll}, {"Stand", Mind::Stand}, {"Guard", Mind::Guard}, {"Attack", Mind::Attack}, {"Follow", Mind::Follow}, {"Flee", Mind::Flee}, {"Cower", Mind::Cower}, {"Pace", Mind::Pace}});
    type.field("paceTo", &Person::paceTo).tooltip("For a mind that paces: so far from where it stands it goes, and comes back.");
    type.field("walk", &Person::walk).tooltip("The animation it walks with: Walk, WalkCasual, WalkStern, WalkLady, Limp.");
    type.field("idle", &Person::idle).tooltip("The animation it stands with: Idle, Wait, Talk, Argue, Smoke, Sad.");
    type.field("accuracy", &Person::accuracy).range(0.0f, 1.0f);
    type.field("sight", &Person::sight).tooltip("How far it sees, in metres.");
    type.field("follows", &Person::follows);
    type.field("grit", &Person::grit).range(0.0f, 1.0f).tooltip("How likely it is that somebody of the street fights for the car he is had out of.");
    type.field("keep", &Person::keep).tooltip("Stays when it is far away or dead: somebody of a mission.");
    type.field("spare", &Person::spare).tooltip("Rounds that are not in the weapon. Only whoever plays counts them.");
    type.field("bounty", &Person::bounty).tooltip("One of the town's gangsters: in a free ride there is money for whoever outlives him.");
}

void Usable::describe(ComponentType<Usable>& type)
{
    type.field("prompt", &Usable::prompt).tooltip("What the player is told: Talk, Open, Take.");
    type.field("signal", &Usable::signal).tooltip("What a Sequence's \"wait for\" waits for.");
    type.field("reach", &Usable::reach);
    type.field("once", &Usable::once);
}

void Person::become(Mind wanted)
{
    mind = wanted;
    if (wanted == Mind::Attack) { calm_ = Mind::Guard; mood_ = 8.0f; }
    else if (wanted != Mind::Flee && wanted != Mind::Cower) { calm_ = wanted; }
    look_ = 0.0f;
}

int Person::roundsOf(Arm arm) { return infoOf(arm).rounds; }

Arm Person::leaves() const
{
    if (!isDead() || taken_) { return Arm::None; }
    if (arm >= Arm::Pistol) { return arm; }
    // An officer has his revolver in its holster, and a man of the mob something under his coat, drawn or not.
    return faction == Faction::Police || faction == Faction::Rivals || faction == Faction::Mob || bounty ? Arm::Pistol : Arm::None;
}

void Person::onStart()
{
    const Vector3 ahead = rotate(transform().world().rotation, {0.0f, 0.0f, 1.0f});
    heading_ = headingOf(ahead);
    before_ = transform().worldPosition();
    home_ = before_;
    loaded_ = infoOf(arm).rounds;
    calm_ = mind == Mind::Attack ? Mind::Guard : mind == Mind::Flee || mind == Mind::Cower ? Mind::Stand : mind;
    lane_ = dice().between(-1.0f, 1.0f);
    pace_ = paceOf(walk) * dice().between(0.92f, 1.08f);
    look_ = dice().share() * 0.4f;
}

Vector3 Person::chest() const { return transform().worldPosition() + Vector3{0.0f, seated_ ? 0.7f : crouched_ ? 0.8f : 1.35f, 0.0f}; }

void Person::crouch(bool down)
{
    if (down == crouched_ || seated_ || isDead()) { return; }
    crouched_ = down;
    // What can be hit of it is as high as it is now.
    if (CapsuleCollider* body = entity().get<CapsuleCollider>()) { body->height = down ? 1.15f : 1.78f; body->center.y = body->height * 0.5f; }
}

bool Person::isFoeOf(const Person& other) const
{
    if (&other == this || other.isDead()) { return false; }
    const auto ours = [](Faction f) { return f == Faction::Player || f == Faction::Friends; };
    if (faction == Faction::Rivals) { return ours(other.faction); }
    if (ours(faction)) { return other.faction == Faction::Rivals || (faction == Faction::Friends && other.faction == Faction::Police && false); }
    if (faction == Faction::Police)
    {
        const Game* game = theOnly<Game>(world());
        return other.faction == Faction::Player && game != nullptr && game->wanted() >= 3;
    }
    return false;
}

bool Person::sees(const Vector3& point, const Entity* whom) const
{
    const Vector3 from = chest() + Vector3{0.0f, 0.25f, 0.0f}, way = point - from;
    const float far = length(way);
    if (far > sight) { return false; }
    if (far < 0.5f) { return true; }
    const auto hit = raycastOver(world(), from, way * (1.0f / far), far, &entity());
    if (!hit) { return true; }
    // What is in the way may be the one looked at, or the car they sit in.
    for (const Entity* at = hit->entity; at != nullptr; at = at->parent()) { if (at == whom) { return true; } }
    for (const Entity* at = whom; at != nullptr; at = at->parent()) { if (at == hit->entity) { return true; } }
    // Or any part of it: its cabin is a collider of its own, below the car and not above whoever sits in it.
    for (const Entity* own = whom != nullptr ? whom->parent() : nullptr; own != nullptr; own = own->parent())
    {
        if (own->get<Car>() == nullptr && own->get<RailCar>() == nullptr) { continue; }
        for (const Entity* at = hit->entity; at != nullptr; at = at->parent()) { if (at == own) { return true; } }
    }
    return hit->distance > far - 0.6f;
}

Person* Person::findFoe()
{
    Person* nearest = nullptr;
    float best = sight;
    const Vector3 here = transform().worldPosition();
    world().each<Person>([&](Person& other) {
        if (!isFoeOf(other)) { return; }
        const float away = length(other.transform().worldPosition() - here);
        if (away < best && sees(other.chest(), &other.entity())) { best = away; nearest = &other; }
    });
    return nearest;
}

void Person::take(Arm which)
{
    if (arm == which) { return; }
    arm = which;
    loaded_ = infoOf(arm).rounds;
    reloading_ = 0.0f;
    ready_ = 0.3f;
}

void Person::aim(std::optional<Vector3> at) { aimed_ = arm >= Arm::Pistol ? at : std::nullopt; }

void Person::reload()
{
    const ArmInfo& info = infoOf(arm);
    if (info.rounds == 0 || loaded_ == info.rounds || reloading_ > 0.0f) { return; }
    if (faction == Faction::Player && spare <= 0) { return; }
    reloading_ = info.reload;
    playSound(entity(), "Reload");
}

void Person::act(const std::string& clip)
{
    if (ModelAnimation* animation = entity().get<ModelAnimation>())
    {
        animation->playOver("Spine", clip, false);
        acting_ = 0.6f;
    }
}

bool Person::fire(const Vector3& at)
{
    const ArmInfo& info = infoOf(arm);
    if (arm == Arm::None || isDead() || ready_ > 0.0f || reloading_ > 0.0f) { return false; }
    ready_ = info.every;
    const Vector3 from = chest() + aheadOf(heading_) * 0.35f + Vector3{0.0f, 0.1f, 0.0f};
    Game* game = theOnly<Game>(world());
    if (arm <= Arm::Bat)
    {
        act(dice().chance(0.5f) ? "Punch" : "Punch2");
        playSound(entity(), "Swing");
        // Whoever stands before it, within reach.
        Person* struck = nullptr;
        float best = info.reach;
        world().each<Person>([&](Person& other) {
            if (&other == this || other.isDead()) { return; }
            const Vector3 to = other.transform().worldPosition() - transform().worldPosition();
            const float away = length(flat(to));
            if (away < best && std::fabs(to.y) < 1.5f && dot(normalize(flat(to)), aheadOf(heading_)) > 0.5f) { best = away; struck = &other; }
        });
        if (struck != nullptr) { struck->hurt(info.damage * power_, &entity(), transform().worldPosition()); playSound(entity(), "Blow"); }
        power_ = 1.0f;
        if (game != nullptr && struck != nullptr && faction == Faction::Player) { game->crime(struck->faction == Faction::Police ? 3 : 1, transform().worldPosition(), "assault"); }
        return true;
    }
    if (loaded_ <= 0) { playSound(entity(), "Empty"); reload(); return false; }
    --loaded_;
    playSound(entity(), info.sound);
    flash_ = 0.07f;
    if (ModelAnimation* animation = entity().get<ModelAnimation>(); animation != nullptr && arm != Arm::Tommy) { acting_ = 0.2f; }
    Vector3 way = at - from;
    const float far = std::max(length(way), 0.01f);
    way = way * (1.0f / far);
    const Vector3 side = normalize(cross(way, {0.0f, 1.0f, 0.0f})), up = cross(side, way);
    for (int pellet = 0; pellet < info.pellets; ++pellet)
    {
        const float wide = (info.spread + (1.0f - accuracy) * 0.07f) * (crouched_ ? 0.6f : 1.0f);
        const Vector3 shot = normalize(way + side * dice().between(-wide, wide) + up * dice().between(-wide, wide));
        // Out of a car or a streetcar the shot goes through what one sits in: glass, and an open window.
        auto hit = raycastOver(world(), from, shot, info.reach, &entity());
        float before = 0.0f;  // How far from the muzzle the last cast began.
        if (seated_)
        {
            Vector3 origin = from;
            float left = info.reach;
            const auto mine = [this](const Entity* struck) {
                for (const Entity* at = struck; at != nullptr; at = at->parent()) { for (const Entity* own = entity().parent(); own != nullptr; own = own->parent()) { if (at == own) { return true; } } }
                return false;
            };
            for (int tries = 0; tries < 26 && hit && mine(hit->entity); ++tries)
            {
                const float skip = hit->distance + 0.6f;
                origin = origin + shot * skip;
                before += skip;
                left -= skip;
                hit = left > 0.0f ? raycastOver(world(), origin, shot, left, &entity()) : std::nullopt;
            }
        }
        // A wheel has no collider that would stop a shot: whether one is in the way, before whatever was struck, is
        // asked of every car. A shot that finds a wheel does that and nothing else.
        if (force >= 1.0f || dice().chance(force))
        {
            const float reach = hit ? before + hit->distance + 0.35f : info.reach;
            bool wheel = false;
            Vector3 where;
            world().each<Car>([&](Car& car) {
                if (wheel) { return; }
                for (const Entity* own = entity().parent(); own != nullptr; own = own->parent()) { if (own == &car.entity()) { return; } }
                wheel = car.shotAtWheel(from, shot, reach, where);
            });
            if (wheel) { if (game != nullptr) { game->spark(where, shot * -1.0f, false); } continue; }
        }
        if (!hit) { continue; }
        Person* struck = nullptr;
        Car* dented = nullptr;
        RailCar* railed = nullptr;
        for (Entity* one = hit->entity; one != nullptr && struck == nullptr && dented == nullptr && railed == nullptr; one = one->parent()) { struck = one->get<Person>(); dented = one->get<Car>(); railed = one->get<RailCar>(); }
        if (struck != nullptr && struck != this) { struck->hurt(info.damage * force * (hit->point.y - struck->transform().worldPosition().y > 1.5f ? 2.2f : 1.0f), &entity(), from, {std::nullopt, hit->point}); }
        else if (dented != nullptr) { dented->hurt(info.damage * force * 0.25f, &entity()); }
        else if (railed != nullptr) { railed->hurt(info.damage * force * 0.6f, &entity()); }
        if (game != nullptr) { game->spark(hit->point, hit->normal, struck != nullptr); }
    }
    if (game != nullptr) { game->shotFired(from, entity()); }
    return true;
}

void Person::attack(Entity& whom)
{
    foe_ = whom.handle();
    mind = Mind::Attack;
    mood_ = 8.0f;
    look_ = 0.0f;
}

void Person::defend(Entity& thief, Car& own)
{
    attack(thief);
    robbed_ = own.entity().handle();
    tugs_ = after_ = 0.0f;
    seenOff_ = false;
    // Most have nothing but their fists. Some keep a bat under the seat, and a few what is against the law.
    arm = Arm::None;
    take(dice().chance(0.08f) ? Arm::Pistol : dice().chance(0.2f) ? Arm::Bat : Arm::Fists);
    ready_ = 0.9f;
    if (Game* game = theOnly<Game>(world())) { game->cry(*this, dice().below(4)); }
}

void Person::winBack(float elapsed)
{
    Entity* own = world().find(robbed_);
    Entity* thief = world().find(foe_);
    Car* car = own != nullptr ? own->get<Car>() : nullptr;
    Person* by = thief != nullptr ? thief->get<Person>() : nullptr;
    Game* game = theOnly<Game>(world());
    const auto letGo = [&](int says, bool runs) {
        robbed_ = {};
        aim(std::nullopt);
        take(Arm::None);
        go({});
        mind = calm_;
        if (runs && thief != nullptr) { flee(thief->transform().worldPosition(), dice().between(8.0f, 13.0f)); }
        if (game != nullptr && says >= 0) { game->cry(*this, says); }
    };
    if (car == nullptr || by == nullptr || car->isWreck()) { letGo(-1, car != nullptr); return; }
    const Vector3 here = transform().worldPosition(), there = thief->transform().worldPosition();
    const float off = flatDistance(here, there);
    if (!by->isDead() && by->arm >= Arm::Pistol && arm < Arm::Pistol && !by->isSeated() && off < 25.0f) { letGo(5, true); return; }
    if (health < 35.0f) { letGo(dice().chance(0.5f) ? 4 : 6, true); return; }
    Player* player = thief->get<Player>();
    const bool sits = player != nullptr && player->car() == car;
    if (sits && std::fabs(car->speed()) > 3.0f)
    {
        // It drives off with him behind it. A gun he goes on firing as long as he sees it; else he runs until his breath is gone.
        after_ += elapsed;
        tugs_ = 0.0f;
        if (after_ > 5.0f || off > (arm >= Arm::Pistol ? 40.0f : 18.0f)) { letGo(9, false); return; }
        if (arm >= Arm::Pistol) { fight(elapsed); return; }
        const Vector3 to = normalize(flat(there - here));
        face(headingOf(to));
        go(to * 4.2f);
        return;
    }
    // While the thief is on his feet and near, it is he who has to be seen off; and not before he is does one get in.
    // He does not run after him through half the town: his car stands open behind him.
    const bool was = seenOff_;
    seenOff_ = !sits && (by->isDead() || off > 9.0f || flatDistance(here, car->transform().worldPosition()) > 14.0f || (seenOff_ && off > 3.5f));
    if (seenOff_ && !was) { after_ = 0.0f; }
    if (!sits && !seenOff_) { tugs_ = 0.0f; fight(elapsed); return; }
    const int side = car->sideOf(here);
    const Vector3 door = car->door(side == 0), way = flat(door - here);
    const float left = length(way);
    if (left > 0.45f)
    {
        aim(std::nullopt);
        after_ += elapsed;
        if (after_ > 9.0f || left > 30.0f) { letGo(9, false); return; }
        face(headingOf(way));
        go(normalize(way) * std::clamp(left * 4.0f, 1.0f, 3.4f));
        return;
    }
    go({});
    const Vector3 middle = flat(car->transform().worldPosition() - here);
    if (length(middle) > 0.1f) { face(headingOf(middle)); }
    tugs_ += elapsed;
    car->swing(side, 0.6f);
    if (sits)
    {
        // A moment for whoever sits there to put his foot down.
        if (tugs_ > 1.1f && player->isHadOut(*this, side)) { tugs_ = -1.0f; after_ = 0.0f; }
        return;
    }
    if (tugs_ < 0.5f || car->atWheel() != nullptr) { if (tugs_ > 3.0f) { letGo(9, false); } return; }
    letGo(7 + dice().below(2), false);
    car->seat(*this, 0);
    car->joinTown();
    if (Traffic* town = theOnly<Traffic>(world())) { town->adopt(*car); }
}

void Person::flee(const Vector3& from, float seconds)
{
    threat_ = from;
    mind = Mind::Flee;
    mood_ = seconds;
}

void Person::hear(const Vector3& where, Entity* by)
{
    if (isDead() || seated_ || by == &entity()) { return; }
    const float away = length(where - transform().worldPosition());
    // The town's gangsters let a shot pass that is not meant for them; one fired beside them is.
    if (const Person* shooter = by != nullptr ? by->get<Person>() : nullptr; faction == Faction::Mob && shooter != nullptr && shooter->faction == Faction::Player && away < 14.0f)
    {
        if (Game* game = theOnly<Game>(world())) { game->rouse(transform().worldPosition(), *by); }
        return;
    }
    if (faction == Faction::Civilian && away < 34.0f && mind != Mind::None && !(defends() && arm >= Arm::Pistol))
    {
        threat_ = where;
        mind = dice().chance(0.25f) && away < 9.0f ? Mind::Cower : Mind::Flee;
        mood_ = dice().between(7.0f, 12.0f);
    }
    else if ((mind == Mind::Guard || mind == Mind::Stand || mind == Mind::Stroll) && faction != Faction::Civilian && away < 60.0f)
    {
        const Person* shooter = by != nullptr ? by->get<Person>() : nullptr;
        if (shooter != nullptr && isFoeOf(*shooter)) { foe_ = by->handle(); mind = Mind::Attack; mood_ = 8.0f; }
    }
}

void Person::hurt(float amount, Entity* by, const Vector3& from, const Blow& blow)
{
    if (isDead() || (unhurt && amount < 10000.0f)) { return; }
    // One against many: what hits the player hits less hard.
    health -= faction == Faction::Player ? amount * 0.4f : faction == Faction::Friends ? amount * 0.6f : amount;
    Game* game = theOnly<Game>(world());
    Person* attacker = by != nullptr ? by->get<Person>() : nullptr;
    if (attacker != nullptr && attacker->faction == Faction::Player && game != nullptr && faction != Faction::Rivals)
    {
        game->crime(faction == Faction::Police ? 3 : 2, transform().worldPosition(), "assault");
    }
    if (faction == Faction::Mob && attacker != nullptr && attacker->faction == Faction::Player && game != nullptr) { game->rouse(transform().worldPosition(), *by); }
    if (health <= 0.0f)
    {
        // What a weapon gives, more for the eye than by the book; and somebody with none, as a story has it, just goes down.
        static constexpr float kPush[] = {0.6f, 1.6f, 2.6f, 1.5f, 4.2f, 1.7f};
        const Vector3 away = flat(transform().worldPosition() - from);
        const Vector3 push = blow.push ? *blow.push : attacker != nullptr && length(away) > 0.05f ? normalize(away) * kPush[static_cast<int>(attacker->arm)] : Vector3{};
        die(from, push, blow.at);
        return;
    }
    act("Hit");
    if (FollowCamera* camera = faction == Faction::Player ? theOnly<FollowCamera>(world()) : nullptr) { camera->feel(std::min(0.3f + amount * 0.02f, 1.0f), 0.5f, 0.2f); }
    if (defends()) { mood_ = 8.0f; }  // He has had enough when he says so.
    else if (faction == Faction::Civilian && mind != Mind::None) { threat_ = from; mind = Mind::Flee; mood_ = 10.0f; }
    else if (attacker != nullptr && mind != Mind::None && faction != Faction::Player && attacker->faction != faction) { foe_ = by->handle(); mind = Mind::Attack; mood_ = 8.0f; }
}

void Person::die(const Vector3& from, const Vector3& push, const std::optional<Vector3>& at)
{
    health = 0.0f;
    if (const Entity* hand = childOf(entity(), "Hand")) { if (Entity* thing = childOf(*hand, "Umbrella")) { thing->setEnabled(false); } }
    // On its feet and not in anything that moves: it falls by its weight, at once when it was running or is thrown.
    // Away from what struck it. What was filmed of a fall on the face is a leap: whoever is struck from behind has only
    // his weight, if he has that.
    const bool behind = dot(flat(from - transform().worldPosition()), aheadOf(heading_)) < 0.0f, weighs = !seated_ && !inside_ && entity().parent() == nullptr;
    const bool thrown = length(push) > 3.5f || speed_ > 2.2f || (behind && weighs);
    push_ = push + aheadOf(heading_) * (speed_ > 0.4f && !seated_ ? speed_ * 0.8f : 0.0f);
    struck_ = at;
    falls_ = !weighs ? 0.0f : thrown ? 0.1f : 0.3f;
    slumps_ = !seated_ || standing_ ? 0.0f : driving_ ? 1.0f : 0.4f;
    aimed_.reset();
    wish_ = {};
    if (seated_) { lowerGun(); seated_ = false; }
    if (ModelAnimation* animation = entity().get<ModelAnimation>())
    {
        animation->stopOver("Spine");
        animation->speed = 1.0f;
        if (thrown) { animation->blend = 0.08f; }
        if (slumps_ > 0.0f) { animation->play("Ride"); animation->blend = 0.4f; }
        else if (!behind || !weighs) { animation->play(behind ? "FallFace" : "FallBack", false); }
        rest(*animation);
        animation->playOver("Lids", "Shut", true);
    }
    for (const std::unique_ptr<Component>& component : entity().components())
    {
        if (dynamic_cast<Collider*>(component.get()) != nullptr || dynamic_cast<Character*>(component.get()) != nullptr) { component->setEnabled(false); }
    }
    if (Game* game = theOnly<Game>(world())) { game->died(*this); }
}

void Person::fall(float elapsed)
{
    if (fall_) { if (!fall_->isDone()) { fall_->update(elapsed); } return; }
    ModelAnimation* animation = entity().get<ModelAnimation>();
    if (slumps_ > 0.0f && animation != nullptr && dead_ < 1.5f)
    {
        // Who dies on a seat stays on it, and sinks: a driver over the wheel, whoever sits beside him to the side.
        const float t = std::clamp(dead_ / 0.7f, 0.0f, 1.0f), gone = t * t * (3.0f - 2.0f * t);
        const float side = entity().name().size() % 2 == 0 ? 1.0f : -1.0f;
        const auto sink = [&](const char* joint, float ahead, float aside) {
            animation->turnJoint(joint, combine(axisAngle({1.0f, 0.0f, 0.0f}, ahead * gone), axisAngle({0.0f, 0.0f, 1.0f}, side * aside * gone)));
        };
        sink("Spine", 0.10f + 0.42f * slumps_, 0.42f - 0.3f * slumps_);
        sink("Neck", 0.35f, 0.15f);
        sink("Head", 0.35f, 0.2f);
    }
    if (falls_ <= 0.0f || animation == nullptr) { return; }
    const std::optional<Fall::Points> now = Fall::pointsOf(*animation);
    if (!now) { return; }
    if (dead_ >= falls_ && was_)
    {
        fall_.emplace(entity(), *animation, *now, *was_, wasFor_, push_, struck_);
        fall_->update(elapsed);
        return;
    }
    was_ = now;
    wasFor_ = elapsed;
}

void Person::lowerGun()
{
    ModelAnimation* animation = entity().get<ModelAnimation>();
    if (animation == nullptr || (!over_ && aimAside_ == 0.0f && aimDown_ == 0.0f)) { return; }
    animation->stopOver(overOn_);
    for (const char* joint : {"Spine", "Spine1", "RightArm"}) { animation->turnJoint(joint, {}); }
    over_ = false;
    overOn_ = "Spine";
    aimAside_ = aimDown_ = 0.0f;
    handled_ = 2.0f;  // No wheel is turned so far: the hand finds it again.
}

void Person::aimSeated(ModelAnimation& animation, float elapsed)
{
    const bool holds = aimed_.has_value();
    if (!holds && !over_ && aimAside_ == 0.0f && aimDown_ == 0.0f) { return; }
    float aside = 0.0f, down = 0.0f;
    if (holds)
    {
        const Vector3 to = *aimed_ - (transform().worldPosition() + Vector3{0.0f, 1.0f, 0.0f});
        aside = std::clamp(std::remainder(headingOf(to) - headingOf(rotate(transform().world().rotation, {0.0f, 0.0f, 1.0f})), 2.0f * kPi), -1.8f, 1.8f);
        down = std::clamp(std::atan2(-to.y, std::max(length(flat(to)), 0.5f)), -0.5f, 0.5f);
    }
    if (holds != over_)
    {
        over_ = holds;
        if (holds) { overOn_ = driving_ ? "RightArm" : "Spine"; animation.playOver(overOn_, arm == Arm::Pistol ? "Aim" : "AimLong", true); }
        else { animation.stopOver(overOn_); }
    }
    const float soft = std::min(elapsed * 9.0f, 1.0f);
    aimAside_ += (aside - aimAside_) * soft;
    aimDown_ += (down - aimDown_) * soft;
    if (!holds && std::fabs(aimAside_) < 0.01f && std::fabs(aimDown_) < 0.01f) { lowerGun(); return; }
    const auto turn = [this](float share) { return combine(axisAngle({1.0f, 0.0f, 0.0f}, aimDown_ * share), axisAngle({0.0f, 1.0f, 0.0f}, aimAside_ * share)); };
    if (driving_) { animation.turnJoint("RightArm", turn(1.0f)); return; }
    animation.turnJoint("Spine", turn(0.5f));
    animation.turnJoint("Spine1", turn(0.5f));
}

void Person::sitIn(Entity& seat, bool driving, bool stands)
{
    lowerGun();
    crouch(false);
    seated_ = true;
    driving_ = driving;
    standing_ = stands;
    wish_ = {};
    aimed_.reset();
    for (const std::unique_ptr<Component>& component : entity().components())
    {
        if (dynamic_cast<Collider*>(component.get()) != nullptr || dynamic_cast<Character*>(component.get()) != nullptr) { component->setEnabled(false); }
    }
    // From where it stood beside the seat it gets there in half a second. From farther off, as when a story puts
    // somebody into a car, it simply sits.
    const Studio::WorldTransform at = seat.transform().world();
    const Vector3 to = rotate(Quaternion{-at.rotation.x, -at.rotation.y, -at.rotation.z, at.rotation.w}, transform().worldPosition() - at.position);
    const bool beside = !stands && !isDead() && length(to) < 2.8f && length(to) > 0.15f;
    slide_ = beside ? 1.0f : 0.0f;
    slideBy_ = to;
    slideTurn_ = std::remainder(heading_ - headingOf(rotate(at.rotation, {0.0f, 0.0f, 1.0f})), 2.0f * kPi);
    slidesOut_ = false;
    entity().setParent(&seat, false);
    transform().position = beside ? to : Vector3{};
    transform().rotation = beside ? turned(slideTurn_) : Quaternion{};
}

void Person::slideOut(const Vector3& to)
{
    const Entity* seat = entity().parent();
    if (!seated_ || inside_ || seat == nullptr) { return; }
    const Studio::WorldTransform at = seat->transform().world();
    slideBy_ = rotate(Quaternion{-at.rotation.x, -at.rotation.y, -at.rotation.z, at.rotation.w}, to - at.position);
    slideTurn_ = 0.0f;
    slide_ = 1.0f;
    slidesOut_ = true;
}

void Person::walkIn(Entity& car, const Vector3& at, float halfWidth, float halfLength)
{
    sitIn(car, false, true);
    inside_ = true;
    aisleWide_ = halfWidth;
    aisleLong_ = halfLength;
    transform().position = {std::clamp(at.x, -halfWidth, halfWidth), at.y, std::clamp(at.z, -halfLength, halfLength)};
    turnedIn_ = 0.0f;
}

void Person::standUp(const Vector3& at, float heading)
{
    lowerGun();
    aimed_.reset();
    seated_ = false;
    inside_ = false;
    slide_ = 0.0f;
    entity().setParent(nullptr, false);
    transform().position = at;
    heading_ = heading;
    transform().rotation = turned(heading_);
    before_ = at;
    if (isDead()) { return; }
    for (const std::unique_ptr<Component>& component : entity().components())
    {
        if (dynamic_cast<Collider*>(component.get()) != nullptr || dynamic_cast<Character*>(component.get()) != nullptr) { component->setEnabled(true); }
    }
}

void Person::stroll(int column, int row, int side, float along, int direction)
{
    column_ = column; row_ = row; side_ = side & 3; along_ = along; direction_ = direction >= 0 ? 1 : -1;
    crossing_ = false;
    mind = Mind::Stroll;
    calm_ = Mind::Stroll;
    const Vector3 from = Roads::corner(column_, row_, direction_ > 0 ? side_ : side_ + 1), to = Roads::corner(column_, row_, direction_ > 0 ? side_ + 1 : side_);
    const Vector3 way = normalize(to - from);
    const Vector3 plan = from + way * along_ + Vector3{-way.z, 0.0f, way.x} * lane_;
    transform().setWorldPosition(Roads::bend(plan));
    heading_ = headingOf(Roads::bentWay(plan, way));
    transform().rotation = turned(heading_);
    before_ = transform().worldPosition();
}

void Person::walkRound(float elapsed)
{
    // Along one side of the block, from corner to corner; at the corner, round it or over the street.
    const Vector3 from = Roads::corner(column_, row_, direction_ > 0 ? side_ : side_ + 1), to = Roads::corner(column_, row_, direction_ > 0 ? side_ + 1 : side_);
    Vector3 way = to - from;
    float far = length(way);
    way = way * (1.0f / far);
    if (crossing_) { far = City::kRoad + City::kWalk; }
    along_ += speed_ * elapsed;
    if (along_ >= far)
    {
        along_ = 0.0f;
        if (crossing_) { crossing_ = false; }
        else
        {
            // Straight on means the block beyond the street, if there is one.
            const int ahead = direction_ > 0 ? side_ : (side_ + 2) & 3;  // 0 east, 1 south, 2 west, 3 north
            const int column = column_ + Roads::kWays[ahead][0], row = row_ + Roads::kWays[ahead][1];
            if (dice().chance(0.45f) && Roads::hasPavement(column, row)) { column_ = column; row_ = row; crossing_ = true; }
            else { side_ = (side_ + (direction_ > 0 ? 1 : 3)) & 3; }
        }
        return;
    }
    const Vector3 right{-way.z, 0.0f, way.x};
    const Vector3 begin = crossing_ ? Roads::corner(column_, row_, direction_ > 0 ? side_ : side_ + 1) - way * far : from;
    const Vector3 target = Roads::bend(begin + way * std::min(along_ + 1.5f, far + 1.0f) + right * lane_);
    const Vector3 here = transform().worldPosition();
    Vector3 to_ = flat(target - here);
    const float gap = length(to_);
    if (gap > 6.0f) { stroll(column_, row_, side_, along_, direction_); return; }  // Pushed far off its way: back onto it.
    to_ = gap > 0.01f ? to_ * (1.0f / gap) : way;
    // Round what stands in the way.
    look_ -= elapsed;
    if (look_ <= 0.0f)
    {
        look_ = 0.25f;
        const auto wall = raycast(world(), here + Vector3{0.0f, 0.6f, 0.0f}, to_, 1.3f, &entity());
        if (wall && dodge_ <= 0.0f) { dodge_ = 0.9f; aside_ = (entity().handle().index & 1) != 0 ? 1.0f : -1.0f; }
    }
    if (dodge_ > 0.0f) { dodge_ -= elapsed; to_ = normalize(to_ * 0.45f + Vector3{-to_.z, 0.0f, to_.x} * aside_); }
    go(to_ * (pace_ * (rains_ && !hasUmbrella() ? 1.4f : 1.0f)));  // Who gets wet makes haste.
    // Who has not got on for a while, before a car left on the pavement or in a corner, does what people do: turns
    // round and goes the other way.
    still_ = speed_ < 0.3f ? still_ + elapsed : 0.0f;
    if (still_ > 4.0f && !crossing_)
    {
        still_ = 0.0f;
        direction_ = -direction_;
        along_ = std::max(far - along_, 0.0f);
        lane_ = -lane_;
        dodge_ = 0.0f;
    }
}

void Person::fight(float elapsed)
{
    const Entity* against = world().find(foe_);
    Person* foe = against != nullptr ? against->get<Person>() : nullptr;
    look_ -= elapsed;
    if ((foe == nullptr || foe->isDead()) && look_ <= 0.0f)
    {
        look_ = 0.35f;
        foe = findFoe();
        foe_ = foe != nullptr ? foe->entity().handle() : EntityHandle{};
    }
    if (foe == nullptr || foe->isDead())
    {
        aim(std::nullopt);
        mood_ -= elapsed;
        go({});
        if (mind == Mind::Attack && mood_ <= 0.0f) { mind = calm_; }
        return;
    }
    mood_ = 6.0f;
    mind = Mind::Attack;
    const Vector3 here = transform().worldPosition(), there = foe->transform().worldPosition();
    Vector3 to = flat(there - here);
    const float away = length(to);
    to = away > 0.01f ? to * (1.0f / away) : aheadOf(heading_);
    face(headingOf(to));
    const bool clear = sees(foe->chest(), &foe->entity());
    if (arm <= Arm::Bat)
    {
        if (arm == Arm::None) { arm = Arm::Fists; }
        go(away > 1.1f ? to * 3.4f : Vector3{});
        if (away < infoOf(arm).reach - 0.2f) { (void)fire(foe->chest()); }
        return;
    }
    // With a gun: near enough to hit, far enough to live, and never still for long.
    aim(clear ? std::optional<Vector3>{foe->chest()} : std::nullopt);
    aside_ -= elapsed;
    if (aside_ <= 0.0f) { aside_ = dice().between(1.2f, 3.0f); dodge_ = dice().between(-1.0f, 1.0f); }
    Vector3 step = Vector3{-to.z, 0.0f, to.x} * (std::fabs(dodge_) > 0.4f ? dodge_ * 1.3f : 0.0f);
    if (!clear || away > 16.0f) { step = to * 3.2f; }
    else if (away < 5.0f) { step = step - to * 1.6f; }
    // Not through a wall. Whoever does not see him for what is in the way, such as the car he has just got out of, goes
    // round it: along it to one side, and to the other when that is no way.
    const auto blocked = [&](const Vector3& way) { return raycast(world(), here + Vector3{0.0f, 0.6f, 0.0f}, way, 0.9f, &entity()).has_value(); };
    if (length(step) > 0.1f && blocked(normalize(step)))
    {
        step = {};
        for (int attempt = 0; !clear && attempt < 6 && length(step) < 0.1f; ++attempt)
        {
            if (attempt == 3) { round_ = -round_; }
            const float turn = round_ * (0.8f + 0.6f * static_cast<float>(attempt % 3)), c = std::cos(turn), s = std::sin(turn);
            const Vector3 way{to.x * c - to.z * s, 0.0f, to.x * s + to.z * c};
            if (!blocked(way)) { step = way * 2.6f; }
        }
    }
    go(step);
    if (clear && std::fabs(std::remainder(headingOf(to) - heading_, 2.0f * kPi)) < 0.35f)
    {
        // Slower than the weapon could: somebody who is shot at aims again.
        // A gun with a drum is fired in bursts, with a breath between them.
        const bool burst = std::fmod(static_cast<float>(world().time()) + static_cast<float>(entity().handle().index) * 0.37f, 2.6f) < 0.5f;
        if (ready_ <= 0.0f && dice().chance(arm == Arm::Tommy ? (burst ? 0.8f : 0.0f) : 0.035f + accuracy * 0.03f)) { (void)fire(foe->chest() + Vector3{0.0f, dice().between(-0.3f, 0.2f), 0.0f}); }
    }
}

void Person::think(float elapsed)
{
    // Spoken to, one stands and listens; unless there is something worse to mind.
    if (halt_ > 0.0f && (mind == Mind::Stroll || mind == Mind::Stand || mind == Mind::Pace)) { halt_ -= elapsed; go({}); return; }
    halt_ = 0.0f;
    switch (mind)
    {
        case Mind::None: break;
        case Mind::Stroll: walkRound(elapsed); break;
        case Mind::Stand: go({}); break;
        case Mind::Pace:
        {
            // There, a rest, back, a rest: what one sees of anybody who has something to do in a yard.
            const Vector3 to = flat((out_ ? home_ + paceTo : home_) - transform().worldPosition());
            if (length(to) < 0.6f) { out_ = !out_; halt_ = dice().between(2.5f, 7.0f); go({}); break; }
            face(headingOf(to));
            go(normalize(to) * pace_);
            break;
        }
        case Mind::Guard:
        case Mind::Attack: if (defends()) { winBack(elapsed); } else { fight(elapsed); } break;
        case Mind::Follow:
        {
            const Entity* leader = follows.get();
            if (leader == nullptr) { go({}); break; }
            fight(elapsed);
            if (mind == Mind::Attack) { if (world().find(foe_) != nullptr) { break; } mind = Mind::Follow; }
            mind = Mind::Follow;
            const Vector3 to = flat(leader->transform().worldPosition() - transform().worldPosition());
            const float away = length(to);
            // Stairs are narrow, and one who follows may miss them: who has stayed below for long is let come up.
            apart_ = std::fabs(leader->transform().worldPosition().y - transform().worldPosition().y) > 1.8f && away < 9.0f ? apart_ + elapsed : 0.0f;
            // A friend who has fallen behind is brought along, as a story needs them where the player is. An officer is
            // not: one who is after somebody runs as fast as a man runs, and a car leaves him standing.
            if (faction != Faction::Police && (away > 40.0f || apart_ > 3.0f) && !seated_) { transform().setWorldPosition(leader->transform().worldPosition() - (away > 0.2f ? normalize(to) : aheadOf(heading_)) * 1.2f); before_ = transform().worldPosition(); apart_ = 0.0f; }
            go(away > 2.6f ? normalize(to) * (away > 7.0f ? 4.0f : 1.6f) : Vector3{});
            break;
        }
        case Mind::Flee:
        {
            mood_ -= elapsed;
            Vector3 away = flat(transform().worldPosition() - threat_);
            away = length(away) > 0.1f ? normalize(away) : aheadOf(heading_);
            look_ -= elapsed;
            if (look_ <= 0.0f)
            {
                look_ = 0.3f;
                if (raycast(world(), transform().worldPosition() + Vector3{0.0f, 0.6f, 0.0f}, away, 1.6f, &entity())) { aside_ = aside_ >= 0.0f ? -1.0f : 1.0f; dodge_ = 1.2f; }
            }
            if (dodge_ > 0.0f) { dodge_ -= elapsed; away = Vector3{-away.z, 0.0f, away.x} * aside_; }
            go(away * 3.6f);
            if (mood_ <= 0.0f) { mind = calm_; if (mind == Mind::Stroll) { const Roads::Crossing near = Roads::nearest(transform().worldPosition()); stroll(std::min(near.i, City::kColumns - 1), std::min(near.j, City::kRows - 1), 0, 2.0f, 1); } }
            break;
        }
        case Mind::Cower:
            go({});
            mood_ -= elapsed;
            if (mood_ <= 0.0f) { mind = calm_; }
            break;
    }
}

void Person::move(float elapsed)
{
    // On a seat one looks where the seat looks, whichever way one came to it.
    if (seated_ && inside_)
    {
        // On the floor of a car that moves: where it wishes to go is turned into the car's own measure, and it stays
        // on the strip between the benches.
        const Entity* car = entity().parent();
        const Quaternion q = car != nullptr ? car->transform().world().rotation : Quaternion{};
        const Vector3 wish = rotate(Quaternion{-q.x, -q.y, -q.z, q.w}, wish_);
        Vector3 place = transform().position + Vector3{wish.x, 0.0f, wish.z} * elapsed;
        place.x = std::clamp(place.x, -aisleWide_, aisleWide_);
        place.z = std::clamp(place.z, -aisleLong_, aisleLong_);
        transform().position = place;
        const float pace = length(flat(wish));
        speed_ += (pace - speed_) * std::min(elapsed * 10.0f, 1.0f);
        if (pace > 0.2f) { turnedIn_ = turnTowards(turnedIn_, headingOf(wish), elapsed * 7.0f); }
        transform().rotation = turned(turnedIn_);
        before_ = transform().worldPosition();
        return;
    }
    if (seated_)
    {
        if (slide_ > 0.0f)
        {
            slide_ = std::max(slide_ - elapsed / 0.55f, 0.0f);
            const float soft = slide_ * slide_ * (3.0f - 2.0f * slide_), share = slidesOut_ ? 1.0f - soft : soft;  // 1 beside the car, 0 on the seat.
            transform().position = slideBy_ * share;
            transform().rotation = turned(slideTurn_ * share);
        }
        else { transform().rotation = {}; }
        before_ = transform().worldPosition();
        speed_ = 0.0f;
        return;
    }
    Character* body = entity().get<Character>();
    const Vector3 here = transform().worldPosition();
    const float wanted = length(wish_);
    if (body != nullptr && body->isEnabled()) { body->walk = wish_; }
    else if (!seated_)
    {
        Vector3 stride = wish_ * elapsed;
        // Nobody walks a car out of its way. A figure is moved to where it wishes to be, and what moves so pushes
        // whatever has a body before it with all the strength there is: so before a car or a tram it stops.
        if (wanted > 0.05f)
        {
            if (const auto hit = raycast(world(), here + Vector3{0.0f, 0.55f, 0.0f}, wish_ * (1.0f / wanted), 0.8f, &entity()))
            {
                for (const Entity* at = hit->entity; at != nullptr; at = at->parent())
                {
                    if (at->get<Car>() != nullptr || at->get<RailCar>() != nullptr) { stride = {}; break; }
                }
            }
        }
        Vector3 next = here + stride;
        // The ground below: a kerb, a stair, the floor of a tram.
        const auto ground = raycast(world(), next + Vector3{0.0f, 0.7f, 0.0f}, {0.0f, -1.0f, 0.0f}, 2.2f, &entity());
        if (ground) { next.y = here.y + std::clamp(ground->point.y - here.y, -4.0f * elapsed, 6.0f * elapsed); }
        transform().setWorldPosition(next);
    }
    const Vector3 gone = flat(transform().worldPosition() - before_);
    before_ = transform().worldPosition();
    const float now = elapsed > 0.0f ? length(gone) / elapsed : 0.0f;
    speed_ += (now - speed_) * std::min(elapsed * 10.0f, 1.0f);
    float want = heading_;
    if (aimed_) { want = headingOf(flat(*aimed_ - here)); }
    else if (wanted > 0.2f) { want = headingOf(wish_); }
    else if (facing_) { want = *facing_; }
    heading_ = turnTowards(heading_, want, elapsed * (aimed_ ? 12.0f : 7.0f));
    transform().rotation = turned(heading_);
}

std::optional<Vector3> Person::regards()
{
    const Game* game = theOnly<Game>(world());
    const Player* one = game != nullptr ? game->player() : nullptr;
    const Person* lead = one != nullptr ? one->entity().get<Person>() : nullptr;
    const auto eyes = [](const Person& who) { return who.transform().worldPosition() + Vector3{0.0f, who.isSeated() ? 1.05f : who.isCrouched() ? 1.0f : 1.62f, 0.0f}; };
    // Whoever talks in the street and whom one talks to look at each other.
    const Entity* partner = game != nullptr ? game->talksWith() : nullptr;
    if (partner != nullptr && lead != nullptr)
    {
        if (this == lead) { if (const Person* other = partner->get<Person>()) { return eyes(*other); } }
        else if (partner == &entity()) { return eyes(*lead); }
    }
    // One listens to whoever speaks, and speaks to whoever is nearest.
    const Vector3 here = transform().worldPosition();
    const Person* heard = nullptr;
    float best = 6.5f;
    world().each<Person>([&](const Person& other) {
        if (&other == this || other.isDead() || !(isSpeaking() || other.isSpeaking())) { return; }
        const float away = length(other.transform().worldPosition() - here);
        if (away < best) { best = away; heard = &other; }
    });
    if (heard != nullptr) { return eyes(*heard); }
    if (this == lead || lead == nullptr || lead->isDead() || mind == Mind::Attack || mind == Mind::Flee) { return std::nullopt; }
    // Whoever passes is looked at now and then; an officer keeps an eye on people, and somebody with a gun is looked at by all.
    const float away = length(lead->transform().worldPosition() - here);
    const bool armed = lead->arm >= Arm::Pistol && one->isOnFoot();
    if (away < (faction == Faction::Police ? 13.0f : 5.0f) + (armed ? 6.0f : 0.0f))
    {
        glance_ -= 0.2f;
        if (glance_ < -(armed ? 0.5f : 4.0f)) { glance_ = dice().chance(faction == Faction::Police || armed ? 0.9f : 0.5f) ? dice().between(1.0f, 2.6f) : 0.0f; }
        if (glance_ > 0.0f) { return eyes(*lead); }
    }
    return std::nullopt;
}

void Person::lookAbout(ModelAnimation& animation, float elapsed)
{
    const FollowCamera* camera = theOnly<FollowCamera>(world());
    // Far off nobody sees where a head is turned, and nobody sees a blink.
    if (camera == nullptr || length(camera->transform().worldPosition() - transform().worldPosition()) > 22.0f)
    {
        if (near_) { near_ = false; turnAside_ = turnDown_ = 0.0f; rest(animation); }
        return;
    }
    near_ = true;
    gaze_ -= elapsed;
    if (gaze_ <= 0.0f) { gaze_ = 0.2f; regard_ = regards(); }
    const float front = headingOf(rotate(transform().world().rotation, {0.0f, 0.0f, 1.0f}));
    float aside = 0.0f, down = 0.0f;
    if (regard_)
    {
        const Vector3 to = *regard_ - (transform().worldPosition() + Vector3{0.0f, seated_ ? 1.05f : crouched_ ? 1.0f : 1.62f, 0.0f});
        aside = std::remainder(headingOf(to) - front, 2.0f * kPi);
        down = std::atan2(-to.y, std::max(length(flat(to)), 0.2f));
        if (std::fabs(aside) > 2.0f) { aside = down = 0.0f; }  // Behind it: for that one would have to turn round.
    }
    else if (faction == Faction::Player && !aimed_ && !inside_ && entity().get<Player>() != nullptr)
    {
        // Whoever plays looks where the picture looks, as far as a neck goes; not over his shoulder at the camera.
        const Game* game = theOnly<Game>(world());
        aside = game == nullptr || game->playerActs() ? std::remainder(camera->heading() - front, 2.0f * kPi) : 0.0f;
        if (std::fabs(aside) > 2.2f) { aside = 0.0f; }
    }
    wantAside_ = aside;
    wantDown_ = down;
    const float soft = std::min(elapsed * 6.0f, 1.0f);
    turnAside_ += (std::clamp(aside, -1.1f, 1.1f) - turnAside_) * soft;
    turnDown_ += (std::clamp(down, -0.4f, 0.45f) - turnDown_) * soft;
    const auto turn = [](float share, float sideways, float tilt) {
        return Studio::multiply(axisAngle({0.0f, 1.0f, 0.0f}, sideways * share), axisAngle({1.0f, 0.0f, 0.0f}, tilt * share));
    };
    animation.turnJoint("Neck1", turn(0.35f, turnAside_, turnDown_));
    animation.turnJoint("Head", turn(0.65f, turnAside_, turnDown_));
    makeFace(animation, elapsed);
}

void Person::rest(ModelAnimation& animation)
{
    for (const char* joint : {"Neck1", "Head", "Lids", "EyeL", "EyeR", "BrowL", "BrowR", "LipUp", "CornerL", "CornerR", "Jaw"}) { animation.turnJoint(joint, {}); }
}

void Person::speak(float seconds, std::string_view line)
{
    speaking_ = seconds;
    spoken_ = 0.0f;
    const auto* found = std::ranges::lower_bound(Lips::kLines, line, {}, [](const Lips::Line& one) { return std::string_view{one.name}; });
    shapes_ = found != std::end(Lips::kLines) && line == found->name ? found->shapes : nullptr;
}

/** @brief Of faces alone: how somebody looks must not change what anybody does, and only whoever is near has a face that moves. */
[[nodiscard]] static Dice& looks() { static Dice shared{0x51f15ea5u}; return shared; }

void Person::makeFace(ModelAnimation& animation, float elapsed)
{
    // The axes of the head, which has been turned already: across it, up, and out of the face.
    const Quaternion head = Studio::multiply(axisAngle({0.0f, 1.0f, 0.0f}, turnAside_), axisAngle({1.0f, 0.0f, 0.0f}, turnDown_));
    const Vector3 across = rotate(head, {1.0f, 0.0f, 0.0f}), up = rotate(head, {0.0f, 1.0f, 0.0f}), out = rotate(head, {0.0f, 0.0f, 1.0f});
    const auto towards = [elapsed](float& value, float target, float pace) { value += (target - value) * std::min(elapsed * pace, 1.0f); };

    // Eyes: at once where the head is still on its way to, and with little darts. Whoever looks at nobody looks about.
    dart_ -= elapsed;
    if (dart_ <= 0.0f)
    {
        dart_ = regard_ ? looks().between(0.35f, 1.6f) : looks().between(0.6f, 2.8f);
        const float far = regard_ ? 0.035f : 0.2f;
        dartAside_ = looks().between(-far, far);
        dartDown_ = looks().between(-far, far) * 0.4f;
    }
    towards(eyeAside_, std::clamp(wantAside_ - turnAside_ + dartAside_, -0.5f, 0.5f), 35.0f);
    towards(eyeDown_, std::clamp(wantDown_ - turnDown_ + dartDown_, -0.3f, 0.35f), 35.0f);
    const Quaternion eye = Studio::multiply(axisAngle(up, eyeAside_), axisAngle(across, eyeDown_));
    animation.turnJoint("EyeL", eye);
    animation.turnJoint("EyeR", eye);

    // A blink: down in less than a tenth of a second and up a little slower, every few seconds.
    blink_ -= elapsed;
    if (blink_ < -0.3f) { blink_ = looks().between(1.4f, 5.0f); }
    const float since = -blink_, shut = since <= 0.0f ? 0.0f : since < 0.08f ? since / 0.08f : since < 0.12f ? 1.0f : std::max(1.0f - (since - 0.12f) / 0.18f, 0.0f);

    // The mouth, to the sound of what it says.
    float open = 0.0f, wide = 0.45f;
    const bool speaks = speaking_ > 0.0f;
    if (speaks && shapes_ != nullptr)
    {
        spoken_ += elapsed;
        // The lips are there a moment before the sound is.
        const float at = (spoken_ + 0.04f) / Lips::kStep;
        const auto shape = [this](std::size_t k) {
            const std::size_t count = std::char_traits<char>::length(shapes_);
            const char* place = k < count ? std::char_traits<char>::find(Lips::kCode, 64, shapes_[k]) : nullptr;
            const int code = place != nullptr ? static_cast<int>(place - Lips::kCode) : 3;
            return std::pair{static_cast<float>(code / 8) / 7.0f, static_cast<float>(code % 8) / 7.0f};
        };
        const auto [openNow, wideNow] = shape(static_cast<std::size_t>(at));
        const auto [openNext, wideNext] = shape(static_cast<std::size_t>(at) + 1);
        const float part = at - std::floor(at);
        open = openNow + (openNext - openNow) * part;
        wide = wideNow + (wideNext - wideNow) * part;
        // What is said loudest is said with the brows too.
        if (openNext > 0.85f && stress_ <= 0.0f && looks().chance(0.12f)) { stress_ = looks().between(0.35f, 0.8f); }
    }
    else { shapes_ = speaks ? shapes_ : nullptr; }
    stress_ = std::max(stress_ - elapsed, 0.0f);

    // How it feels: afraid, angry, or neither.
    const bool afraid = mind == Mind::Cower || mind == Mind::Flee, angry = mind == Mind::Attack || (aimed_ && faction != Faction::Player);
    towards(brow_, afraid ? 1.0f : angry ? -0.55f : stress_ > 0.0f ? 0.75f : speaks ? 0.1f : 0.0f, 9.0f);
    towards(frown_, afraid ? -0.7f : angry ? 1.0f : 0.0f, 6.0f);
    if (afraid) { open = std::max(open, 0.3f); }
    towards(open_, open, 28.0f);
    towards(wide_, afraid ? 0.75f : wide, 20.0f);

    animation.turnJoint("Lids", axisAngle(across, std::max(0.8f * shut, 0.0f) + (1.0f - shut) * (std::max(eyeDown_, 0.0f) * 0.7f - (afraid ? 0.12f : 0.0f) + (angry ? 0.1f : 0.0f))));
    animation.turnJoint("BrowL", Studio::multiply(axisAngle(across, -0.06f * brow_), axisAngle(out, 0.3f * frown_)));
    animation.turnJoint("BrowR", Studio::multiply(axisAngle(across, -0.06f * brow_), axisAngle(out, -0.3f * frown_)));
    // Those who are heard without a line that is known move their mouths by a rule: see `show`.
    animation.turnJoint("Jaw", axisAngle(across, 0.17f * open_));
    animation.turnJoint("LipUp", axisAngle(across, -0.014f * open_));
    const float apart = (wide_ - 0.45f) * 0.16f, sink = 0.03f * open_ - 0.02f * (wide_ - 0.45f);
    animation.turnJoint("CornerL", Studio::multiply(axisAngle(up, apart), axisAngle(across, sink)));
    animation.turnJoint("CornerR", Studio::multiply(axisAngle(up, -apart), axisAngle(across, sink)));
}

void Person::gait(ModelAnimation& animation, const std::string& clip) const
{
    if (animation.clip == clip) { return; }
    // From one pace into another the legs go on from where they are; whoever sets off begins at a step of their own, or
    // all who start together march like soldiers. The one who plays always begins with the same foot.
    const bool went = animation.clip == "Run" || animation.clip == walk || animation.clip == "Sneak";
    const float whole = animation.duration(), at = went && whole > 0.0f ? std::fmod(animation.time(), whole) / whole : faction == Faction::Player ? 0.0f : looks().share();
    animation.play(clip, true);
    animation.setTime(at * animation.duration());
}

std::string Person::stance(float elapsed)
{
    std::uint32_t own = 2166136261u;
    for (const char letter : entity().name()) { own = (own ^ static_cast<std::uint8_t>(letter)) * 16777619u; }
    const float share = static_cast<float>(own % 997u) / 997.0f;
    stood_ += elapsed;
    ModelAnimation* animation = entity().get<ModelAnimation>();
    if (settling_ > 0 && --settling_ == 0 && animation != nullptr) { animation->setTime(share * 6.0f); }
    // Whoever has been given something to do, or has something in the hands, keeps to that.
    if (idle != "Idle" || arm > Arm::Fists) { return idle; }
    static constexpr const char* kStances[] = {"Idle", "Wait", "Wait2"};
    constexpr float kLong = 13.0f;
    // He whom one plays stands ready at first, and grows restless when nothing is asked of him.
    if (faction == Faction::Player) { const int turn = static_cast<int>(stood_ / kLong); return turn % 2 == 0 ? kStances[0] : kStances[1 + turn / 2 % 2]; }
    return kStances[(own / 997u + static_cast<std::uint32_t>(stood_ / kLong + share)) % 3u];
}

bool Person::hasUmbrella() const
{
    const Entity* hand = childOf(entity(), "Hand");
    // Two of three have thought of it.
    return hand != nullptr && childOf(*hand, "Umbrella") != nullptr && (entity().handle().index * 2654435761u >> 24) % 3u != 0;
}

void Person::shelter(ModelAnimation& animation, float elapsed)
{
    if ((sky_ -= elapsed) <= 0.0f)
    {
        sky_ = 0.5f + 0.1f * static_cast<float>(entity().handle().index % 5u);  // They do not all open at once.
        const Weather* weather = theOnly<Weather>(world());
        rains_ = weather != nullptr && weather->rain > 0.12f && transform().worldPosition().y > -1.0f;  // The rooms lie under the streets.
    }
    const bool up = rains_ && !seated_ && !inside_ && !crouched_ && !aimed_ && arm <= Arm::Fists && faction == Faction::Civilian
                    && mind != Mind::Attack && mind != Mind::Flee && mind != Mind::Cower && hasUmbrella();
    if (up != covered_)
    {
        covered_ = up;
        if (up) { animation.playOver("RightArm", "Umbrella", true); } else { animation.stopOver("RightArm"); }
    }
    const float before = std::exchange(opened_, std::clamp(opened_ + (up ? 1.8f : -3.0f) * elapsed, 0.0f, 1.0f));
    if (before == opened_) { return; }
    const Entity* hand = childOf(entity(), "Hand");
    if (Entity* thing = hand != nullptr ? childOf(*hand, "Umbrella") : nullptr)
    {
        // Shut it is a stick, and opens with a push at the end.
        const float wide = 0.1f + 0.9f * opened_ * opened_ * (3.0f - 2.0f * opened_);
        thing->setEnabled(opened_ > 0.0f);
        thing->transform().scale = {wide, 1.0f, wide};
    }
}

void Person::show(float elapsed)
{
    ModelAnimation* animation = entity().get<ModelAnimation>();
    if (animation == nullptr) { return; }
    if (!isDead()) { lookAbout(*animation, elapsed); }
    // Only who has the ground under him darkens it.
    if (Entity* shade = childOf(entity(), "Shade")) { shade->setEnabled(!seated_ && !inside_); }
    // What is in the hand.
    if (shown_ != arm)
    {
        shown_ = arm;
        if (const Entity* hand = childOf(entity(), "Hand"))
        {
            for (Entity* thing : hand->children()) { if (thing->get<ModelRenderer>() != nullptr && thing->name() != "Umbrella") { thing->setEnabled(thing->name() == infoOf(arm).held); } }
        }
    }
    shelter(*animation, elapsed);
    if (const Entity* hand = childOf(entity(), "Hand")) { if (Entity* flash = childOf(*hand, "Flash")) { flash->setEnabled(flash_ > 0.0f); } }
    // On its way through the door it stoops; it sits when it is nearly there.
    if (seated_ && !inside_ && slide_ > 0.0f && (slidesOut_ ? slide_ < 0.55f : slide_ > 0.5f)) { animation->clip = "Sneak"; animation->speed = 1.2f; animation->loop = true; return; }
    if (seated_ && !inside_)
    {
        animation->clip = driving_ ? "Drive" : standing_ ? idle : "Ride";
        animation->speed = 1.0f;
        animation->loop = true;
        // Its hands go with the wheel: one up as the other comes down, and both to the side it is turned to.
        const Entity* car = driving_ && entity().parent() != nullptr ? entity().parent()->parent() : nullptr;
        const Car* held = car != nullptr ? car->get<Car>() : nullptr;
        const float turned = held != nullptr && !aimed_ ? held->wheelTurned() : 0.0f;
        if (turned != handled_)
        {
            handled_ = turned;
            // From a quarter to two and a quarter to ten the one that rises goes more aside, and the one that sinks goes down more.
            const auto follow = [&](const char* arm, float sinks) {
                const bool down = sinks > 0.0f;
                animation->turnJoint(arm, combine(axisAngle({1.0f, 0.0f, 0.0f}, sinks * (down ? 0.3f : 0.03f)), axisAngle({0.0f, 1.0f, 0.0f}, turned * (down ? 0.42f : 0.36f))));
            };
            follow("LeftArm", turned);
            follow("RightArm", -turned);
        }
        aimSeated(*animation, elapsed);
        return;
    }
    if (handled_ != 0.0f) { handled_ = 0.0f; animation->turnJoint("LeftArm", {}); animation->turnJoint("RightArm", {}); }
    const bool holds = aimed_.has_value() && acting_ <= 0.0f;
    if (holds != over_)
    {
        over_ = holds;
        if (holds) { animation->playOver("Spine", arm == Arm::Pistol ? "Aim" : "AimLong", true); }
        else if (acting_ <= 0.0f) { animation->stopOver("Spine"); }
    }
    // Who speaks does not stand like a post: from the back up it moves as people do when they talk.
    const bool gestures = speaking_ > 0.0f && !holds && !covered_ && acting_ <= 0.0f && !isDead();
    if (gestures != gesturing_)
    {
        gesturing_ = gestures;
        if (gestures) { animation->playOver("Spine", entity().name().size() % 2 == 0 ? "Talk" : "Talk2", true); }
        else if (!holds && acting_ <= 0.0f) { animation->stopOver("Spine"); }
    }
    // And its mouth moves, whatever its hands are busy with.
    const bool mouths = speaking_ > 0.0f && shapes_ == nullptr && !isDead();
    if (mouths != mouthing_)
    {
        mouthing_ = mouths;
        if (mouths) { animation->playOver("Jaw", "Speak", true); } else { animation->stopOver("Jaw"); }
    }
    animation->loop = true;
    if (crouched_)
    {
        animation->clip = speed_ < 0.25f ? "Crouch" : "Sneak";
        animation->speed = speed_ < 0.25f ? 1.0f : std::clamp(speed_ / paceOf("Sneak"), 0.5f, 2.4f);
    }
    else if (speed_ < 0.25f)
    {
        animation->clip = mind == Mind::Cower ? "HandsUp" : mind == Mind::Attack && arm <= Arm::Bat ? "Guard" : stance(elapsed);
        animation->speed = 1.0f;
    }
    else if (speed_ < 2.5f)
    {
        stood_ = 0.0f;
        gait(*animation, walk);
        animation->speed = std::clamp(speed_ / paceOf(walk), 0.5f, 2.2f);
    }
    else
    {
        gait(*animation, "Run");
        animation->speed = std::clamp(speed_ / paceOf("Run"), 0.6f, 1.6f);
    }
    // Steps are heard near the one who listens.
    stride_ += speed_ * elapsed;
    if (stride_ > (speed_ > 2.5f ? 1.5f : 0.75f)) { stride_ = 0.0f; if (faction == Faction::Player) { playSound(entity(), "Step"); } }
}

void Person::onUpdate(float elapsed)
{
    if (elapsed <= 0.0f) { return; }
    ready_ = std::max(ready_ - elapsed, 0.0f);
    flash_ = std::max(flash_ - elapsed, 0.0f);
    acting_ = std::max(acting_ - elapsed, 0.0f);
    speaking_ = std::max(speaking_ - elapsed, 0.0f);
    if (reloading_ > 0.0f)
    {
        reloading_ -= elapsed;
        if (reloading_ <= 0.0f)
        {
            const int wanted = infoOf(arm).rounds - loaded_;
            const int given = faction == Faction::Player ? std::min(wanted, spare) : wanted;
            loaded_ += given;
            if (faction == Faction::Player) { spare -= given; }
        }
    }
    if (isDead()) { dead_ += elapsed; fall(elapsed); return; }
    if (!seated_) { think(elapsed); }
    move(elapsed);
    show(elapsed);
}

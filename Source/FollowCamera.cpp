// SPDX-License-Identifier: MIT
#include "FollowCamera.hpp"

#include "Car.hpp"
#include "Game.hpp"
#include "Person.hpp"
#include "Player.hpp"
#include "Rail.hpp"

CNA_GAMEPLAY_COMPONENT(FollowCamera, "LastTram.FollowCamera")

void FollowCamera::describe(ComponentType<FollowCamera>& type)
{
    type.field("target", &FollowCamera::target);
    type.field("distance", &FollowCamera::distance).range(1.0f, 12.0f);
    type.field("height", &FollowCamera::height).range(0.0f, 4.0f).tooltip("Of what it looks at, over the feet of the one it follows.");
}

Vector3 FollowCamera::aimPoint() const
{
    const Studio::WorldTransform at = transform().world();
    const Vector3 way = rotate(at.rotation, {0.0f, 0.0f, -1.0f});
    // From beyond the one who shoots, so that it is not their own back.
    const auto hit = raycast(world(), at.position + way * (away_ + 0.6f), way, 90.0f, target.get());
    return hit ? hit->point : at.position + way * 90.0f;
}

void FollowCamera::onLateUpdate(float elapsed)
{
    const Entity* followed = target.get();
    if (followed == nullptr) { return; }
    const Player* player = followed->get<Player>();
    const Person* person = followed->get<Person>();
    const Car* car = player != nullptr ? player->car() : nullptr;
    const Game* game = theOnly<Game>(world());
    const bool free = game == nullptr || game->playerActs();
    const bool aims = person != nullptr && person->isAiming() && car == nullptr;
    const float real = world().realElapsed();
    if (free && real > 0.0f)
    {
        const float quick = 0.4f + 1.6f * static_cast<float>(world().settings().number("look", 0.4));
        const Vector2 mouse = input().holdsPointer() ? input().pointerDelta() : Vector2{};
        const float turn = (mouse.x * 0.0025f + input().axis("LookX") * 2.2f * real) * quick;
        // Up is down for whoever asked for it in the options, as at the stick of an aeroplane.
        const float tilt = (mouse.y * 0.0025f - input().axis("LookY") * 1.6f * real) * quick * (world().settings().flag("invertY") ? -1.0f : 1.0f);
        heading_ -= turn;
        down_ = std::clamp(down_ + tilt, -0.5f, 1.2f);
        idle_ = turn != 0.0f || tilt != 0.0f ? 0.0f : idle_ + real;
    }
    Vector3 feet = followed->transform().worldPosition();
    float wanted = distance, high = height, side = 0.0f;
    if (car != nullptr)
    {
        feet = car->transform().worldPosition();
        if (free && input().wasPressed("Camera")) { view_ = (view_ + 1) % 3; }
        wanted = (view_ == 1 ? 4.3f : view_ == 2 ? 10.0f : 6.6f) + std::fabs(car->speed()) * 0.12f;
        high = view_ == 1 ? 1.5f : view_ == 2 ? 2.7f : 1.75f;
        // A look to the left or the right out of it, or behind with both: as long as the key is held.
        const bool left = free && input().isDown("LookLeft"), right = free && input().isDown("LookRight");
        if (left || right) { heading_ = headingOf(car->ahead()) + (left && right ? kPi : left ? kPi * 0.5f : -kPi * 0.5f); idle_ = 2.0f; }
        // Left alone, it swings round behind the car again.
        if (idle_ > 1.2f && std::fabs(car->speed()) > 1.5f)
        {
            const Vector3 ahead = car->ahead() * (car->speed() < -1.0f ? -1.0f : 1.0f);
            heading_ = turnTowards(heading_, headingOf(ahead), elapsed * 1.8f);
            down_ += (0.2f - down_) * std::min(elapsed * 1.5f, 1.0f);
        }
    }
    else if (const RailCar* rail = player != nullptr ? player->ride() : nullptr)
    {
        // Inside with whoever walks about in it; outside and above when they are only carried.
        if (person != nullptr && person->isInside()) { wanted = 2.3f; high = 1.5f; }
        else { feet = rail->transform().worldPosition(); wanted = 11.0f; high = 3.2f; }
    }
    else if (aims) { wanted = 2.2f; high = person->isCrouched() ? 1.05f : 1.5f; side = 0.45f; }
    else if (const Entity* other = game != nullptr && person != nullptr ? game->talksWith() : nullptr; other != nullptr && length(flat(other->transform().worldPosition() - feet)) < 5.0f)
    {
        // Over the shoulder of the one who talks: he is at the left of the picture, whom he talks to at the right.
        // From behind him one would see nobody but him. The mouse has the first word, as always.
        wanted = 1.55f; high = 1.56f; side = 0.62f;
        if (idle_ > 0.25f)
        {
            heading_ = turnTowards(heading_, headingOf(flat(other->transform().worldPosition() - feet)) + 0.16f, real * 3.2f);
            down_ += (0.04f - down_) * std::min(real * 3.0f, 1.0f);
        }
    }
    else if (person != nullptr && person->isCrouched()) { high = 1.05f; }
    far_ += (wanted - far_) * std::min(real * 6.0f, 1.0f);
    aside_ += (side - aside_) * std::min(real * 8.0f, 1.0f);

    const Vector3 focus = feet + Vector3{0.0f, high, 0.0f};
    middle_ = begun_ ? Vector3{focus.x, middle_.y + (focus.y - middle_.y) * (1.0f - std::exp(-10.0f * real)), focus.z} : focus;
    const Vector3 ahead = aheadOf(heading_), right{-ahead.z, 0.0f, ahead.x};
    const Vector3 back{-ahead.x * std::cos(down_), std::sin(down_), -ahead.z * std::cos(down_)};
    const Vector3 from = middle_ + right * aside_;
    // Not behind a wall. Nearer at once, away again slowly.
    const RailCar* ridden = player != nullptr ? player->ride() : nullptr;
    const Entity* skipped = car != nullptr ? &car->entity() : ridden != nullptr ? &ridden->entity() : followed;
    const auto wall = raycast(world(), from, back, far_ + 0.3f, skipped);
    float room = wall ? std::max(wall->distance - 0.3f, 0.5f) : far_;
    // In a car one walks about in, the picture is taken from inside it: no farther back than its walls, floor and ceiling.
    if (ridden != nullptr && person != nullptr && person->isInside())
    {
        const Studio::WorldTransform car = ridden->transform().world();
        const Quaternion inverse{-car.rotation.x, -car.rotation.y, -car.rotation.z, car.rotation.w};
        const Vector3 o = rotate(inverse, from - car.position), d = rotate(inverse, back);
        const float wide = ridden->aisle + 0.5f, low = ridden->floor + 0.12f, high_ = ridden->floor + 2.3f, far = ridden->halfLength - 0.12f;
        float out = far_;
        const auto within = [&](float at, float way, float least, float most) { if (std::fabs(way) > 1.0e-4f) { out = std::min(out, std::max(((way > 0.0f ? most : least) - at) / way, 0.0f)); } };
        within(o.x, d.x, -wide, wide);
        within(o.y, d.y, low, high_);
        within(o.z, d.z, -far, far);
        room = std::min(room, std::max(out - 0.15f, 0.25f));
    }
    away_ = !begun_ || room < away_ ? room : away_ + (room - away_) * (1.0f - std::exp(-4.0f * real));
    begun_ = true;
    Vector3 place = from + back * away_;
    if (shake_ > 0.0f)
    {
        place += Vector3{dice().between(-1.0f, 1.0f), dice().between(-1.0f, 1.0f), dice().between(-1.0f, 1.0f)} * (shake_ * 0.12f);
        shake_ = std::max(shake_ - real * 3.0f, 0.0f);
    }
    transform().position = place;
    transform().rotation = combine(axisAngle({1.0f, 0.0f, 0.0f}, -down_), axisAngle({0.0f, 1.0f, 0.0f}, heading_ + kPi));
}

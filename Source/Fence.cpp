// SPDX-License-Identifier: MIT
#include "Fence.hpp"

#include "Car.hpp"

CNA_GAMEPLAY_COMPONENT(Fence, "LastTram.Fence")

namespace
{
    constexpr float kSeen = 260.0f;      // Farther away than this a rail is thinner than a dot of the picture.
    constexpr float kForgotten = 180.0f; // From here nobody sees that a broken span is whole again.
    constexpr float kCell = 8.0f;        // No span is longer than this.
    constexpr float kTakes = 3200.0f;    // What it takes to break a span, in joules: a post snaps off at the ground.
    constexpr float kHalf = 0.85f;       // Half as wide as a car.
}

void Fence::describe(ComponentType<Fence>& type)
{
    type.field("rail", &Fence::rail).tooltip("Half a rail, along -Z.");
    type.field("post", &Fence::post);
    type.field("slat", &Fence::slat).tooltip("Half a rail of a fence of pales, along -Z.");
    type.field("pale", &Fence::pale);
    type.field("corner", &Fence::corner).tooltip("The post of a fence of pales.");
}

long long Fence::cellOf(float x, float z)
{
    return static_cast<long long>(std::floor(x / kCell)) * 1000003LL + static_cast<long long>(std::floor(z / kCell));
}

void Fence::onStart()
{
    world().setLayersCollide("Fence", "Car", false);
    for (Entity* child : entity().children())
    {
        const BoxCollider* box = child->get<BoxCollider>();
        if (box == nullptr) { continue; }
        Span span;
        span.shown = child->handle();
        span.from = child->transform().worldPosition();
        span.alone = child->name().starts_with("Post");
        span.pales = child->name().starts_with("Pales");
        span.to = span.alone ? span.from : span.from + child->transform().forward() * (box->size.z * child->transform().scale.z);
        span.size = box->size;
        span.center = box->center;
        if (const ModelRenderer* renderer = child->get<ModelRenderer>()) { span.whole = renderer->model; }
        near_[cellOf(span.from.x, span.from.z)].push_back(spans_.size());
        spans_.push_back(span);
    }
}

void Fence::onUpdate(float elapsed)
{
    wait_ -= elapsed;
    if (wait_ > 0.0f) { return; }
    wait_ = 0.25f;
    Vector3 eye;
    world().each<Camera>([&](const Camera& camera) { if (camera.isPrimary) { eye = camera.entity().transform().worldPosition(); } });
    for (Span& span : spans_)
    {
        Entity* shown = world().find(span.shown);
        if (shown == nullptr) { continue; }
        const float away = flatDistance(span.from, eye);
        if (span.broken && away > kForgotten) { mend(span); }
        const bool there = !span.felled && away < kSeen;
        if (shown->isEnabled() != there) { shown->setEnabled(there); }
    }
}

void Fence::onFixedUpdate(float)
{
    if (spans_.empty()) { return; }
    world().each<Car>([&](Car& car) {
        RigidBody* body = car.entity().get<RigidBody>();
        const BoxCollider* box = car.entity().get<BoxCollider>();
        if (body == nullptr || box == nullptr || length(flat(body->velocity)) < 0.4f) { return; }
        const Vector3 here = car.entity().transform().worldPosition(), ahead = normalize(flat(car.ahead())), right{-ahead.z, 0.0f, ahead.x};
        // Where its bumpers are, along the car from its middle; a car looks to its own -Z.
        const float front = box->size.z * 0.5f - box->center.z + 0.15f, rear = -box->size.z * 0.5f - box->center.z - 0.15f;
        const int column = static_cast<int>(std::floor(here.x / kCell)), row = static_cast<int>(std::floor(here.z / kCell));
        for (int i = column - 2; i <= column + 2; ++i)
        {
            for (int k = row - 2; k <= row + 2; ++k)
            {
                const auto found = near_.find(static_cast<long long>(i) * 1000003LL + static_cast<long long>(k));
                if (found == near_.end()) { continue; }
                for (const std::size_t index : found->second)
                {
                    const Span& span = spans_[index];
                    if (span.felled || std::fabs(span.from.y - here.y) > 2.0f) { continue; }
                    // The span as the car sees it, cut off at its four sides: is anything left?
                    const Vector3 a = span.from - here, b = span.to - here;
                    const float ax = dot(a, right), az = dot(a, ahead), dx = dot(b, right) - ax, dz = dot(b, ahead) - az;
                    float begins = 0.0f, ends = 1.0f;
                    const auto cut = [&](float at, float goes, float low, float high) {
                        if (std::fabs(goes) < 1.0e-5f) { if (at < low || at > high) { ends = -1.0f; } return; }
                        const float one = (low - at) / goes, other = (high - at) / goes;
                        begins = std::max(begins, std::min(one, other));
                        ends = std::min(ends, std::max(one, other));
                    };
                    cut(ax, dx, -kHalf, kHalf);
                    cut(az, dz, rear, front);
                    if (begins > ends) { continue; }
                    // The rails end a hand's breadth beside the post: whoever only brushes them leaves it standing.
                    const bool felled = begins * std::hypot(dx, dz) < 0.1f;
                    if (span.broken && !felled) { continue; }
                    breakDown(index, body->velocity, felled);
                    // It takes what it takes, whatever the speed: a car that creeps nearly stands, a fast one hardly feels it.
                    const float fast = length(body->velocity), left = std::sqrt(std::max(fast * fast - 2.0f * kTakes / std::max(body->mass, 1.0f), 0.0f));
                    body->velocity = body->velocity * std::max(left / fast, 0.5f);
                }
            }
        }
    });
}

void Fence::mend(Span& span)
{
    span.broken = span.felled = false;
    Entity* shown = world().find(span.shown);
    if (shown == nullptr) { return; }
    if (ModelRenderer* renderer = shown->get<ModelRenderer>()) { renderer->model = span.whole; }
    if (BoxCollider* box = shown->get<BoxCollider>()) { box->size = span.size; box->center = span.center; }
}

void Fence::breakDown(std::size_t index, const Vector3& speed, bool felled)
{
    Span& span = spans_[index];
    const bool rails = !span.broken;  // Else only its post was left.
    if (rails) { ++count_; }
    span.broken = true;
    span.felled = felled || span.alone;
    if (Entity* shown = world().find(span.shown))
    {
        if (span.felled) { shown->setEnabled(false); }
        else
        {
            if (ModelRenderer* renderer = shown->get<ModelRenderer>()) { renderer->model = span.pales ? corner : post; }
            if (BoxCollider* box = shown->get<BoxCollider>()) { box->size.z = 0.12f; box->center.z = 0.0f; }
        }
    }
    if (span.felled && index > 0)
    {
        const Span& before = spans_[index - 1];
        if (!before.broken && !before.alone && length(before.to - span.from) < 0.3f) { breakDown(index - 1, speed * 0.4f, false); }
    }
    if (Entity* sound = childOf(entity(), "Snap"))
    {
        sound->transform().position = span.from;
        playSound(entity(), "Snap");
    }
    const Vector3 way = span.to - span.from;
    const float far = length(way);
    const Vector3 along = far > 0.01f ? way * (1.0f / far) : Vector3{0.0f, 0.0f, -1.0f};
    const Quaternion lies = combine(axisAngle({1.0f, 0.0f, 0.0f}, std::asin(std::clamp(along.y, -1.0f, 1.0f))), pointed(along));
    // What is hit flies ahead of the car, but slower than that comes after it.
    const Vector3 goes = speed * 0.75f;
    if (span.felled) { piece(span.pales ? corner : post, span.from, pointed(along), {0.1f, span.pales ? 1.0f : 1.1f, 0.1f}, goes); }
    if (span.alone || !rails) { return; }
    if (span.pales)
    {
        for (const float high : {0.3f, 0.72f}) { piece(slat, span.from + way * 0.5f * dice().share() + Vector3{0.0f, high, 0.0f}, lies, {0.05f, 0.05f, 1.2f}, goes); }
        for (int k = 1; k < 8; ++k) { piece(pale, span.from + way * (static_cast<float>(k) / 8.0f), pointed(along), {0.03f, 0.9f, 0.09f}, goes); }
        return;
    }
    for (const float high : {0.45f, 0.95f})
    {
        for (const float at : {0.0f, 0.5f}) { piece(rail, span.from + way * at + Vector3{0.0f, high, 0.0f}, lies, {0.08f, 0.08f, 1.3f}, goes); }
    }
}

void Fence::piece(const AssetRef& model, const Vector3& at, const Quaternion& turn, const Vector3& size, const Vector3& speed)
{
    Entity& loose = world().createEntity("Splinter");
    loose.transform().position = at;
    loose.transform().rotation = turn;
    ModelRenderer& shown = loose.add<ModelRenderer>();
    shown.model = model;
    shown.drawDistance = 120.0f;
    // A rail begins where it is and goes along -Z, a post stands on it.
    BoxCollider& box = loose.add<BoxCollider>();
    box.size = size;
    box.center = size.y > size.z ? Vector3{0.0f, size.y * 0.5f, 0.0f} : Vector3{0.0f, 0.0f, -size.z * 0.5f};
    loose.add<Layer>().layer = "Fence";  // The car goes on: it is not to ride up on what it broke.
    RigidBody& body = loose.add<RigidBody>();
    body.mass = 6.0f;
    body.angularDrag = 0.6f;
    body.velocity = speed * dice().between(0.7f, 1.15f) + Vector3{dice().between(-1.2f, 1.2f), dice().between(1.0f, 3.2f), dice().between(-1.2f, 1.2f)};
    body.angularVelocity = {dice().between(-5.0f, 5.0f), dice().between(-5.0f, 5.0f), dice().between(-5.0f, 5.0f)};
    lieFor(loose, dice().between(18.0f, 26.0f));
}

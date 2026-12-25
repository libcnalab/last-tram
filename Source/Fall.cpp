// SPDX-License-Identifier: MIT
#include "Fall.hpp"

#include "Person.hpp"

#include <algorithm>
#include <cmath>

namespace
{
    // L is the figure's left, which is +X of its model; it looks along +Z.
    enum Point { ThighL, ThighR, Waist, Chest, ArmL, ArmR, Neck, Crown, ElbowL, ElbowR, HandL, HandR, KneeL, KneeR, AnkleL, AnkleR, ToeL, ToeR };
    constexpr std::array<const char*, Fall::kPoints> kJoints = {"LeftUpLeg", "RightUpLeg", "Spine", "Spine1", "LeftArm", "RightArm", "Neck", "Head", "LeftForeArm", "RightForeArm",
                                                                "LeftHand", "RightHand", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"};
    // How far the skin is from the bone there, and how light the part is against the trunk.
    constexpr std::array<float, Fall::kPoints> kThick = {0.10f, 0.10f, 0.11f, 0.12f, 0.07f, 0.07f, 0.06f, 0.10f, 0.045f, 0.045f, 0.035f, 0.035f, 0.06f, 0.06f, 0.05f, 0.05f, 0.03f, 0.03f};
    constexpr std::array<float, Fall::kPoints> kLight = {0.4f, 0.4f, 0.4f, 0.4f, 0.5f, 0.5f, 0.5f, 0.7f, 1.0f, 1.0f, 1.4f, 1.4f, 0.8f, 0.8f, 1.2f, 1.2f, 1.6f, 1.6f};

    struct Bone { int one, other; };
    constexpr Bone kBones[] = {{ThighL, ThighR}, {ThighL, Waist}, {ThighR, Waist}, {Waist, Chest}, {Chest, ArmL}, {Chest, ArmR}, {ArmL, ArmR}, {Neck, ArmL}, {Neck, ArmR}, {Neck, Chest}, {Neck, Crown},
                               {Waist, ArmL}, {Waist, ArmR}, {Waist, Neck},     // Above the waist the trunk is one piece: it bends there.
                               {ArmL, ElbowL}, {ArmR, ElbowR}, {ElbowL, HandL}, {ElbowR, HandR}, {ThighL, KneeL}, {ThighR, KneeR}, {KneeL, AnkleL}, {KneeR, AnkleR}, {AnkleL, ToeL}, {AnkleR, ToeR}};
    // How near to each other and how far apart two points may come, against how they were: what a back and a neck allow.
    struct Range { int one, other; float least, most; };
    constexpr Range kRanges[] = {{ThighL, ArmL, 0.84f, 1.05f}, {ThighR, ArmR, 0.84f, 1.05f}, {ThighL, ArmR, 0.86f, 1.05f}, {ThighR, ArmL, 0.86f, 1.05f},
                                 {Crown, Chest, 0.88f, 1.04f}, {Crown, ArmL, 0.8f, 1.25f}, {Crown, ArmR, 0.8f, 1.25f}};
    // And in metres: limbs do not pass through the trunk or through each other.
    constexpr Range kApart[] = {{ElbowL, Chest, 0.19f, 9.0f}, {ElbowR, Chest, 0.19f, 9.0f}, {HandL, Chest, 0.17f, 9.0f}, {HandR, Chest, 0.17f, 9.0f}, {HandL, Waist, 0.17f, 9.0f}, {HandR, Waist, 0.17f, 9.0f},
                                {KneeL, KneeR, 0.15f, 0.85f}, {AnkleL, AnkleR, 0.12f, 9.0f}, {KneeL, Chest, 0.32f, 9.0f}, {KneeR, Chest, 0.32f, 9.0f}, {HandL, HandR, 0.08f, 9.0f}};
    // What a body still holds for a moment: so it folds up instead of going down like a sack.
    constexpr Bone kTone[] = {{ArmL, HandL}, {ArmR, HandR}, {ThighL, AnkleL}, {ThighR, AnkleR}, {HandL, Waist}, {HandR, Waist}, {KneeL, Chest}, {KneeR, Chest}};

    constexpr float kStep = 1.0f / 120.0f;

    Quaternion opposite(const Quaternion& q) { return {-q.x, -q.y, -q.z, q.w}; }

    /** @brief The shortest turn that lays one direction on another. */
    Quaternion arc(const Vector3& from, const Vector3& to)
    {
        const Vector3 a = normalize(from), b = normalize(to);
        const float along = std::clamp(dot(a, b), -1.0f, 1.0f);
        Vector3 axis = cross(a, b);
        if (length(axis) < 1.0e-5f)
        {
            if (along > 0.0f) { return {}; }
            axis = std::fabs(a.y) < 0.9f ? cross(a, {0.0f, 1.0f, 0.0f}) : cross(a, {1.0f, 0.0f, 0.0f});
        }
        return axisAngle(axis, std::acos(along));
    }

    Quaternion halfWay(const Quaternion& a, const Quaternion& b)
    {
        const float sign = a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w < 0.0f ? -1.0f : 1.0f;
        return normalizeRotation({a.x + b.x * sign, a.y + b.y * sign, a.z + b.z * sign, a.w + b.w * sign});
    }

    /** @brief How something is turned whose left and whose upper end are there. */
    Quaternion frame(const Vector3& left, const Vector3& up)
    {
        const Quaternion first = arc({1.0f, 0.0f, 0.0f}, left);
        const Vector3 x = normalize(left), y = normalize(up - x * dot(up, x)), had = rotate(first, {0.0f, 1.0f, 0.0f});
        const float angle = std::atan2(dot(cross(had, y), x), dot(had, y));
        return combine(first, axisAngle(x, angle));
    }
}

std::optional<Fall::Points> Fall::pointsOf(const ModelAnimation& animation)
{
    Points points;
    for (std::size_t i = 0; i < kPoints; ++i)
    {
        const std::optional<Studio::WorldTransform> joint = animation.joint(kJoints[i]);
        if (!joint) { return std::nullopt; }
        points[i] = joint->position;
        if (i == Crown) { points[i] = points[i] + rotate(joint->rotation, {0.0f, 0.1f, 0.0f}); }
    }
    return points;
}

Fall::Fall(Entity& who, ModelAnimation& animation, const Points& now, const Points& before, float seconds, const Vector3& push, const std::optional<Vector3>& at)
    : who_{who}, animation_{animation}, now_{now}, last_{now}
{
    const Studio::WorldTransform own = who.transform().world();
    turn_ = own.rotation;
    back_ = opposite(turn_);
    ground_ = own.position.y;
    for (std::size_t i = 0; i < kPoints; ++i)
    {
        base_[i] = rotate(back_, now[i] - own.position);
        // Nobody dies at more than this: what is faster was a leap from one animation to the next.
        Vector3 speed = seconds > 0.0f ? (now[i] - before[i]) * (1.0f / seconds) : Vector3{};
        if (length(speed) > 5.0f) { speed = normalize(speed) * 5.0f; }
        const float near = at ? std::clamp(1.0f - length(now[i] - *at) / 0.9f, 0.0f, 1.0f) : 0.0f;
        // The upper half goes first; the feet stand. And the knees give way.
        const float high = std::clamp((now[i].y - own.position.y) / 1.5f, 0.0f, 1.0f);
        speed = speed + push * (0.35f + 0.65f * high + near * 0.9f);
        if (i == KneeL || i == KneeR) { speed = speed + rotate(turn_, {0.0f, 0.0f, 1.0f}) * (i == KneeL ? 1.5f : 1.1f); }
        last_[i] = now[i] - speed * kStep;
    }
    rises_ = std::max(0.8f, push.y * 1.4f);
    flies_ = std::max(5.0f, std::hypot(push.x, push.z) * 1.6f);
    hips_ = rotate(back_, animation.joint("Hips")->position - own.position);
    animation.playing = false;
}

void Fall::touch()
{
    World& world = who_.world();
    const auto solid = [&](const Vector3& from, const Vector3& way, float reach) -> std::optional<RayHit> {
        if (reach <= 1.0e-4f) { return std::nullopt; }
        std::optional<RayHit> hit = raycast(world, from, way, reach, &who_);
        // Whoever stands there is not a wall, and walks on.
        for (const Entity* one = hit ? hit->entity : nullptr; one != nullptr; one = one->parent()) { if (one->get<Person>() != nullptr) { return std::nullopt; } }
        return hit;
    };
    for (std::size_t i = 0; i < kPoints; ++i)
    {
        Contact& under = contacts_[i][0];
        // From hardly above it: what is higher is beside it, a crate or a wall, and no floor to be lifted on to.
        constexpr float kAbove = 0.08f;
        const auto floor = solid(now_[i] + Vector3{0.0f, kAbove, 0.0f}, {0.0f, -1.0f, 0.0f}, kAbove + kThick[i] + 0.6f);
        under.on = floor.has_value();
        if (floor) { under.point = floor->point; under.normal = floor->normal; }
        // Whatever is between the breast and a limb is a wall it must not go through; the breast has where it came from.
        Contact& beside = contacts_[i][1];
        const Vector3 from = i == Chest ? last_[i] : now_[Chest], way = now_[i] - from;
        const float far = length(way);
        const auto wall = far > 0.02f ? solid(from, way * (1.0f / far), far + kThick[i]) : std::nullopt;
        if (wall && wall->normal.y < 0.7f) { beside = {true, wall->point, wall->normal}; }
        else if (beside.on && length(now_[i] - beside.point) > kThick[i] + 0.12f) { beside.on = false; }
    }
    if (contacts_[Waist][0].on) { ground_ = contacts_[Waist][0].point.y; }
    else { ground_ = std::min(ground_, std::min(now_[ThighL].y, now_[ThighR].y)); }
}

void Fall::hold(int one, int other, float least, float most, float strength)
{
    const Vector3 between = now_[static_cast<std::size_t>(other)] - now_[static_cast<std::size_t>(one)];
    const float is = length(between);
    if (is < 1.0e-5f || (is >= least && is <= most)) { return; }
    const float a = kLight[static_cast<std::size_t>(one)], b = kLight[static_cast<std::size_t>(other)];
    const Vector3 by = between * ((is - (is < least ? least : most)) / is * strength / (a + b));
    now_[static_cast<std::size_t>(one)] = now_[static_cast<std::size_t>(one)] + by * a;
    now_[static_cast<std::size_t>(other)] = now_[static_cast<std::size_t>(other)] - by * b;
}

Quaternion Fall::frameOfHips(const Points& of) const { return frame(of[ThighL] - of[ThighR], of[Waist] - (of[ThighL] + of[ThighR]) * 0.5f); }
Quaternion Fall::frameOfChest(const Points& of) const { return frame(of[ArmL] - of[ArmR], (of[ArmL] + of[ArmR]) * 0.5f - of[Waist]); }

void Fall::bend()
{
    const auto joint = [&](const Quaternion& trunk, int root, int middle, int end, float sign, float strength) {
        const Vector3 down = rotate(trunk, {0.0f, -1.0f, 0.0f}), ahead = rotate(trunk, {0.0f, 0.0f, 1.0f});
        Vector3 &r = now_[static_cast<std::size_t>(root)], &m = now_[static_cast<std::size_t>(middle)], &e = now_[static_cast<std::size_t>(end)];
        const Vector3 upper = m - r;
        if (length(upper) < 1.0e-4f) { return; }
        // Knees bend backwards and elbows forwards, as the upper half of the limb lies.
        const Vector3 way = rotate(arc(down, upper), ahead) * sign;
        const float wrong = -dot(e - m, way) - 0.01f;
        if (wrong > 0.0f) { e = e + way * (wrong * 0.5f * strength); m = m - way * (wrong * 0.35f * strength); r = r + way * (wrong * 0.15f * strength); }
    };
    const Quaternion hips = frameOfHips(now_), chest = frameOfChest(now_);
    joint(hips, ThighL, KneeL, AnkleL, -1.0f, 1.0f);
    joint(hips, ThighR, KneeR, AnkleR, -1.0f, 1.0f);
    joint(chest, ArmL, ElbowL, HandL, 1.0f, 0.5f);
    joint(chest, ArmR, ElbowR, HandR, 1.0f, 0.5f);
    // A thigh goes far forward and hardly back.
    const Vector3 ahead = rotate(hips, {0.0f, 0.0f, 1.0f});
    for (const auto& [thigh, knee] : {std::pair{ThighL, KneeL}, std::pair{ThighR, KneeR}})
    {
        const Vector3 bone = now_[knee] - now_[thigh];
        const float wrong = -0.35f * length(bone) - dot(bone, ahead);
        if (wrong > 0.0f) { now_[knee] = now_[knee] + ahead * (wrong * 0.6f); now_[thigh] = now_[thigh] - ahead * (wrong * 0.3f); }
    }
}

void Fall::rest(int point)
{
    const std::size_t i = static_cast<std::size_t>(point);
    for (const Contact& contact : contacts_[i])
    {
        if (!contact.on) { continue; }
        const float deep = kThick[i] - dot(now_[i] - contact.point, contact.normal);
        if (deep <= 0.0f || deep > 0.7f) { continue; }
        now_[i] = now_[i] + contact.normal * deep;
        // To be put out of something is not to be thrown out of it.
        const float out = dot(now_[i] - last_[i], contact.normal);
        if (out > 0.0f) { last_[i] = last_[i] + contact.normal * out; }
        // It rubs on what it lies on, the more the harder it presses.
        const Vector3 went = now_[i] - last_[i], along = went - contact.normal * dot(went, contact.normal);
        const float slid = length(along);
        if (slid > 1.0e-6f) { now_[i] = now_[i] - along * std::min(1.0f, 0.75f * deep / slid); }
    }
}

void Fall::step()
{
    const float keeps = age_ < 2.5f ? 0.998f : 0.96f;     // Late on it comes to rest for good.
    for (std::size_t i = 0; i < kPoints; ++i)
    {
        // Bones that push each other out of a corner must not make speed out of nothing: a body rises no faster than it was
        // thrown, and does not fly along faster either.
        Vector3 went = now_[i] - last_[i];
        went.y = std::min(went.y, rises_ * kStep);
        const float along = std::hypot(went.x, went.z), most = flies_ * kStep;
        if (along > most) { went.x *= most / along; went.z *= most / along; }
        last_[i] = now_[i];
        now_[i] = now_[i] + went * keeps + Vector3{0.0f, -9.81f * kStep * kStep, 0.0f};
    }
    const float tone = 0.12f * std::clamp(1.0f - age_ / 0.7f, 0.0f, 1.0f);
    for (int round = 0; round < 10; ++round)
    {
        const auto was = [&](int one, int other) { return length(base_[static_cast<std::size_t>(one)] - base_[static_cast<std::size_t>(other)]); };
        if (tone > 0.0f) { for (const Bone& one : kTone) { const float apart = was(one.one, one.other); hold(one.one, one.other, apart, apart, tone); } }
        for (const Range& one : kRanges) { const float apart = was(one.one, one.other); hold(one.one, one.other, apart * one.least, apart * one.most, 0.5f); }
        for (const Range& one : kApart) { hold(one.one, one.other, one.least, one.most, 0.5f); }
        for (const auto& [root, middle, end] : {std::array{ArmL, ElbowL, HandL}, std::array{ArmR, ElbowR, HandR}, std::array{ThighL, KneeL, AnkleL}, std::array{ThighR, KneeR, AnkleR}})
        {
            hold(root, end, (was(root, middle) + was(middle, end)) * 0.42f, 9.0f, 0.5f);
        }
        for (const auto& [knee, ankle, toe] : {std::array{KneeL, AnkleL, ToeL}, std::array{KneeR, AnkleR, ToeR}})
        {
            const float shin = was(knee, ankle), foot = was(ankle, toe);
            hold(knee, toe, std::sqrt(shin * shin + foot * foot) * 0.95f, (shin + foot) * 0.96f, 0.5f);
        }
        bend();
        for (const Bone& one : kBones) { const float apart = was(one.one, one.other); hold(one.one, one.other, apart, apart, 1.0f); }
        for (std::size_t i = 0; i < kPoints; ++i) { rest(static_cast<int>(i)); }
    }
    age_ += kStep;
}

void Fall::update(float elapsed)
{
    if (done_ || elapsed <= 0.0f) { return; }
    touch();
    left_ = std::min(left_ + elapsed, 0.1f);
    float fastest = 0.0f;
    for (; left_ >= kStep; left_ -= kStep)
    {
        step();
        for (std::size_t i = 0; i < kPoints; ++i) { fastest = std::max(fastest, length(now_[i] - last_[i]) / kStep); }
    }
    still_ = fastest < 0.12f ? still_ + elapsed : 0.0f;
    done_ = still_ > 0.5f || age_ > 8.0f;
    show();
}

void Fall::show()
{
    // The entity goes along on the ground below, for whoever looks for the dead; the figure is moved against it.
    const Vector3 middle = (now_[ThighL] + now_[ThighR]) * 0.5f;
    who_.transform().position = {middle.x, ground_, middle.z};
    Points at;
    for (std::size_t i = 0; i < kPoints; ++i) { at[i] = rotate(back_, now_[i] - who_.transform().position); }
    const auto from = [](const Quaternion& before, const Quaternion& after) { return combine(opposite(before), after); };
    const Quaternion hips = from(frameOfHips(base_), frameOfHips(at)), chest = from(frameOfChest(base_), frameOfChest(at));
    animation_.turnJoint("Hips", hips);
    animation_.turnJoint("Spine", from(hips, chest));
    animation_.moveJoint("Hips", (at[ThighL] + at[ThighR]) * 0.5f + rotate(hips, hips_ - (base_[ThighL] + base_[ThighR]) * 0.5f) - hips_);
    // Each bone below turns with the one above it, and then the shortest way to where it points now.
    const auto bone = [&](const Quaternion& above, int root, int end) {
        const std::size_t r = static_cast<std::size_t>(root), e = static_cast<std::size_t>(end);
        return combine(above, arc(rotate(above, base_[e] - base_[r]), at[e] - at[r]));
    };
    const Quaternion head = bone(chest, Neck, Crown), neck = halfWay(chest, head);
    animation_.turnJoint("Neck", from(chest, neck));
    animation_.turnJoint("Head", from(neck, head));
    const auto limb = [&](const Quaternion& above, int root, int middleOf, int end, const char* upper, const char* lower) {
        const Quaternion first = bone(above, root, middleOf), second = bone(first, middleOf, end);
        animation_.turnJoint(upper, from(above, first));
        animation_.turnJoint(lower, from(first, second));
        return second;
    };
    limb(chest, ArmL, ElbowL, HandL, "LeftArm", "LeftForeArm");
    limb(chest, ArmR, ElbowR, HandR, "RightArm", "RightForeArm");
    const Quaternion left = limb(hips, ThighL, KneeL, AnkleL, "LeftUpLeg", "LeftLeg"), right = limb(hips, ThighR, KneeR, AnkleR, "RightUpLeg", "RightLeg");
    animation_.turnJoint("LeftFoot", from(left, bone(left, AnkleL, ToeL)));
    animation_.turnJoint("RightFoot", from(right, bone(right, AnkleR, ToeR)));
}

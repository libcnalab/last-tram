// SPDX-License-Identifier: MIT
#pragma once

/** @file Common.hpp @brief What all of the game's own code uses: the runtime, the town's measures, a few small sums. */

#include "CNA/Gameplay/Collision.hpp"
#include "CNA/Gameplay/Components.hpp"
#include "CNA/Gameplay/Sequence.hpp"
#include "CNA/Gameplay/Ui.hpp"
#include "CNA/Gameplay/World.hpp"

#include "City.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <optional>

using namespace CNA::Gameplay;
namespace Studio = CNA::Studio;

/** @brief Figures look to +Z when they are not turned; so much to the left of that, in radians, is their heading. */
[[nodiscard]] inline float headingOf(const Vector3& way) { return std::atan2(way.x, way.z); }
[[nodiscard]] inline Vector3 aheadOf(float heading) { return {std::sin(heading), 0.0f, std::cos(heading)}; }
[[nodiscard]] inline Quaternion turned(float heading) { return axisAngle({0.0f, 1.0f, 0.0f}, heading); }
/** @brief Cars look to -Z, as cameras do. */
[[nodiscard]] inline Quaternion pointed(const Vector3& way) { return axisAngle({0.0f, 1.0f, 0.0f}, std::atan2(-way.x, -way.z)); }
[[nodiscard]] inline Vector3 flat(Vector3 v) { v.y = 0.0f; return v; }
[[nodiscard]] inline float flatDistance(const Vector3& a, const Vector3& b) { return std::hypot(a.x - b.x, a.z - b.z); }
/** @brief From one angle towards another the short way round, by no more than @p most. */
[[nodiscard]] inline float turnTowards(float from, float to, float most) { return from + std::clamp(std::remainder(to - from, 2.0f * kPi), -most, most); }
[[nodiscard]] inline float approach(float value, float target, float step) { return value < target ? std::min(value + step, target) : std::max(value - step, target); }

/** @brief The same numbers in every run: what is played by a script must come out as it did before. */
class Dice
{
public:
    explicit Dice(std::uint32_t seed = 0x9e3779b9u) : state_(seed != 0 ? seed : 1) {}
    [[nodiscard]] std::uint32_t next() { state_ ^= state_ << 13; state_ ^= state_ >> 17; state_ ^= state_ << 5; return state_; }
    /** @brief From 0 up to, but not, 1. */
    [[nodiscard]] float share() { return static_cast<float>(next() >> 8) / 16777216.0f; }
    [[nodiscard]] float between(float low, float high) { return low + (high - low) * share(); }
    [[nodiscard]] int below(int count) { return count > 0 ? static_cast<int>(next() % static_cast<std::uint32_t>(count)) : 0; }
    [[nodiscard]] bool chance(float share_) { return share() < share_; }
private:
    std::uint32_t state_;
};
[[nodiscard]] inline Dice& dice() { static Dice shared; return shared; }

[[nodiscard]] inline Entity* childOf(const Entity& entity, std::string_view name)
{
    for (Entity* child : entity.children()) { if (child->name() == name) { return child; } }
    return nullptr;
}
/** @brief Whether this is the game as a web page: it begins with the lowest level of graphics, and there is nothing to quit to. */
#if defined(__EMSCRIPTEN__)
inline constexpr bool kInPage = true;
#else
inline constexpr bool kInPage = false;
#endif
/** @brief In a page, whoever has never chosen a level of graphics gets the lowest: asked before anything else sets one. */
inline void beginLow(Progress& settings)
{
    if (!kInPage || settings.has("detail")) { return; }
    for (const auto& [key, value] : {std::pair{"detail", 0.0}, {"view", 0.25}, {"shadows", 0.0}, {"lamps", 1.0}, {"renderScale", 0.6}, {"reflections", 0.0}}) { settings.set(key, Studio::JsonValue{value}); }
}

/** @brief Plays the sound of a child of that name, if there is one. */
inline void playSound(const Entity& entity, std::string_view name)
{
    if (const Entity* child = childOf(entity, name)) { if (AudioSource* source = child->get<AudioSource>()) { source->play(); } }
}
/** @brief What a ray meets that looks and shoots over a fence, whose box is no wall: see `Fence`. */
[[nodiscard]] inline std::optional<RayHit> raycastOver(World& world, const Vector3& from, const Vector3& way, float reach, const Entity* skipped = nullptr)
{
    QueryFilter filter;
    filter.ignore = skipped;
    filter.as = "Car";
    return raycast(world, from, way, reach, filter);
}
/** @brief Lets something lie about for so many seconds, and then it is cleared away. */
inline void lieFor(Entity& loose, float seconds)
{
    // As what a spark leaves is: by an emitter that is done when its one spark, which nobody sees, is gone.
    ParticleEmitter& gone = loose.add<ParticleEmitter>();
    gone.rate = 0.0f;
    gone.burst = 1;
    gone.startSize = gone.endSize = 0.001f;
    gone.lifetime = seconds;
    gone.duration = 0.05f;
    gone.removeWhenDone = true;
}
/** @brief The first of a kind in the scene; there is one player, one camera that follows, one game. */
template <typename T>
[[nodiscard]] T* theOnly(const World& world)
{
    T* found = nullptr;
    world.each<T>([&](T& one) { if (found == nullptr) { found = &one; } });
    return found;
}

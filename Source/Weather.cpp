// SPDX-License-Identifier: MIT
#include "Weather.hpp"

#include "Game.hpp"

CNA_GAMEPLAY_COMPONENT(Weather, "LastTram.Weather")

namespace
{
    // Weather that changes: dry, a shower that comes up and passes, and dry again. In seconds.
    constexpr float kDry = 100.0f, kComes = 25.0f, kFalls = 150.0f, kPasses = 25.0f;
    // What falls on a street stands on it after so long, and is gone so long after the last drop.
    constexpr float kSoaks = 30.0f, kDries = 100.0f;

    float showerAt(float clock)
    {
        const float at = std::fmod(clock, kDry + kComes + kFalls + kPasses);
        if (at < kDry) { return 0.0f; }
        if (at < kDry + kComes) { return (at - kDry) / kComes; }
        return at < kDry + kComes + kFalls ? 1.0f : 1.0f - (at - kDry - kComes - kFalls) / kPasses;
    }
}

void Weather::describe(ComponentType<Weather>& type)
{
    type.field("kind", &Weather::kind).tooltip("Rain, Changeable or Fair; Asked for what the player chose for a free ride.");
    type.field("clouds", &Weather::clouds).tooltip("The sky it rains from.");
    type.field("brightness", &Weather::brightness);
    type.field("sun", &Weather::sun);
    type.field("glow", &Weather::glow);
    type.field("haze", &Weather::haze);
    type.field("rain", &Weather::rain).tooltip("How hard it rains, from 0 to 1.");
    type.field("wet", &Weather::wet).tooltip("How wet the streets are, from 0 to 1.");
    type.field("clock", &Weather::clock).tooltip("Where changeable weather has got to, in seconds: a shower begins at 100.");
}

void Weather::onStart()
{
    if (kind == "Asked")
    {
        constexpr const char* kKinds[] = {"Fair", "Rain", "Changeable"};
        kind = kKinds[std::clamp(world().settings().integer("rideWeather", 0), 0, 2)];
    }
    if (kind == "Rain") { rain = wet = 1.0f; }
    else if (kind == "Changeable") { changes_ = true; }
    else
    {
        for (Entity* child : entity().children()) { child->setEnabled(false); }
        setEnabled(false);
        return;
    }
    cloudOver();
    tell(true);
}

void Weather::cloudOver()
{
    Studio::SceneEnvironment air = world().environment();
    if (clouds.isSet()) { air.environmentMap = clouds.id; }
    air.environmentIntensity = brightness;
    air.glow = glow;
    air.fogColor = {haze.r, haze.g, haze.b, haze.a};
    air.fogStart *= 0.5f;
    air.fogEnd *= 0.75f;
    world().setEnvironment(air);
    world().each<Camera>([this](Camera& camera) { camera.clearColor = haze; });
    if (Entity* light = world().find("Sun")) { if (Light* found = light->get<Light>()) { found->intensity = sun; found->color = {214, 222, 236, 255}; } }
    sunBefore_ = sun;
}

void Weather::tell(bool now)
{
    const bool end = wet <= 0.0f || wet >= 1.0f;
    if (!now && std::fabs(wet - told_) < (end ? 0.001f : 0.08f)) { return; }
    told_ = wet;
    Studio::SceneEnvironment air = world().environment();
    air.wetness = wet;
    world().setEnvironment(air);
}

void Weather::splash(const Vector3& eye, const Vector3& ahead)
{
    Entity* node = childOf(entity(), "Splashes");
    ParticleEmitter* splashes = node != nullptr ? node->get<ParticleEmitter>() : nullptr;
    if (splashes == nullptr) { return; }
    owed_ = std::min(owed_ + rain * 3.0f, 6.0f);
    for (; owed_ >= 1.0f; owed_ -= 1.0f)
    {
        // Nearer to the eye there are more of them to be seen.
        const float far = 1.5f + 15.0f * dice_.share() * dice_.share(), aside = (dice_.share() - 0.5f) * 1.6f * far;
        const Vector3 from = eye + ahead * far + Vector3{-ahead.z, 0.0f, ahead.x} * aside + Vector3{0.0f, 7.0f, 0.0f};
        const std::optional<RayHit> hit = raycast(world(), from, {0.0f, -1.0f, 0.0f}, 30.0f);
        if (!hit || hit->normal.y < 0.6f) { continue; }
        node->transform().setWorldPosition(hit->point + Vector3{0.0f, 0.03f, 0.0f});
        splashes->emit(1);
    }
}

void Weather::flash(float elapsed)
{
    Entity* light = world().find("Sun");
    Light* sky = light != nullptr ? light->get<Light>() : nullptr;
    if (flash_ > 0.0f)
    {
        flash_ -= elapsed;
        // Twice, as it does: once short, once longer.
        const bool lit = flash_ > 0.0f && !(flash_ > 0.2f && flash_ < 0.28f);
        if (sky != nullptr) { sky->intensity = lit ? sunBefore_ + 1.6f : sunBefore_; }
    }
    if (untilThunder_ > 0.0f && (untilThunder_ -= elapsed) <= 0.0f) { playSound(entity(), "Thunder"); }
    if (rain < 0.75f || (untilFlash_ -= elapsed) > 0.0f) { return; }
    untilFlash_ = 22.0f + 45.0f * dice_.share();
    flash_ = 0.36f;
    untilThunder_ = 0.8f + 2.6f * dice_.share();
}

void Weather::onUpdate(float elapsed)
{
    if (changes_)
    {
        clock += elapsed;
        rain = showerAt(clock);
        wet = std::clamp(wet + (rain > 0.05f ? rain * elapsed / kSoaks : -elapsed / kDries), 0.0f, 1.0f);
        tell(false);
    }
    const Camera* camera = nullptr;
    world().each<Camera>([&camera](Camera& one) { if (one.isPrimary && camera == nullptr) { camera = &one; } });
    if (camera == nullptr) { return; }
    const Vector3 eye = camera->entity().transform().worldPosition(), ahead = normalize(flat(camera->entity().transform().forward()));
    // The rooms lie under their houses, and the tunnel under the river: it does not rain there, and is heard from afar.
    const bool under = eye.y < -1.0f;
    if (Entity* drops = childOf(entity(), "Drops"))
    {
        drops->transform().setWorldPosition(eye + ahead * 7.0f + Vector3{0.0f, 7.5f, 0.0f});
        if (ParticleEmitter* emitter = drops->get<ParticleEmitter>())
        {
            const float most = static_cast<float>(emitter->maximum) * (world().settings().integer("detail", 1) == 0 ? 0.5f : 1.0f);
            emitter->rate = under ? 0.0f : most * rain;
        }
    }
    if (!under && rain > 0.0f && length(ahead) > 0.5f) { splash(eye, ahead); }
    if (Entity* heard = childOf(entity(), "Rain Sound")) { if (AudioSource* sound = heard->get<AudioSource>()) { sound->volume = rain * (under ? 0.1f : 0.45f); } }
    flash(elapsed);
}

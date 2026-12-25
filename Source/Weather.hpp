// SPDX-License-Identifier: MIT
#pragma once

/** @file Weather.hpp @brief Rain: its drops, its sound, its thunder, and what it does to the streets. */

#include "Common.hpp"

/**
 * @brief The weather over a scene.
 *
 * Its children are "Drops" and "Splashes", which fall and strike round whoever looks, and "Rain Sound" and "Thunder".
 * The streets get wet while it rains and dry slowly afterwards; on wet ones tyres hold less (see `Car`).
 */
class Weather final : public Behaviour
{
public:
    static void describe(ComponentType<Weather>& type);

    /** @brief "Rain", "Changeable", or "Fair", which is no weather at all. "Asked": what the player chose for a free ride. */
    std::string kind = "Asked";
    /** @brief The sky under which it rains, in place of the scene's own, and how bright it is; and the light, the colour of the haze and the lit windows under it. */
    AssetRef clouds;
    float brightness = 0.5f, sun = 0.5f, glow = 0.3f;
    Color haze{150, 156, 162, 255};
    /** @brief How hard it rains and how wet the streets are, from 0 to 1. */
    float rain = 0.0f, wet = 0.0f;
    /** @brief Where weather that changes has got to, in seconds: a shower begins at a hundred. */
    float clock = 0.0f;

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    void cloudOver();
    /** @brief Tells the scene, by steps: every change of it makes a thousand materials anew. */
    void tell(bool now);
    void splash(const Vector3& eye, const Vector3& ahead);
    void flash(float elapsed);

    Dice dice_{77};  // Its own: rain must not change what else happens in a scene that is played by a script.
    bool changes_ = false;
    float told_ = -1.0f, sunBefore_ = 1.0f, untilFlash_ = 18.0f, flash_ = 0.0f, untilThunder_ = -1.0f, owed_ = 0.0f;
};

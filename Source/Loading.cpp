// SPDX-License-Identifier: MIT
#include "Loading.hpp"

#include <chrono>

namespace
{
    // Something worth knowing, for whoever waits for the scene: another one each time.
    constexpr const char* kHints[] = {
        "An officer has to see what you do. A shot he hears from round the corner.",
        kInPage ? "Under forty miles an hour in town nobody asks questions. T holds the car there for you." : "Under forty miles an hour in town nobody asks questions. F5 holds the car there for you.",
        "A red light is a fine if an officer sees it. So is a knock against another car.",
        "A gun in the hand, where an officer sees it, is an arrest. H puts it away.",
        "Two shots at a wheel take it off. A car on three wheels is slow; on one it lies where it is.",
        "The horn clears the way: K, held down.",
        "Petrol is sold where the map has a P. A garage, M, mends what was shot at.",
        "A car that is shut is opened by holding U. A make you do not know takes longer.",
        "Tab unfolds the map. Blue dots are the police, red ones the mob.",
        "The streetcar and the elevated cost nothing and are never stopped by the police.",
        "Each ward of Port Merrow has its own tune. Out of town it is the wind and the birds.",
        "G changes to gears by hand: B up, V down, X the clutch.",
        "Some drivers fight for their cars. Put your foot down before he has the door open, or see him off.",
        "C looks at the car another way. The fourth is from the seat."};
    std::size_t hint = 0;  // The one that is shown: the same before a scene is read and after it.

    void tell(const World& world)
    {
        if (Entity* line = world.find("LoadingHint")) { if (Text* text = line->get<Text>()) { text->text = kHints[hint]; } }
    }
}

void Loading::show(World& world, float share)
{
    const Entity* page = world.find("Loading");
    if (page == nullptr) { return; }
    for (Entity* part : page->children())
    {
        const float most = part->name() == "LoadingShade" ? 185.0f : 255.0f;
        const auto alpha = static_cast<std::uint8_t>(std::lround(std::clamp(share, 0.0f, 1.0f) * most));
        if (UiImage* image = part->get<UiImage>()) { image->color.a = alpha; }
        if (Text* text = part->get<Text>()) { text->color.a = alpha; }
    }
}

void Loading::leave(World& world, const std::string& scene, float fade)
{
    leaving_ = true;
    hint = static_cast<std::size_t>(std::chrono::steady_clock::now().time_since_epoch().count() / 1000) % std::size(kHints);
    tell(world);
    if (Entity* page = world.find("Loading")) { page->setEnabled(true); }
    for (const Cards::Card& card : Cards::kCards)
    {
        if (scene != card.scene) { continue; }
        if (Entity* picture = world.find("LoadingCard")) { if (UiImage* image = picture->get<UiImage>()) { image->texture = AssetRef{Uuid::parse(card.picture)}; } }
        if (Entity* words = world.find("LoadingWord")) { if (Text* text = words->get<Text>()) { text->text = card.says; } }
    }
    show(world, world.curtain());
    world.loadScene(scene, fade);
}

void Loading::update(World& world)
{
    if (leaving_) { show(world, world.curtain()); return; }
    if (gone_) { return; }
    const auto away = [&] { gone_ = true; if (Entity* page = world.find("Loading")) { page->setEnabled(false); } };
    if (first_ == 3)
    {
        // A scene nobody has come to from another, as the first of the game, begins at once.
        if (world.curtain() < 0.5f) { away(); return; }
        tell(world);
    }
    if (first_ > 0) { --first_; return; }
    left_ -= std::min(world.realElapsed(), 0.05f) / 0.5f;
    if (left_ <= 0.0f) { away(); return; }
    show(world, left_);
}

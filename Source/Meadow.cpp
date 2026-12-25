// SPDX-License-Identifier: MIT
#include "Meadow.hpp"

#include "Car.hpp"
#include "Country.hpp"

#include <array>

CNA_GAMEPLAY_COMPONENT(Meadow, "LastTram.Meadow")

namespace
{
    constexpr float kPatch = Country::kGrowsSide;
    constexpr int kSide = static_cast<int>(std::size(Country::kGrows));

    /** @brief What grows on a patch of the land; a point for nothing. */
    char growsAt(int column, int row)
    {
        static const std::vector<std::string> chart = [] {
            std::vector<std::string> rows;
            for (const char* packed : Country::kGrows)
            {
                std::string& one = rows.emplace_back();
                for (const char* at = packed; *at != '\0';)
                {
                    const char what = *at++;
                    std::size_t times = 0;
                    while (*at >= '0' && *at <= '9') { times = times * 10 + static_cast<std::size_t>(*at++ - '0'); }
                    one.append(times, what);
                }
            }
            return rows;
        }();
        return column < 0 || row < 0 || column >= kSide || row >= kSide ? '.' : chart[static_cast<std::size_t>(row)][static_cast<std::size_t>(column)];
    }
    int wrapped(int value, int by) { return ((value % by) + by) % by; }
}

void Meadow::describe(ComponentType<Meadow>& type)
{
    type.field("grass", &Meadow::grass);
    type.field("flowers", &Meadow::flowers);
    type.field("wheat", &Meadow::wheat);
    type.field("fern", &Meadow::fern);
    type.field("reeds", &Meadow::reeds);
    type.field("laid", &Meadow::laid).tooltip("Wheat that a car has gone over; its ears point to -Z.");
}

void Meadow::onStart()
{
    for (Entity* child : entity().children()) { patches_.push_back({child->handle()}); child->setEnabled(false); }
    across_ = static_cast<int>(std::sqrt(static_cast<float>(patches_.size())) + 0.5f);
    // A slow machine gets the near half of it.
    beginLow(world().settings());
    const int level = world().settings().integer("detail", 1);
    reach_ = std::min(level <= 0 ? 13.0f : level == 1 ? 20.0f : 24.0f, (static_cast<float>(across_) * 0.5f - 0.5f) * kPatch);
}

bool Meadow::settle(Patch& patch, int column, int row)
{
    Entity* shown = world().find(patch.shown);
    patch.column = column;
    patch.row = row;
    patch.grows = patch.flat = false;
    const char what = growsAt(column, row);
    if (shown == nullptr || what == '.') { return true; }
    const Vector3 middle{Country::kGrowsFrom[0] + (static_cast<float>(column) + 0.5f) * kPatch, 0.0f, Country::kGrowsFrom[1] + (static_cast<float>(row) + 0.5f) * kPatch};
    // How the ground lies there: at the middle, and a step out to each corner, for it may be folded under the patch.
    constexpr float kStep = 1.2f;
    std::array<float, 5> high{};
    for (std::size_t k = 0; k < high.size(); ++k)
    {
        const Vector3 from = middle + (k == 0 ? Vector3{} : Vector3{(k & 1) != 0 ? -kStep : kStep, 0.0f, k > 2 ? kStep : -kStep}) + Vector3{0.0f, 90.0f, 0.0f};
        const std::optional<RayHit> ground = raycastOver(world(), from, {0.0f, -1.0f, 0.0f}, 200.0f);
        if (!ground) { return true; }
        // Somebody stands there, or a car: try again when he has gone on.
        if (ground->entity == nullptr || ground->entity->name() != "Solid") { patch.column = kNowhere; return true; }
        high[k] = ground->point.y;
    }
    // The foot of a tree or a pole is no ground.
    for (std::size_t k = 1; k < high.size(); ++k) { if (std::abs(high[k] - high[0]) > 1.6f) { high[k] = high[0]; } }
    const Vector3 up = normalize({(high[1] + high[3] - high[2] - high[4]) / (4.0f * kStep), 1.0f, (high[1] + high[2] - high[3] - high[4]) / (4.0f * kStep)});
    if (up.y < 0.75f) { return true; }
    const std::uint32_t lot = (static_cast<std::uint32_t>(column) * 73856093u) ^ (static_cast<std::uint32_t>(row) * 19349663u);
    ModelRenderer* renderer = shown->get<ModelRenderer>();
    renderer->model = what == 'h' ? wheat : what == 'f' ? fern : what == 'r' ? reeds : (lot >> 7) % 5 == 0 ? flowers : grass;
    // Upright on the slope it stands on, and turned by quarters, so that no two beside each other are the same.
    const Vector3 lean = cross({0.0f, 1.0f, 0.0f}, up);
    const Quaternion turn = axisAngle({0.0f, 1.0f, 0.0f}, static_cast<float>((lot >> 11) % 4) * kPi * 0.5f);
    shown->transform().rotation = length(lean) > 1.0e-4f ? combine(turn, axisAngle(lean, std::asin(std::min(length(lean), 1.0f)))) : turn;
    shown->transform().position = patch.place = middle + Vector3{0.0f, (high[1] + high[2] + high[3] + high[4]) * 0.25f, 0.0f};
    patch.grows = true;
    return false;
}

void Meadow::onUpdate(float)
{
    if (across_ < 1) { return; }
    Vector3 eye;
    world().each<Camera>([&](const Camera& camera) { if (camera.isPrimary) { eye = camera.entity().transform().worldPosition(); } });
    const int column = static_cast<int>(std::floor((eye.x - Country::kGrowsFrom[0]) / kPatch)), row = static_cast<int>(std::floor((eye.z - Country::kGrowsFrom[1]) / kPatch));
    const int half = across_ / 2, west = column - half, north = row - half;
    // In the town, and high above everything, there is nothing to set out.
    const bool away = column < -half || row < -half || column > kSide + half || row > kSide + half;
    int places = 30;  // No more places looked for in one picture than this: one who has just come here sees it grow for a moment.
    for (std::size_t i = 0; i < patches_.size(); ++i)
    {
        Patch& patch = patches_[i];
        const int here = west + wrapped(static_cast<int>(i) % across_ - west, across_), there = north + wrapped(static_cast<int>(i) / across_ - north, across_);
        if (patch.column != here || patch.row != there)
        {
            if (away || places <= 0) { patch.grows = false; patch.column = kNowhere; }
            else if (!settle(patch, here, there)) { --places; }
        }
        Entity* shown = world().find(patch.shown);
        if (shown == nullptr) { continue; }
        // It rises out of the ground as one comes nearer, over the last metres at which it is seen at all.
        const float tall = patch.grows ? std::clamp((reach_ - length(patch.place - eye)) / 5.0f, 0.0f, 1.0f) : 0.0f;
        if (shown->isEnabled() != (tall > 0.02f)) { shown->setEnabled(tall > 0.02f); }
        if (tall > 0.02f) { shown->transform().scale = {1.0f, !patch.flat || shown->get<ModelRenderer>()->model == laid ? tall : std::min(tall, 0.3f), 1.0f}; }
    }
    if (away) { return; }
    // Where a car goes nothing stays standing.
    world().each<Car>([&](const Car& car) {
        const Vector3 at = car.entity().transform().worldPosition();
        const int there = static_cast<int>(std::floor((at.x - Country::kGrowsFrom[0]) / kPatch)), over = static_cast<int>(std::floor((at.z - Country::kGrowsFrom[1]) / kPatch));
        Patch& patch = patches_[static_cast<std::size_t>(wrapped(over, across_) * across_ + wrapped(there, across_))];
        if (patch.column == there && patch.row == over && patch.grows && !patch.flat && std::abs(at.y - patch.place.y) < 2.5f)
        {
            patch.flat = true;
            Entity* shown = world().find(patch.shown);
            ModelRenderer* renderer = shown != nullptr ? shown->get<ModelRenderer>() : nullptr;
            if (renderer != nullptr && renderer->model == wheat)
            {
                // It falls the way the car goes. How the ground leans there it keeps from before.
                const Vector3 up = shown->transform().up(), lean = cross({0.0f, 1.0f, 0.0f}, up);
                const Quaternion along = pointed(car.entity().transform().forward() * (car.speed() < 0.0f ? -1.0f : 1.0f));
                shown->transform().rotation = length(lean) > 1.0e-4f ? combine(along, axisAngle(lean, std::asin(std::min(length(lean), 1.0f)))) : along;
                renderer->model = laid;
            }
        }
    });
}

// SPDX-License-Identifier: MIT
#include "Boat.hpp"

CNA_GAMEPLAY_COMPONENT(Boat, "LastTram.Boat")

void Boat::describe(ComponentType<Boat>& type)
{
    type.field("route", &Boat::route).tooltip("Merrow, Channel or Lake: the round it keeps to.");
    type.field("begin", &Boat::begin).tooltip("Metres along its round where it is when the scene begins.");
    type.field("speed", &Boat::speed).tooltip("Metres a second.");
}

void Boat::onStart()
{
    const auto take = [this](const auto& round) { for (const auto& point : round) { points_.push_back({point[0], City::kWater, point[1]}); } };
    if (route == "Channel") { take(City::kBoatChannel); } else if (route == "Lake") { take(City::kBoatLake); } else { take(City::kBoatMerrow); }
    for (std::size_t i = 0; i < points_.size(); ++i)
    {
        lengths_.push_back(total_);
        total_ += length(points_[(i + 1) % points_.size()] - points_[i]);
    }
    along_ = begin;
}

Vector3 Boat::at(float along) const
{
    if (points_.empty() || total_ <= 0.0f) { return {}; }
    along = std::fmod(std::fmod(along, total_) + total_, total_);
    std::size_t i = static_cast<std::size_t>(std::upper_bound(lengths_.begin(), lengths_.end(), along) - lengths_.begin()) - 1;
    i = std::min(i, points_.size() - 1);
    const Vector3 from = points_[i], to = points_[(i + 1) % points_.size()];
    const float far = length(to - from);
    return far > 0.0f ? from + (to - from) * ((along - lengths_[i]) / far) : from;
}

void Boat::onUpdate(float elapsed)
{
    if (points_.empty()) { return; }
    along_ += speed * elapsed;
    // Where its middle is, and which way it lies: from a little behind to a little before, so that it comes round a bend as a hull does.
    const Vector3 here = at(along_), way = at(along_ + 5.0f) - at(along_ - 5.0f);
    const float swell = static_cast<float>(std::sin(world().time() * 0.9 + static_cast<double>(begin) * 0.01)) * 0.06f;
    transform().setWorldPosition(here + Vector3{0.0f, swell, 0.0f});
    if (length(flat(way)) > 0.01f) { transform().rotation = pointed(normalize(flat(way))); }
}

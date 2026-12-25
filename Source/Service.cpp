// SPDX-License-Identifier: MIT
#include "Service.hpp"

CNA_GAMEPLAY_COMPONENT(Service, "LastTram.Service")
CNA_GAMEPLAY_COMPONENT(Door, "LastTram.Door")

void Door::describe(ComponentType<Door>& type)
{
    type.field("to", &Door::to).tooltip("The name of an entity: where one stands afterwards, and as it is turned.");
    type.field("prompt", &Door::prompt).tooltip("What the player is told: Go in, Go out.");
    type.field("reach", &Door::reach).tooltip("How near one has to be, in metres.");
}

void Door::open(float share) const
{
    constexpr float kWide = 1.5f;  // Eighty-six degrees: a little less than flat against the wall of the passage.
    const float s = std::clamp(share, 0.0f, 1.0f);
    if (Entity* leaf = childOf(entity(), "Leaf")) { leaf->transform().rotation = turned(kWide * s * s * (3.0f - 2.0f * s)); }
}

void Service::describe(ComponentType<Service>& type)
{
    type.field("kind", &Service::kind).tooltip("fuel or repair, for whoever sits at a wheel; doctor, pistol, shotgun or tommy, on foot.");
    type.field("reach", &Service::reach).tooltip("How near one has to be, in metres.");
}

// SPDX-License-Identifier: MIT
#include "Service.hpp"

CNA_GAMEPLAY_COMPONENT(Service, "LastTram.Service")

void Service::describe(ComponentType<Service>& type)
{
    type.field("kind", &Service::kind).tooltip("fuel or repair, for whoever sits at a wheel; doctor, pistol, shotgun or tommy, on foot.");
    type.field("reach", &Service::reach).tooltip("How near one has to be, in metres.");
}

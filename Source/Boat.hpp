// SPDX-License-Identifier: MIT
#pragma once

#include "Common.hpp"

/**
 * @brief Something that goes on the water, round and round: a tug on the river, the barge it tows, the steamer of the lake.
 *
 * It keeps to its round as `City.hpp` has it, lies on the water, and rises and falls a little as water does.
 */
class Boat final : public Behaviour
{
public:
    static void describe(ComponentType<Boat>& type);
    std::string route = "Merrow";  ///< Merrow, Channel or Lake.
    float begin = 0.0f;            ///< Metres along its round where it is when the scene begins.
    float speed = 3.4f;            ///< Metres a second.

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    [[nodiscard]] Vector3 at(float along) const;
    std::vector<Vector3> points_;
    std::vector<float> lengths_;
    float total_ = 0.0f, along_ = 0.0f;
};

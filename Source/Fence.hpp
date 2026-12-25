// SPDX-License-Identifier: MIT
#pragma once

/** @file Fence.hpp @brief The fences out in the country: they stop whoever walks, and a car goes through them. */

#include "Common.hpp"

#include <unordered_map>
#include <vector>

/**
 * @brief Every fence of the land: each child is one span of it, from its own place along its -Z.
 *
 * A span stops people and beasts. Cars do not touch it: this looks where they go, and where one meets a span that is gone,
 * its rails lie about in pieces and the car has lost some of its speed. Far from whoever looks a span is neither drawn nor
 * touched, and one that was broken is whole again when nobody has been near it for a while.
 */
class Fence final : public Behaviour
{
public:
    static void describe(ComponentType<Fence>& type);
    AssetRef rail, post;       ///< What a fence of rails falls into: half a rail, and the post.
    AssetRef slat, pale, corner;  ///< And one of pales, whose post is the corner.

    /** @brief How many spans have been broken since the scene began. */
    [[nodiscard]] int broken() const { return count_; }

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;
    void onFixedUpdate(float step) override;

private:
    struct Span
    {
        EntityHandle shown;
        Vector3 from, to;
        AssetRef whole;             // Its model, and its box, for when it is whole again.
        Vector3 size, center;
        bool pales = false, alone = false;     // `alone`: only a post, where a fence ends.
        bool broken = false, felled = false;   // `felled`: its post too. Else that stands, for what is left of the fence hangs on it.
    };
    /** @param felled Whether the car met the post as well: then the span before it, which hung on that, comes down with it. */
    void breakDown(std::size_t index, const Vector3& speed, bool felled);
    void mend(Span& span);
    void piece(const AssetRef& model, const Vector3& at, const Quaternion& turn, const Vector3& size, const Vector3& speed);
    [[nodiscard]] static long long cellOf(float x, float z);

    std::vector<Span> spans_;
    std::unordered_map<long long, std::vector<std::size_t>> near_;  // Which spans begin in each square of the land.
    float wait_ = 0.0f;
    int count_ = 0;
};

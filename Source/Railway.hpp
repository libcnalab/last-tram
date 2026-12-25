// SPDX-License-Identifier: MIT
#pragma once

/** @file Railway.hpp @brief The railway of the lake country: its timetable, the cars that run by it, and the crossing on Shore Road. */

#include "Common.hpp"

/**
 * @brief Where the trains are, reckoned from nothing but the time.
 *
 * Whoever wants to know asks here: the cars of the trains, the bell at the crossing, and those who come to it on the
 * road. So they can never be of two opinions.
 */
namespace Railway
{
    /** @brief The clock the trains go by: that of the world, and what a story has put it on by. Below nought: none runs, as on the Sunday of the race. */
    [[nodiscard]] double clock(const World& world);
    [[nodiscard]] float total();
    /** @brief How far a train's nose has come from the end of the line it set out from. Far beyond the other end once it is through. */
    [[nodiscard]] float nose(int train, double clock);
    /** @brief A place along the line, from the west. @param way Which way the line goes there, eastwards. */
    [[nodiscard]] Vector3 at(float along, Vector3* way = nullptr);
    /** @brief Whether a train is on the crossing or will soon be. */
    [[nodiscard]] bool isShut(double clock);
    /** @brief Where Shore Road goes over the line. */
    [[nodiscard]] Vector3 crossing();
    /** @brief How far one who comes to the crossing on the road can still go, when it is shut: a large number when it is not, or when it is not before him, or when he is on it already. */
    [[nodiscard]] float room(const World& world, const Vector3& here, const Vector3& ahead, float nose);
}

/** @brief One car of a train: in its place on the line, on two bogies. The engine turns its wheels, smokes, whistles, and strikes what is before it. */
class Rolling final : public Behaviour
{
public:
    static void describe(ComponentType<Rolling>& type);
    int train = 0;        ///< Which of `Country::kTrains`.
    float behind = 0.0f;  ///< Metres from the nose of the train to the middle of this car.
    float half = 3.6f;    ///< From its middle to either bogie.
    bool engine = false;

protected:
    void onStart() override;
    void onUpdate(float elapsed) override;

private:
    void strike(const Vector3& way, float speed);
    std::vector<EntityHandle> axles_;
    EntityHandle rods_, steam_;
    bool out_ = false, whistled_ = false;
    float loud_ = -1.0f;
};

/** @brief The crossing: while a train is near, its bell rings and the discs swing. */
class LevelCrossing final : public Behaviour
{
public:
    static void describe(ComponentType<LevelCrossing>& type);
    [[nodiscard]] bool isShut() const { return shut_; }

protected:
    void onUpdate(float elapsed) override;

private:
    bool shut_ = false;
    float swing_ = 0.0f, since_ = 0.0f;
};

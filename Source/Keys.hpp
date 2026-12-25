// SPDX-License-Identifier: MIT
#pragma once

/** @file Keys.hpp @brief What the keys are called, and which of them does what: as the player has set them, and on what the player holds. */

#include "Common.hpp"

#include "CNA/Gameplay/Input.hpp"

#include <string>
#include <string_view>

/** @brief A key as a menu names it: "Left Shift", "Right mouse button", "D-pad up". */
[[nodiscard]] std::string keyName(const std::string& key);

/** @brief Whether @p key is one of a gamepad's. */
[[nodiscard]] bool ofGamepad(std::string_view key);

/** @brief The first key that does @p action: on the gamepad, if that was used last, and otherwise on the keyboard or the mouse. */
[[nodiscard]] std::string keyFor(const CNA::Gameplay::Input& input, std::string_view action);

/**
 * @brief @p text with its "{Action}" replaced by the keys that do it, as one says them: "the right mouse button or U", "RB".
 *
 * Besides the actions of the input map there are {Move}, {Look}, {Drive}, {Arms} and {Ask}, which are more than one key.
 */
[[nodiscard]] std::string withKeys(const CNA::Gameplay::Input& input, std::string_view text);

/** @brief The keys, and beside each what it does, a line for each: for whoever stops the game to look something up. */
struct KeyList { std::string keys, what; };
[[nodiscard]] KeyList keysOnFoot(const CNA::Gameplay::Input& input);
[[nodiscard]] KeyList keysAtTheWheel(const CNA::Gameplay::Input& input);

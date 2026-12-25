// SPDX-License-Identifier: MIT
#include "Keys.hpp"

#include <algorithm>
#include <cctype>
#include <iterator>
#include <vector>

using namespace CNA::Gameplay;

namespace
{
    /** @brief What Studio calls a key, what a menu calls it, and what one says in a sentence. */
    struct Called { std::string_view key, shown, said; };
    constexpr Called kCalled[] = {
        {"MouseLeft", "Left mouse button", "the left mouse button"}, {"MouseRight", "Right mouse button", "the right mouse button"}, {"MouseMiddle", "Middle mouse button", "the middle mouse button"},
        {"LeftControl", "Left Ctrl", "Ctrl"}, {"RightControl", "Right Ctrl", "Ctrl"}, {"LeftShift", "Left Shift", "Shift"}, {"RightShift", "Right Shift", "Shift"},
        {"LeftAlt", "Left Alt", "Alt"}, {"RightAlt", "Right Alt", "Alt"}, {"CapsLock", "Caps Lock", "Caps Lock"}, {"Back", "Backspace", "Backspace"}, {"Escape", "Esc", "Esc"},
        {"PageUp", "Page Up", "Page Up"}, {"PageDown", "Page Down", "Page Down"},
        {"Left", "Left arrow", "the left arrow"}, {"Right", "Right arrow", "the right arrow"}, {"Up", "Up arrow", "the up arrow"}, {"Down", "Down arrow", "the down arrow"},
        {"PadA", "A", "A"}, {"PadB", "B", "B"}, {"PadX", "X", "X"}, {"PadY", "Y", "Y"}, {"PadStart", "Start", "Start"}, {"PadBack", "Back", "Back"},
        {"PadLeftShoulder", "LB", "LB"}, {"PadRightShoulder", "RB", "RB"}, {"PadLeftTrigger", "LT", "LT"}, {"PadRightTrigger", "RT", "RT"},
        {"PadLeftStick", "L3", "L3"}, {"PadRightStick", "R3", "R3"},
        {"PadDPadUp", "D-pad up", "D-pad up"}, {"PadDPadDown", "D-pad down", "D-pad down"}, {"PadDPadLeft", "D-pad left", "D-pad left"}, {"PadDPadRight", "D-pad right", "D-pad right"}};

    std::string named(const std::string& key, bool said)
    {
        if (const auto* found = std::ranges::find(kCalled, std::string_view{key}, &Called::key); found != std::end(kCalled)) { return std::string{said ? found->said : found->shown}; }
        // The digits of the keyboard are "D1", those beside it "NumPad1".
        if (key.size() == 2 && key[0] == 'D' && std::isdigit(static_cast<unsigned char>(key[1])) != 0) { return key.substr(1); }
        if (key.rfind("NumPad", 0) == 0) { return "Numpad " + key.substr(6); }
        return key;
    }

    /** @brief The keys of @p action on what the player holds; those on the other thing when it has none there. */
    std::vector<std::string> keysHere(const Input& input, std::string_view action)
    {
        const std::vector<std::string> all = input.keysOf(action);
        std::vector<std::string> here;
        std::ranges::copy_if(all, std::back_inserter(here), [&](const std::string& key) { return ofGamepad(key) == input.byGamepad(); });
        return here.empty() ? all : here;
    }

    /** @brief One of them or two, as one says them. */
    std::string said(const Input& input, std::string_view action)
    {
        std::string first;
        for (const std::string& key : keysHere(input, action))
        {
            const std::string name = named(key, true);
            if (first.empty()) { first = name; } else if (name != first) { return first + " or " + name; }
        }
        return first.empty() ? std::string{"no key"} : first;
    }

    /** @brief The four keys that go four ways: "W, A, S and D", whatever has been put in their place. */
    std::string fourWays(const Input& input)
    {
        std::string all;
        int at = 0;
        for (const char* side : {"MoveY+", "MoveX-", "MoveY-", "MoveX+"}) { all.append(at == 0 ? "" : at == 3 ? " and " : ", ").append(keyFor(input, side)); ++at; }
        return all;
    }

    std::string meant(const Input& input, std::string_view word)
    {
        const bool pad = input.byGamepad();
        if (word == "Move") { return pad ? "the left stick" : fourWays(input); }
        if (word == "Look") { return pad ? "the right stick" : "the mouse"; }
        if (word == "Drive") { return pad ? "RT, LT and the left stick" : fourWays(input); }
        if (word == "Arms") { return pad ? said(input, "NextArm") : "the mouse wheel or " + keyFor(input, "Arm1") + " to " + keyFor(input, "Arm4"); }
        if (word == "Ask") { return pad ? "the D-pad" : keyFor(input, "Arm1") + " to " + keyFor(input, "Arm4"); }
        return said(input, word);
    }

    struct Line { const char* action; const char* what; };
    KeyList list(const Input& input, const auto& lines)
    {
        KeyList all;
        for (const Line& line : lines)
        {
            // What the gamepad has no button for is not on its list.
            const std::vector<std::string> bound = input.keysOf(line.action);
            if (input.byGamepad() && !bound.empty() && std::ranges::none_of(bound, ofGamepad)) { continue; }
            std::string keys = meant(input, line.action);
            // Said shortly: there is room for a word or two.
            for (const std::string_view article : {"the ", " button"}) { for (std::size_t at = keys.find(article); at != std::string::npos; at = keys.find(article)) { keys.erase(at, article.size()); } }
            keys[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(keys[0])));
            all.keys.append(all.keys.empty() ? "" : "\n").append(keys);
            all.what.append(all.what.empty() ? "" : "\n").append(line.what);
        }
        return all;
    }
}

bool ofGamepad(std::string_view key) { return key.starts_with("Pad"); }

std::string keyName(const std::string& key) { return named(key, false); }

std::string keyFor(const Input& input, std::string_view action)
{
    const std::vector<std::string> keys = keysHere(input, action);
    return keys.empty() ? std::string{"-"} : named(keys.front(), false);
}

std::string withKeys(const Input& input, std::string_view text)
{
    std::string out;
    for (std::size_t at = 0; at < text.size();)
    {
        const std::size_t open = text.find('{', at), close = open == std::string_view::npos ? open : text.find('}', open);
        if (close == std::string_view::npos) { out += text.substr(at); break; }
        out += text.substr(at, open - at);
        std::string keys = meant(input, text.substr(open + 1, close - open - 1));
        // "the right mouse button" at the head of a sentence.
        if (out.empty() || out.ends_with(". ")) { keys[0] = static_cast<char>(std::toupper(static_cast<unsigned char>(keys[0]))); }
        out += keys;
        at = close + 1;
    }
    return out;
}

KeyList keysOnFoot(const Input& input)
{
    static constexpr Line kLines[] = {{"Move", "go"}, {"Walk", "walk, held"}, {"Jump", "jump"}, {"Crouch", "down, and up"}, {"Use", "speak, take, get in"},
                                      {"Ask", "ask, once spoken to"}, {"Fire", "fire, strike"}, {"Arms", "weapons"}, {"Reload", "load"}, {"Holster", "hide it, draw it"}, {"Drop", "drop it"},
                                      {"Inventory", "what one carries"}, {"Map", "the map"}};
    return list(input, kLines);
}

KeyList keysAtTheWheel(const Input& input)
{
    static constexpr Line kLines[] = {{"Drive", "gas, brake, steer"}, {"HandBrake", "hand brake"}, {"Horn", "horn"}, {"Limiter", "keep to the limit"}, {"Camera", "another view"},
                                      {"Gears", "gears by hand"}, {"Fire", "fire out of it"}, {"Use", "get out; fuel"}, {"Map", "the map"}};
    return list(input, kLines);
}

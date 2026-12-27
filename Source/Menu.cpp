// SPDX-License-Identifier: MIT
#include "Menu.hpp"

#include "Keys.hpp"

#include <cctype>

CNA_GAMEPLAY_COMPONENT(Menu, "LastTram.Menu")

namespace
{
    // What the page of keys lists: what the game asks for, and what it is called there.
    struct Bind { const char* action; const char* label; };
    constexpr Bind kBinds[] = {{"MoveY+", "Forward"}, {"MoveY-", "Back"}, {"MoveX-", "Left"}, {"MoveX+", "Right"}, {"Walk", "Walk"}, {"WalkToggle", "Walk for good"}, {"Jump", "Jump"}, {"Crouch", "Crouch"}, {"Use", "Action"}, {"Fire", "Fire"}, {"Reload", "Reload"}, {"Holster", "Hide weapon"}, {"Drop", "Drop weapon"}, {"NextArm", "Next weapon"}, {"PrevArm", "Weapon before"}, {"Inventory", "Inventory"}, {"Objectives", "Objectives"}, {"Map", "City map"}, {"HandBrake", "Hand brake"}, {"Limiter", "Speed limiter"}, {"Horn", "Horn"}, {"Gears", "Gears by hand"}, {"GearUp", "Gear up"}, {"GearDown", "Gear down"}, {"Clutch", "Clutch"}, {"Camera", "Change view"}, {"LookLeft", "Look left"}, {"LookRight", "Look right"}, {"Skip", "Skip a scene"}, {"Pause", "Pause"}};
    constexpr const char* kPages[] = {"Main", "Chapters", "Rides", "Album", "Options", "Controls", "Audio", "Video", "Game", "Credits"};
    struct Chapter { const char* button; const char* scene; int number; };
    constexpr Chapter kChapters[] = {{"Chapter1", "Scenes/Tale1.cnascene", 0}, {"Chapter2", "Scenes/Mission2.cnascene", 1}, {"Chapter3", "Scenes/Tale3.cnascene", 2}, {"Chapter4", "Scenes/Bar4.cnascene", 3},
                                     {"Chapter5", "Scenes/Tale5.cnascene", 4}, {"Chapter6", "Scenes/Bar6.cnascene", 5}, {"Chapter7", "Scenes/Tale7.cnascene", 6}};
}

void Menu::describe(ComponentType<Menu>&) {}

void Menu::open(const char* page)
{
    page_ = page;
    for (const char* name : kPages) { if (Entity* entity = world().find(std::string{name} + "Page")) { entity->setEnabled(page_ == name); } }
    const char* first = page_ == "Main" ? (world().progress().isSaved() ? "Continue" : "New") : page_ == "Chapters" ? "Chapter1" : page_ == "Rides" ? "Ride" : page_ == "Album" ? "NextCar" : page_ == "Options" ? "OptControls" : page_ == "Controls" ? "BackControls" : page_ == "Audio" ? "Sound" : page_ == "Video" ? "Fullscreen" : page_ == "Game" ? "Metric" : "BackCredits";
    if (Entity* entity = world().find(first)) { world().ui().focus(entity); }
    // The album has a place of its own, on the quay, where a car stands on the ground.
    if (Entity* stage = world().find("Stage")) { stage->setEnabled(page_ == "Album"); }
    const Entity* from = world().find(page_ == "Album" ? "Album View" : "Street View");
    if (Entity* camera = world().find("Camera"); camera != nullptr && from != nullptr) { camera->transform().position = from->transform().position; camera->transform().rotation = from->transform().rotation; }
    // The name of the game stands over the short pages only: the long ones need its room.
    for (const char* name : {"Name", "Where"}) { if (Entity* entity = world().find(name)) { entity->setEnabled(page_ != "Controls" && page_ != "Audio" && page_ != "Video" && page_ != "Game" && page_ != "Credits"); } }
    if (page_ == "Album") { showCar(car_); }
    if (page_ == "Rides")
    {
        chooseRideCar(0);
        chooseRideCrowd(nullptr);
        chooseRideWeather(false);
        // The other free ride is for whoever has come to the end of the story.
        if (Entity* button = world().find("RideExtreme")) { if (UiButton* one = button->get<UiButton>()) { one->interactable = std::max(world().settings().number("chapter"), world().progress().number("chapter")) >= 7.0; } }
    }
    if (page_ == "Main") { choosePlayer(0); }
    if (page_ == "Video") { choosePicture(nullptr); }
    asking_ = -1;
    if (page_ == "Controls") { showKeys(); }
}

void Menu::chooseRideCar(int step)
{
    // The Marlow is everybody's; the others are for those who have sat in them.
    Progress& settings = world().settings();
    const int count = static_cast<int>(std::size(Stock::kCars));
    int at = 0;
    for (int i = 0; i < count; ++i) { if (settings.text("rideCar") == Stock::kCars[i].name) { at = i; } }
    for (int tried = 0; step != 0 && tried < count; ++tried)
    {
        at = (at + 1) % count;
        if (at == 0 || settings.flag(std::string{"driven."} + Stock::kCars[at].name)) { break; }
    }
    if (step != 0) { settings.set("rideCar", Studio::JsonValue{std::string{Stock::kCars[at].name}}); (void)settings.save(); }
    std::string called = Stock::kCars[at].says;
    const std::size_t comma = called.find(',');
    called = comma != std::string::npos && comma < 26 ? called.substr(0, comma) : std::string{Stock::kCars[at].name};
    for (char& letter : called) { letter = static_cast<char>(std::toupper(static_cast<unsigned char>(letter))); }
    if (Entity* line = world().find("RideCar")) { if (Text* text = line->get<Text>()) { text->text = "   CAR:  " + called; } }
}

void Menu::chooseRideCrowd(const char* which)
{
    // Nobody, few, as many as the story has, or a crowd: of cars, of people on foot, of the police and of the mob.
    struct Crowd { const char* line; const char* key; const char* label; int usual; };
    constexpr Crowd kCrowds[] = {{"RideCars", "rideCars", "TRAFFIC", 2}, {"RideWalkers", "rideWalkers", "PEOPLE", 2}, {"RidePolice", "ridePolice", "POLICE", 2}, {"RideMob", "rideMob", "GANGSTERS", 1}};
    constexpr const char* kAmounts[] = {"NONE", "FEW", "USUAL", "MANY"};
    Progress& settings = world().settings();
    for (const Crowd& crowd : kCrowds)
    {
        int amount = std::clamp(static_cast<int>(settings.number(crowd.key, crowd.usual)), 0, 3);
        if (which != nullptr && std::string_view{which} == crowd.line) { amount = (amount + 1) % 4; settings.set(crowd.key, Studio::JsonValue{static_cast<double>(amount)}); (void)settings.save(); }
        if (Entity* line = world().find(crowd.line)) { if (Text* text = line->get<Text>()) { text->text = std::string{"   "} + crowd.label + ":  " + kAmounts[amount]; } }
    }
}

void Menu::chooseRideWeather(bool next)
{
    constexpr const char* kWeathers[] = {"FAIR", "RAIN", "CHANGEABLE"};
    Progress& settings = world().settings();
    int at = std::clamp(settings.integer("rideWeather", 0), 0, 2);
    if (next) { at = (at + 1) % 3; settings.set("rideWeather", Studio::JsonValue{static_cast<double>(at)}); (void)settings.save(); }
    if (Entity* line = world().find("RideWeather")) { if (Text* text = line->get<Text>()) { text->text = std::string{"   WEATHER:  "} + kWeathers[at]; } }
}

void Menu::choosePlayer(int step)
{
    // Three who can play on one machine: each has their own saved game and their own chapters. What is saved under
    // "save" is the game of whoever plays now; the others' lie beside it under their numbers.
    constexpr const char* kNames[] = {"ONE", "TWO", "THREE"};
    Progress& settings = world().settings();
    Progress& progress = world().progress();
    int who = std::clamp(static_cast<int>(settings.number("player", 0.0)), 0, 2);
    if (step != 0)
    {
        const std::string mine = "player" + std::to_string(who);
        if (progress.isSaved()) { (void)progress.save(mine); } else { progress.erase(mine); }
        settings.set("chapter." + std::to_string(who), Studio::JsonValue{settings.number("chapter")});
        who = (who + 1) % 3;
        const std::string theirs = "player" + std::to_string(who);
        progress.clear();
        if (progress.isSaved(theirs)) { (void)progress.load(theirs); (void)progress.save(); } else { progress.erase(); }
        settings.set("chapter", Studio::JsonValue{settings.number("chapter." + std::to_string(who), 0.0)});
        settings.set("player", Studio::JsonValue{static_cast<double>(who)});
        (void)settings.save();
        // The menu as that one finds it: what they can go on with, and the chapters they have reached.
        loading_.leave(world(), "Scenes/Menu.cnascene", 0.2f);
    }
    if (Entity* line = world().find("Who")) { if (Text* text = line->get<Text>()) { text->text = std::string{"   PLAYER:  "} + kNames[who]; } }
}

void Menu::choosePicture(const char* which)
{
    // Three levels, as such games have them: each is a draw distance, how far shadows are thrown, how many lamps light
    // one surface by night, and how large the scene is drawn before it is stretched over the screen: at 0 as large as
    // the graphics card draws in time, which a page cannot find out.
    struct Level { const char* name; double view, shadows, lamps, scale; };
    constexpr Level kLevels[] = {{"LOW", 0.25, 0.0, 1.0, kInPage ? 0.6 : 0.0}, {"MEDIUM", 0.5, 1.0, 2.0, kInPage ? 0.8 : 0.0}, {"HIGH", 1.0, 2.0, 3.0, kInPage ? 1.0 : 0.0}};
    constexpr const char* kShadows[] = {"NONE", "NEAR", "FAR"};
    constexpr double kScales[] = {kInPage ? 0.5 : 0.0, 0.5, 0.6, 0.8, 1.0};
    Progress& settings = world().settings();
    const auto number = [&settings](const char* key, double otherwise) { return settings.number(key, otherwise); };
    const std::string_view asked = which != nullptr ? which : "";
    if (asked == "Detail")
    {
        const int next = (std::clamp(static_cast<int>(number("detail", 1.0)), 0, 2) + 1) % 3;
        settings.set("detail", Studio::JsonValue{static_cast<double>(next)});
        settings.set("view", Studio::JsonValue{kLevels[next].view});
        settings.set("shadows", Studio::JsonValue{kLevels[next].shadows});
        settings.set("lamps", Studio::JsonValue{kLevels[next].lamps});
        settings.set("renderScale", Studio::JsonValue{kLevels[next].scale});
        settings.set("reflections", Studio::JsonValue{next == 0 ? 0.0 : 1.0});
        if (Entity* entity = world().find("View")) { if (UiSlider* slider = entity->get<UiSlider>()) { slider->value = static_cast<float>(kLevels[next].view); } }
    }
    else if (asked == "Shadows") { settings.set("shadows", Studio::JsonValue{static_cast<double>((std::clamp(static_cast<int>(number("shadows", 1.0)), 0, 2) + 1) % 3)}); }
    else if (asked == "LampsEach") { settings.set("lamps", Studio::JsonValue{static_cast<double>(std::clamp(static_cast<int>(number("lamps", 2.0)), 1, 3) % 3 + 1)}); }
    else if (asked == "Scale")
    {
        std::size_t at = 0;
        for (std::size_t k = kInPage ? 1 : 0; k < std::size(kScales); ++k) { if (std::fabs(kScales[k] - number("renderScale", 0.8)) < 0.05) { at = k; } }
        settings.set("renderScale", Studio::JsonValue{kScales[(at + 1) % std::size(kScales)]});
    }
    // Whoever has never chosen gets the middle of everything: the host draws the scene at full size unless it is told otherwise.
    if (!settings.has("renderScale")) { settings.set("renderScale", Studio::JsonValue{kLevels[1].scale}); }
    if (!asked.empty() || !settings.has("detail")) { if (!settings.has("detail")) { settings.set("detail", Studio::JsonValue{1.0}); } (void)settings.save(); }
    const auto write = [this](const char* name, const std::string& words) { if (Entity* line = world().find(name)) { if (Text* text = line->get<Text>()) { text->text = words; } } };
    write("Detail", std::string{"Graphics:  "} + kLevels[std::clamp(static_cast<int>(number("detail", 1.0)), 0, 2)].name);
    write("Shadows", std::string{"Shadows:  "} + kShadows[std::clamp(static_cast<int>(number("shadows", 1.0)), 0, 2)]);
    write("LampsEach", "Lamps a surface:  " + std::to_string(std::clamp(static_cast<int>(number("lamps", 2.0)), 1, 3)));
    const std::string& by = world().drawnBy();
    const bool slow = by.find("llvmpipe") != std::string::npos || by.find("softpipe") != std::string::npos || by.find("SOFTWARE") != std::string::npos;
    write("Drawn By", by.empty() ? std::string{} : slow ? "Drawn on the processor, by no graphics card: " + by : "Drawn by " + by);
    const double scale = number("renderScale", 0.8);
    write("Scale", scale > 0.0 ? "Picture:  " + std::to_string(static_cast<int>(std::lround(scale * 100.0))) + " %" : std::string{"Picture:  AUTO"});
}

void Menu::showKeys()
{
    pad_ = input().byGamepad();
    for (std::size_t i = 0; i < std::size(kBinds); ++i)
    {
        Entity* line = world().find(std::string{"Bind "} + kBinds[i].action);
        Text* text = line != nullptr ? line->get<Text>() : nullptr;
        if (text == nullptr) { continue; }
        const std::vector<std::string> keys = input().keysOf(kBinds[i].action);
        // Those of what the player holds: the gamepad's or the others.
        std::string all = input().byGamepad() && std::string_view{kBinds[i].action}.starts_with("Move") ? "Left stick" : "";
        for (const std::string& key : keys) { if (ofGamepad(key) == input().byGamepad()) { all += (all.empty() ? "" : ", ") + keyName(key); } }
        text->text = std::string{"  "} + kBinds[i].label + ":   " + (static_cast<int>(i) == asking_ ? "press a key..." : all.empty() ? "-" : all);
    }
}

void Menu::showCar(int index)
{
    const int count = static_cast<int>(std::size(Stock::kCars));
    car_ = ((index % count) + count) % count;
    const Stock::CarModel& model = Stock::kCars[car_];
    if (Entity* old = world().find(shown_)) { world().destroy(*old); }
    Entity* stage = world().find("Stage");
    Entity* made = stage != nullptr ? world().instantiate(AssetRef{Uuid::parse(model.prefabs[0])}, stage) : nullptr;
    if (made != nullptr)
    {
        // Something to look at: it does not roll away.
        made->transform().position = {0.0f, 0.02f, 0.0f};
        for (const std::unique_ptr<Component>& component : made->components())
        {
            if (dynamic_cast<RigidBody*>(component.get()) != nullptr || dynamic_cast<Vehicle*>(component.get()) != nullptr || dynamic_cast<Collider*>(component.get()) != nullptr) { component->setEnabled(false); }
        }
        shown_ = made->handle();
    }
    const bool driven = world().settings().flag(std::string{"driven."} + model.name) || car_ == 0;
    if (Entity* name = world().find("CarName")) { if (Text* text = name->get<Text>()) { text->text = model.name; } }
    if (Entity* says = world().find("CarSays")) { if (Text* text = says->get<Text>()) { text->text = driven ? std::string{model.says} + "\nTop speed: " + std::to_string(static_cast<int>(model.topSpeed * 2.237f)) + " miles an hour." : "You have not driven this one yet."; } }
}

void Menu::onStart()
{
    beginLow(world().settings());
    if (kInPage) { if (Entity* quit = world().find("Quit")) { quit->setEnabled(false); } }  // One leaves a page by closing it.
    input().holdPointer(false);
    world().setTimeScale(1.0f);
    Progress& progress = world().progress();
    const bool saved = progress.isSaved();
    if (saved) { (void)progress.load(); }
    if (Entity* go = world().find("Continue")) { go->setEnabled(saved); }
    // The chapters one has come to; the first is always there.
    const int reached = static_cast<int>(world().settings().number("chapter", 0.0));
    for (const Chapter& chapter : kChapters)
    {
        if (Entity* button = world().find(chapter.button)) { if (UiButton* one = button->get<UiButton>()) { one->interactable = chapter.number <= std::max(reached, static_cast<int>(progress.number("chapter"))); } }
    }
    for (const char* name : {"Sound", "Music", "Voices", "Cars", "Look", "View"})
    {
        const std::string key = std::string{name} == "Sound" ? "volume" : std::string{name} == "Look" ? "look" : std::string{name} == "View" ? "view" : std::string{"volume."} + name;
        if (Entity* entity = world().find(name)) { if (UiSlider* slider = entity->get<UiSlider>()) { slider->value = static_cast<float>(world().settings().number(key, std::string{name} == "Look" ? 0.4 : std::string{name} == "View" ? 0.5 : 0.8)); } }
    }
    choosePicture(nullptr);  // And whoever has never chosen a level for the picture has the middle one from now on.
    if (Entity* entity = world().find("Invert")) { if (UiToggle* toggle = entity->get<UiToggle>()) { toggle->on = world().settings().flag("invertY"); } }
    if (Entity* entity = world().find("Fullscreen")) { if (UiToggle* toggle = entity->get<UiToggle>()) { toggle->on = world().settings().flag("fullscreen"); } }
    if (Entity* entity = world().find("Metric")) { if (UiToggle* toggle = entity->get<UiToggle>()) { toggle->on = world().settings().flag("kmh"); } }
    if (Entity* entity = world().find("Fps")) { if (UiToggle* toggle = entity->get<UiToggle>()) { toggle->on = world().settings().flag("fps"); } }
    if (Entity* entity = world().find("Subtitles")) { if (UiToggle* toggle = entity->get<UiToggle>()) { toggle->on = !world().settings().flag("subtitlesOff"); } }
    if (Entity* entity = world().find("Rumble")) { if (UiToggle* toggle = entity->get<UiToggle>()) { toggle->on = !world().settings().flag("rumbleOff"); } }
    open("Main");
}

void Menu::onUpdate(float elapsed)
{
    loading_.update(world());
    // The car of the album turns, to be seen from all sides.
    turn_ += world().realElapsed() * 0.5f;
    if (Entity* car = world().find(shown_)) { car->transform().rotation = axisAngle({0.0f, 1.0f, 0.0f}, turn_); }
    // A key for something: the one that goes down next, from the frame after the line was chosen.
    if (asking_ >= 0)
    {
        if (asked_) { asked_ = false; return; }
        const std::string key = input().pressedKey();
        if (key.empty()) { return; }
        if (key != "Escape" && key != "PadStart")
        {
            // A key takes the place of the keys, and leaves the gamepad's buttons as they are; and the other way round.
            std::vector<std::string> keys{key};
            for (const std::string& old : input().keysOf(kBinds[asking_].action)) { if (ofGamepad(old) != ofGamepad(key)) { keys.push_back(old); } }
            (void)world().rebind(kBinds[asking_].action, std::move(keys));
            (void)world().settings().save();
        }
        input().swallow(key);
        asking_ = -1;
        showKeys();
        return;
    }
    if (page_ == "Controls" && pad_ != input().byGamepad()) { showKeys(); }
    if (page_ != "Main" && (input().wasPressed("Pause") || input().wasPressed("Cancel"))) { open(page_ == "Controls" || page_ == "Audio" || page_ == "Video" || page_ == "Game" ? "Options" : "Main"); }
    (void)elapsed;
}

void Menu::onUi(const UiEvent& event)
{
    const std::string& name = event.element.name();
    Progress& progress = world().progress();
    Progress& settings = world().settings();
    if (event.kind == UiEvent::Kind::Changed)
    {
        if (const UiToggle* toggle = event.element.get<UiToggle>(); toggle != nullptr && (name == "Metric" || name == "Subtitles" || name == "Rumble" || name == "Fps" || name == "Invert"))
        {
            settings.set(name == "Metric" ? "kmh" : name == "Fps" ? "fps" : name == "Invert" ? "invertY" : name == "Rumble" ? "rumbleOff" : "subtitlesOff", Studio::JsonValue{name == "Subtitles" || name == "Rumble" ? !toggle->on : toggle->on});
            (void)settings.save();
            return;
        }
        if (const UiToggle* toggle = event.element.get<UiToggle>(); toggle != nullptr && name == "Fullscreen")
        {
            settings.set("fullscreen", Studio::JsonValue{toggle->on});
            (void)settings.save();
            return;
        }
        const UiSlider* slider = event.element.get<UiSlider>();
        if (slider == nullptr) { return; }
        const std::string key = name == "Sound" ? "volume" : name == "Look" ? "look" : name == "View" ? "view" : "volume." + name;
        settings.set(key, Studio::JsonValue{static_cast<double>(slider->value)});
        (void)settings.save();
        return;
    }
    if (event.kind != UiEvent::Kind::Clicked) { return; }
    const auto begin = [&](const std::string& scene) {
        const double chapter = std::max(progress.number("chapter"), settings.number("chapter"));
        progress.clear();
        progress.set("chapter", Studio::JsonValue{chapter});
        progress.set("scene", Studio::JsonValue{scene});
        loading_.leave(world(), scene, 0.6f);
    };
    if (name == "New") { begin("Scenes/Tale1.cnascene"); }
    else if (name == "Continue") { loading_.leave(world(), progress.text("scene", "Scenes/Tale1.cnascene"), 0.6f); }
    else if (name == "Load") { open("Chapters"); }
    else if (name == "Rides") { open("Rides"); }
    else if (name == "Ride") { begin("Scenes/FreeRide.cnascene"); }
    else if (name == "RideNight") { begin("Scenes/FreeRideNight.cnascene"); }
    else if (name == "RideCountry") { begin("Scenes/Country.cnascene"); }
    else if (name == "RideExtreme") { begin("Scenes/FreeRideExtreme.cnascene"); }
    else if (name == "Intro") { loading_.leave(world(), "Scenes/Intro.cnascene", 0.6f); }
    else if (name == "Who") { choosePlayer(1); }
    else if (name == "RideCar") { chooseRideCar(1); }
    else if (name == "RideWeather") { chooseRideWeather(true); }
    else if (name == "RideCars" || name == "RideWalkers" || name == "RidePolice" || name == "RideMob") { chooseRideCrowd(name.c_str()); }
    else if (name == "Tutor") { begin("Scenes/Tutorial.cnascene"); }
    else if (name == "Cars") { open("Album"); }
    else if (name == "Settings") { open("Options"); }
    else if (name == "Makers") { open("Credits"); }
    else if (name == "Detail" || name == "Shadows" || name == "LampsEach" || name == "Scale") { choosePicture(name.c_str()); }
    else if (name == "OptControls") { open("Controls"); }
    else if (name == "OptAudio") { open("Audio"); }
    else if (name == "OptVideo") { open("Video"); }
    else if (name == "OptGame") { open("Game"); }
    else if (name == "BackControls" || name == "BackAudio" || name == "BackVideo" || name == "BackGame") { open("Options"); }
    else if (name == "DefaultKeys")
    {
        // What was chosen is forgotten, and the scene begins again with the keys the game came with.
        for (const Bind& bind : kBinds) { (void)world().rebind(bind.action, {}); }
        (void)settings.save();
        loading_.leave(world(), "Scenes/Menu.cnascene", 0.2f);
    }
    else if (name.rfind("Bind ", 0) == 0)
    {
        for (std::size_t i = 0; i < std::size(kBinds); ++i) { if (name.substr(5) == kBinds[i].action) { asking_ = static_cast<int>(i); asked_ = true; } }
        showKeys();
    }
    else if (name == "Quit" && !kInPage) { world().quit(); }
    else if (name == "NextCar") { showCar(car_ + 1); }
    else if (name == "PreviousCar") { showCar(car_ - 1); }
    else if (name.starts_with("Back")) { open("Main"); }
    else { for (const Chapter& chapter : kChapters) { if (name == chapter.button) { begin(chapter.scene); } } }
}

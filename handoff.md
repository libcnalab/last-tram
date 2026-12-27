# Handoff: the game "Last Tram", and CNA Studio as far as the game needs it

Written 2026-12-24, brought up to date 2026-12-25 in the evening, for whoever continues this work. Read it before touching
anything. Until then it was kept out of git; on 2026-12-25 the owner asked for it to be written, committed and pushed. **This
repository is public**: nothing about the owner, their machine or other work on it belongs in here.

## Where to continue

**The state.** Everything is committed and pushed to `origin/develop`. The last piece of work: what the owner found while playing, below
(2026-12-27). With it `Tools/verify.sh` and `Tools/soak.sh` both ended well. CNA Studio was changed for it, and **the game
needs that Studio**: with an older one a Picture on AUTO is drawn at three tenths of its size. The owner asked for at most three
cores for compiling.

**What was just made, and how it hangs together** (doors that open):

- `Tools/kit/doorways.py`: `Doorway` (where a door is on the plan), `pierce` (cuts the hole into a wall), `passage`, `leaf`,
  `make` (the models `Rooms/<Name>Passage` and `Rooms/<Name>Leaf`), `put` (the entity with its children `Passage`, `Leaf`,
  `DoorSound`). `city.doors` lists the three; `City.hiding` leaves a gap in what hides things, or the passage is not drawn.
- `Tools/door_views.py` takes the pictures at the end of the passages with the game itself (`Textures/Rooms`). Run it when a room is
  furnished anew, then `make.py scenes`.
- `Player::goingIn`, `leaveDoor`, `lightRoom`, `Door::open`, the dark `HudDark` in `Tools/kit/ui.py`. `FollowCamera` jumps with whoever is
  put more than 8 m away in one picture. Trials `dooropen`, `roomin`, `roomout`.
- A fourth room: a function in `Tools/kit/rooms.py`, its name in `rooms.make()`, a `Doorway` in `city.doors` and its name in `Tools/door_views.py`.

**Done on 2026-12-27: what the owner found while playing.** How each of it hangs together:

1. **Cars turn more sharply** (and more again, see 9). `'steer': 40.0` and tyres that hold (`'grip'` 2.2 before, 2.1 behind) in `Tools/kit/prefabs.py`: it was the grip that
   ended the circle, not the angle. The Calder on a dry floor: at 40 km/h a radius of 7.4 m (was 13.2), at 60 18.5 m (35.4); wet 9.8
   and 24.3 m. It does not tip over. Trial `bends`, scene `Dev/Pad`.
2. **Brakes bite harder**: `'braking': 14.0`. From 40 km/h it stops in 8.1 m (was 11.7), from 60 in 15.8 (23.8); wet 18.7. Trial `stops`.
3. and 4. **Wine: fullscreen and the mouse were one fault.** Direct3D 9's own fullscreen left the window at its old size while the game reckoned
   with the size it had asked for. On Windows and under Wine Studio's `serveScreen` now makes a window without a frame over the whole
   desktop. `CNA_GAME_SCREEN_STATS=60` prints window, picture, desktop and pointer side by side.
5. **Speed.** In Studio: `ShadowReach.hpp` leaves out of the shadow map what throws no shadow into the picture (a street of the
   town: 18 to 115 things instead of 290 to 340, the pictures the same to the point), `componentAs` remembers which component is what (a
   step of the simulation a fifth cheaper), `PictureSize.hpp` chooses the size of the picture when `renderScale` is 0: here "Picture: AUTO",
   which is the default and what each Graphics level sets. It goes back where a smaller picture did not help. **Not measured
   on a real card**; whoever saved a Picture of 100 % keeps it until they choose AUTO. What is left of a step: `Physics::Impl::sync` costs
   as much as Jolt itself.
6. **The police come from somewhere.** `Traffic::drive`: at most 1 to 3 patrol cars, none enters the street nearer than 120 m, and while one is
   wanted only those that were called: the first after 14 s where they shoot, after 24 s for an arrest, the next ones 20 s apart.
   `Game::law` sends as many as the matter is worth, the nearest first. Two faults came to light: a car that was told whom to chase kept the
   way it had made up before (`Car::chase` plans anew), and two officers who got out stood in one place and never saw
   anybody (`Car::unseat` looks for a free one, `Person::fight` goes round what is in the way). Trials `called` and `came`.
7. **The board under a car that blows up** was its blurred shade, painted black with the rest: it is off until the wreck lies still (`Car::explode`).

8. **The game was heard before it was seen**: the first picture waits some seconds for models and pictures. Studio's `GameHost` plays the
   sounds of a scene only once a picture of it has been drawn (`seen_`), at the start and after each change of scene; music that both
   scenes have plays on. Tried with SDL's `disk` audio driver: the first sound 0.1 to 0.2 s after the first picture.

9. **Cars turn more sharply still** (asked again the same day): `'steer': 46.0`, `'grip'` 2.8 before and 2.7 behind. The Calder on a
   dry floor: at 40 km/h a radius of 6.2 m, at 60 15.1 m; wet 7.9 and 20.8 m; it stops from 40 in 7.2 m and from 60 in 14.0. It does
   not tip over. `Dev/Pad` and the trials `bends` and `stops` hold it there.
   With it one who chases turned round nearer to what was parked in his way and then backed off towards the kerb: he backs to the side
   on which he meant to pass (`Car::steer`, `evadeTo_`). The trials `gunmen` and `came` were given more time: both come a little later.
10. **Who drives into the water drowns.** `Roads::isUnderWater` tells by the height alone (below `City::kWater`, not in the tunnel, not
    in a room): no road and no floor in the open lies that low. `Car::sink` holds the car back, lets it sink, throws water up and is heard
    (`splash.wav`); with the water over its seats (0.8 m) the car is done for, no door opens, and a second and a half later all in it are
    dead and whoever plays reads "The water closed over the car, and over you." In a free ride too. On foot one wades to 1.4 m, and deeper
    it is as it was: the end in a chapter, fished out in a free ride, now where one last stood dry, and of the lake as well. The camera stays
    above the water. Trials `lake` (off the bank of Loon Lake) and `merrow` (into the river from above), scenes `Dev/Lake` and `Dev/Merrow`.
11. **On the page the mouse turned the view slowly**: Studio's fault, mended there (the way of the mouse was told in points of the game's
    window, of which a large page has fewer). Tried without a window on pages 480, 1280 and 1920 wide: 300 of the page's points come to
    270 to 285 in the game on all three. If it is still slow for somebody, *Options*, *Look* is the setting.
    Seen once while trying it: a click that is over before the browser has given the mouse away asks for it a second time, and the
    console says "Pointer lock pending". The game goes on; the page of the engine could keep quiet about it.

12. **On a Windows in VirtualBox the game was heard and not seen.** Its Direct3D 9 driver refuses the textures of CNA 0.3.0, and
    Studio went on with the renderer SOFTWARE, which opens no window. Mended in Studio, in two steps. Studio builds CNA with
    CNA's own later fix for those textures, as a patch (`cmake/patches/cna` there, the owner said yes to it): with it **Direct3D 9
    draws the game right in that Windows 10**, the free ride too, at about four pictures a second in that machine, after a minute
    or two of loading. And where Direct3D 9 fails for another reason, a game for Windows has OpenGL 3.3 as well and starts anew
    with it; where nothing draws, a window says why. That machine's OpenGL driver draws every lit surface far too bright, so
    OpenGL is no cure there. Not tried on a real graphics card in Windows.

13. **Release 0.1.0** (2026-12-27, the owner asked for it): the tag `v0.1.0` on `6d62735`, a pre-release on GitHub with
    `LastTram-0.1.0-linux-x86_64.tar.xz` and `LastTram-0.1.0-windows-x64.zip`, which are the two archives of `Tools/package.sh linux
    windows` under names with the number in them. Before it: both archives unpacked and started (Linux by Mesa's software renderer,
    Windows in Wine, the same menu in both), `Tools/verify.sh`, `Tools/soak.sh`. The notes of the release say how far it was tried and
    give the SHA-256 of both. The game itself does not say its number anywhere yet. For the next one: the same steps, the next number.

`Tools/soak.sh` runs its three rides at the same time now (a minute), `Tools/verify.sh` takes two to three.

**What is next after that.** The standing goal is to go on improving the game, compared with Mafia 1 in look and logic, towards what is
published on Steam. In the order in which it seems worth doing:

1. New packages (`Tools/package.sh linux windows web`): those in `dist` are of the commit before the doors. Then look at the doors
   in the browser and in Wine, where they have not been tried.
2. Real depth behind shop windows, now that `doorways.pierce` can cut fronts; more rooms one goes into.
3. Whoever falls into the river is fished out: let him swim. Boats one can board.
4. The layout: bend the island as the east is bent, or a square where streets meet at a slant; rows of houses of different depth.
5. Rear doors and bonnets; hands that take hold of a driver who is dragged out; standing passengers who fall by weight.
6. The country: more farms, a dam, a halt by the lake, freight to rob. A gap shows between patches of wheat.
7. Speed: hills as occluders, no animation for people who are hidden, cheaper shadows. On the web: one geometry for all colours of a car.
8. The gunsmith's sign hangs over the upper edge of his door. Hats stay on indoors. Skins have no relief. Haze shows steps at dusk from a height.
9. For a release: an installer for Windows, a build against an older glibc for Steam's Linux runtime, and new pictures in
   `docs/pictures` (setts, yards, warehouses, umbrellas and the country have changed since they were taken).

**What only the owner can say or do** (none of it blocks the work):

- Studio is public since 2026-12-25: <https://github.com/libcna/cna-studio> (`develop`, and the old 1.0 on `archive/studio-1.0.0`). Its later
  commits are pushed as they come, as the game's are: the owner said so on 2026-12-27.
- How many frames a second the game makes on their desktop now; whether a real gamepad works.
- How it sounds: horn, tunes of the wards, whistle, steam, crossing bell, rain, thunder, animals, breaking fences, the voices, the doors.
- Whether "country with grass where a street should be, near the police station" was ever seen again.
- `README.md` says MIT, but there is no LICENSE file.
- For the CNA project (read-only here): `cnaIblAmbient` samples its table with wrapping; pictures and vertex buffers are held twice with
  `SetContextRecoveryEnabled(false)`; its DIRECTX9 shaders are built without `CNA_D3D9_IBL`; A8B8G8R8 textures on Direct3D 9.

**Never tried by anybody**: play by hand from beginning to end, sound by ear, a real gamepad, Windows and the web page on a real
graphics card. Whatever this file or `docs/STATUS.md` calls tried was tried by scripts and looked at on single pictures.

## What the work is

The owner's goal (set 2026-12-23, in Czech): an original 3D gangster game that looks and is built like *Mafia: The
City of Lost Heaven* (2002): 1930s USA, a city, countryside, a streetcar, an elevated railway, gangsters, police,
cutscenes, the same structure of menu and game, but with its own name, graphics and story; and CNA Studio extended as
the game needs. On 2026-12-24 the owner asked, message after message while trying the game, for it to come closer to
Mafia 1 in particular things; the list is below, with what answered each.

Nothing of Mafia's names, story, characters, music or data may be used. Function may be imitated.

- **The game**: this repository, remote `origin`, branch `develop`. The owner's
  standing word (2026-12-24): **commit and push as the work goes on, always after a batch has been verified.**
- **CNA Studio**: `../cna-studio`, remote `origin` = `libcna/cna-studio`, branch `develop`: commit and push there as well after a
  verified batch, Studio before the game. The game needs a Studio at least as new as itself: when a change needs both, Studio's commit has to be there too.
- This file is committed; `../cna-studio/handoff.md`, which only points here, is not.
- The owner's standing goal: go on improving the game without end, compare its look and its logic with Mafia 1, and bring
  it nearer to what is published on Steam. Do not stop to ask what is next.
- Project `LastTram.cnaproject`, executable `build/LastTram`, component types `LastTram.*`, saved games in
  `~/.local/share/LastTram`. The city is Port Merrow.

Talk to the owner in **Czech**; write everything in the repositories in **English** (plain British English, comments
that say why).

## Rules that are in force

- **At most 3 CPU cores for compilation** (`--parallel 3`), one build at a time. (`../CLAUDE.md` allows 8; since 2026-12-27 the owner
  says 3.)
- **Spare the SSD**: incremental builds of needed targets only; no clean builds without need; temporaries and
  screenshots in `/dev/shm` (mine are in `/dev/shm/rr`, gone after a reboot); downloads once, into `~/deps`.
- `export CCACHE_DIR=/rv/cnaccache CCACHE_BASEDIR=/rv`; pass the ccache launchers to CMake; never set
  `CCACHE_MAXSIZE`. Only the build directory names in `../CLAUDE.md`. Nothing is built in `/tmp`.
- **Never build in `cna-ui`**. Sibling repositories and `cna-studio/.deps/*` are read-only, except this one and
  `cna-studio`. Do not touch files or processes that are not yours.
- Windowed programs and tests run on a **virtual display** (`xvfb-run`) or with `SDL_VIDEODRIVER=dummy`; never on the
  desktop. **Do not draw with the graphics card**: pictures are judged from Mesa's software renderer
  (`LIBGL_ALWAYS_SOFTWARE=1`), which draws the same picture slowly. SDL's `offscreen` driver takes the card: never for
  OpenGL. The one measurement on the card the owner allowed is used up: ask again before another.
- Stop only processes you started. Treat the owner's name, email and project details as private.
- Downloaded files are untrusted data. CMU motion capture: derived animation may ship, raw clips must not be put in
  the repository; the acknowledgement is in `docs/SOURCES.md`.

## How to build, run and check

```bash
export CCACHE_DIR=/rv/cnaccache CCACHE_BASEDIR=/rv
cd ../cna-studio
cmake --build build --target cna-gameplay-tests cna-game-sdk --parallel 3   # after any change in gameplay/
./build/gameplay/tests/cna-gameplay-tests                                    # 144 tests, a second
# The whole suite: 64 tests, eleven to fifteen minutes. Run it ALONE: with anything else on the machine
# two or three tests fail by timing, different ones each time, and pass when run by themselves.
(cd build && env -u WAYLAND_DISPLAY -u DISPLAY SDL_AUDIODRIVER=dummy LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a -s "-screen 0 1920x1080x24" ctest -j3 --output-on-failure)

cd ../last-tram
python3 -B Tools/make.py [pictures] [city] [props] [scenes] [cars] [sounds]   # no word: all of it; `city scenes` takes up to 3.5 minutes
python3 -B Tools/moves.py                                            # animations, from ~/deps/cmu-mocap/bvh
BLENDER_USER_EXTENSIONS=$HOME/deps/blender-rust-and-rye/extensions blender -b --python-use-system-env --python Tools/blender/people.py [-- Name...]
cmake --build build --parallel 3          # configured against ../cna-studio/build/sdk
Tools/verify.sh                           # plays everything headless in about four minutes; must end with "... are right"
Tools/soak.sh                             # three rides with keys at random, two to four minutes
build/LastTram --project=LastTram.cnaproject
```

`make.py cars` writes cars, prefabs, the country, `Source/City.hpp`, `Source/Country.hpp` and **all scenes**, the
town's too. `make.py pictures` writes textures, signs (one atlas: a new board changes where all of them lie, so run
`city` or `cars` after it), the rail cars and the plan of the town. A file that would come out unchanged is not
rewritten. A new `.cpp` in `Source` needs `cmake -S . -B build` once: the sources are globbed.

After a change in `gameplay/` the game needs the SDK reinstalled (`cna-game-sdk`) and then its own build.

Useful options of the game: `--scene= --frames= --lockstep --headless --input-script= --save-directory=
--dump-world= --screenshot= --size=`. A key script is lines of `FRAME +Key` / `FRAME -Key`. The Use key is **U** (or
the right mouse button), not E: E jumps.

Pictures: these two scripts live in `/dev/shm/rr` and are gone after a reboot. `shot.sh NAME SCENE FRAMES [KEYS] [SIZE]` runs the
game on a virtual screen with the software renderer and writes `NAME.png`; `look.sh NAME X Y Z TX TY TZ [hour] [fov]`
photographs the world from a point towards another (hours: day, overcast, dusk, night). **Look at a picture of whatever was
changed**: most faults of this game were found that way and by no trial.

```bash
#!/usr/bin/env bash
# shot.sh, with `root` set to this repository
set -euo pipefail
name="$1"; scene="$2"; frames="$3"; keys="${4:-}"; size="${5:-1280x720}"; to=/dev/shm/rr; printf '%s\n' "$keys" > "$to/$name.keys"
env -u WAYLAND_DISPLAY -u DISPLAY LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy SDL_VIDEODRIVER=x11 timeout 300 xvfb-run -a -s "-screen 0 1920x1080x24" \
  "$root/build/LastTram" "--project=$root/LastTram.cnaproject" "--scene=$scene" --lockstep "--frames=$frames" "--size=$size" \
  "--input-script=$to/$name.keys" "--save-directory=$to/$name-save" "--screenshot=$to/$name.png" > "$to/$name.log" 2>&1 || tail -5 "$to/$name.log"
```

```bash
#!/usr/bin/env bash
# look.sh, with `root` set to this repository
set -euo pipefail
name="$1"; shift
read yaw pitch < <(python3 -c "
import math, sys
x, y, z, tx, ty, tz = map(float, sys.argv[1:7]); dx, dy, dz = tx - x, ty - y, tz - z
print(math.degrees(math.atan2(-dx, -dz)), math.degrees(math.atan2(dy, math.hypot(dx, dz))))" "$@")
(cd "$root" && python3 -B Tools/look.py "$1" "$2" "$3" "$yaw" "$pitch" "${7:-day}" ${8:-})
/dev/shm/rr/shot.sh "$name" Scenes/Dev/Look.cnascene 6 '' "${SIZE:-960x540}"
```

An input script knows these lines: `FRAME +Key`, `FRAME -Key`, `FRAME @X,Y` (the pointer), `FRAME ~X,Y` (moved by), `FRAME =TEXT`, `FRAME %AXIS,VALUE`.

## The game as it stands

`docs/STATUS.md` is the honest list of what exists, what does not and what was never tried; keep it true.
`README.md` has the keys, the cheats and a gallery; `docs/pictures/` holds the pictures.

- **World**: Port Merrow, 19 x 6 blocks: the old town in the west (7 columns, where the story is told), the River
  Merrow, the Island (3 columns: the Exchange, St. Bride's Hospital, Voss's garage with the gunsmith behind it), the
  East Channel, and Ashgrove and the Works in the east (7 columns). Three bridges over each water, each rising 2.8 m to
  its middle; Market Street goes under the Merrow in a tunnel. A streetcar loop and an elevated railway in the west.
  North of the town, in the same world, 2 km2 of country round Loon Lake: Shore Road, a farm, a filling station, the
  village of Loon Corners, a sawmill, a flying club, a boat house, a lighthouse. Every play scene includes
  `Scenes/City.cnascene` and `Scenes/Land.cnascene`.
- **Story**: seven chapters, the bar scenes before chapters 3 to 7, interludes of 1938, a tutorial of seven lessons,
  free rides. All dialogue of the story is voiced by piper-tts and subtitled.
- **Play**: on foot, 19 cars with petrol in them, traffic, pedestrians one can speak to, the town's gangsters, police
  with three degrees and arrests, services that cost money, boats, two maps, options in four pages, cheats.

### Where things are

- `Tools/kit/city.py`: the town. `LAYOUT` (rows of block kinds; `V` is water, `O` the hospital, `G` the garage),
  `RIVERS`, `BRIDGES` (per river), `TUNNEL`, `EXITS`, `PUMPS`, `link(i, j)` (what leads east from a crossing),
  `lands()`, `hump()`. `channel()` makes a river with its bridges, `tunnel()` the tunnel, `pumps()`, `hospital()`,
  `garage()` the new places. `self.slab()` records a collision face that is not a box (bridge decks, the tunnel, the
  track of the elevated); `self.service()` a place where money buys something.
  **Mission coordinates are absolute**: the western seven columns must keep their place.
- `Tools/kit/country.py`: the land. `site(name, where, build)` puts something on level ground beside Shore Road (its
  own +z looks at the road); `PADS` says where the ground is levelled and how far; `within()` turns a place of a site
  into the world's measure; `self.services`, `self.folk`, `self.lights` go into `Scenes/Land.cnascene`
  (`play.land_scene`). The river has two arms (`river_path`, `arm_path`).
- `Tools/kit/boats.py`: the tug, the barge, the steamer, and their rounds (`rounds()`, exported as `City::kBoat*`).
- `Tools/kit/play.py`, `chapters.py` (chapters, bars, tales, the tutorial, and `trials()`: one scene for each rule
  that `verify.sh` checks), `story.py`, `rooms.py`, `cars.py` (`MODELS`), `rail.py`, `maps.py`, `ui.py` (HUD and
  menu), `music.py`, `sounds.py`, `prefabs.py`, `export.py` (the generated headers).
- `Source/`: `Game` (HUD, law, arrests, map, cheats, services and prices, explosions, what people say, the story's
  own Sequence lines), `Player`, `Person`, `Car`, `Traffic`, `Rail`, `Roads`, `Boat`, `Service`, `FollowCamera`,
  `Menu`. `City.hpp`, `Country.hpp`, `Moves.hpp` are generated.

## What was done on 2026-12-24, after the commit

Each line is something the owner asked for that day, and what answers it. All of it is checked by `Tools/verify.sh`
(a scene in `Scenes/Dev` for each rule) and by single pictures; **none of it has been played by hand**.

| Asked | Answer |
|---|---|
| One falls through the track of the elevated | The track has a floor and hand rails in the collision model (`city.elevated`, `self.slab`) |
| Cheat letters open menus | From the second letter of a cheat word on, the key is swallowed (`Game::cheat`) |
| A car that is shot only smokes | It burns two seconds and goes up; the wreck is black (`Car::explode`, `Game::blast`, material `Burnt`) |
| Arrests are missing | Degree two is an arrest: mission failed, or in a free ride $50 and one's guns (`Game::arrested`) |
| Always two officers in a police car; more kinds of police car | Two riders, both get out; `Patrol`, the faster `Pursuit`, and the county's `Trooper` on Shore Road |
| A hospital, a mechanic, a gun shop, filling stations, a fuel gauge | `Service` places and `Game::offer/buy`; `Car::fuel`, the bar under the dial |
| Money for fast driving in a free ride | `Game::onUpdate`, `earn()` |
| A larger town, a map more like Mafia's, a tunnel under the river, a ship on the river | 19 columns, the Island, the tunnel, tugs and a steamer; the plan redrawn with signs for the services |
| A more complex countryside | Five new places on Shore Road, people at them, a second arm of the river |
| Free ride with more options: density of people, cars, police | The Rides page: traffic, people, police, gangsters, each none/few/usual/many |
| Gangsters in the town who come after one when shot at | Faction `Mob`, `Traffic::gang`, `Game::rouse` |
| Police and gangsters in cars on the map | Blue and red marks on the unfolded map; and, as the original has it, a radar at the wheel (`Game::show`, `HudRadar`) |
| A shop for guns and ammunition | Harlow the gunsmith: three windows (`pistol`, `shotgun`, `tommy`) |
| Work on the engine sound | Two voices for each engine, idle and under load, crossed by the foot; a starter (`sounds.engine`, `Car::onUpdate`) |
| Options closer to Mafia 1 | Controls, Audio, Video, Game; mouse inversion; how far one sees |
| A much more advanced tutorial | Seven lessons |
| Shooting from the streetcar, the elevated and a car | `Player::arms(seated)`, `Person::fire` goes through one's own vehicle |
| Talking to people (the owner thinks: double right click) | The Use key before somebody: Emil says a word, they answer; voiced by piper and written (`Game::chat`, `voices.chatter`, `Talk::` in `City.hpp`) |
| (Mafia's free ride pays for taxi driving) | A cab is hailed, the fare is taken where they say and pays by the distance (`Game::taxi`) |
| The wreck is black after the explosion | Material `Burnt` on the car and its wheels |
| Taking the gun and rounds of a dead officer or gangster | `Person::leaves/strip`, the Use key over the body |
| Screenshots in the README | A gallery of fourteen; see below for which are new |

In the evening the owner chose what to go on with: rooms, dents, and life in the country.

| Asked | Answer |
|---|---|
| More interiors | Three rooms under their houses (`rooms.Room`, `hospital`, `gunsmith`, `workshop`; `city.doors`; `make.city_scene`), and a `Door` that leads in and out (`Service.hpp`, `Player::use`). The doctor and the guns are sold inside now |
| Cars that dent | Four forms of every car body as morph targets (`cars.dents`, `Shape.shapes`), given by the side and strength of a knock (`Car::dent`); the car's prefab has a `ModelAnimation` for it |
| Life in the country | Traffic on the roads between the town and Shore Road (`Country::kWays`, `Traffic::roam`, `Car::joinTown`); people who pace at the village, the sawmill and the flying club (`Mind::Pace`, `Person::paceTo`) |

## What was added to CNA Studio

Before today, uncommitted, with tests, described in `CHANGELOG.md` and `docs/ADR-004-LARGE-WORLDS.md`: frustum
culling, instancing, draw distance and far models, shadow distance, several lamps a surface, glow,
`Light.drawDistance`; `CNA.SceneInclude`; `CNA.Sequence` and `CNA.Trigger`; `ModelAnimation.movesFrom`;
`ModelCollider.model`; a census for `World::each`; fullscreen with F11; a copied project builds where it is;
`Transform::within`; UI pictures that turn with their entity.

Today:

- **A `Vehicle` whose driver changes gears** (`manual`, `shift`, `clutch`; `Physics::steer`), with
  `AVehicleWhoseDriverChangesGearsGoesAsTheGearSays` in `PhysicsTests`. The three are not described fields: a scene
  does not hold them, so no template scene changes.
- **`doubleSided` of glTF is read and drawn** (`MeshMaterial::doubleSided`, `MaterialDocument::doubleSided` with
  **Double Sided** in the Inspector, `SceneRenderer`). Tests: `ModelImportTests`, `StudioMaterialEditorTests`,
  `PictureTests` on both renderers. The game's generator no longer writes such faces twice.
- **Every mesh is wound the other way round on upload**, and materials say `FrontFace::CounterClockwise`
  (`SceneRenderer::prepare`, `newMaterial`, `surfaceOf`). Which side is culled is as before. The reason: CNA's PBR
  effect turns the normal of what it takes for a back face, and it takes glTF's winding for granted; with XNA's winding
  the front of a two-sided surface was lit as a back. `PictureTests` asserts that both sides are lit as a front.

Known and **not** fixed in Studio:

- Models and textures load in the frame that first needs them; there is no loading screen.
- The runtime scans every body-less collider each physics step; the game joins its colliders into a few models.
- No editor tools for roads or terrain: the town and country are written by programs.

Bugs of the runtime found through the game earlier, worth remembering because they looked like faults of the game:
a body with colliders on child entities was rebuilt every few steps far from the origin (cars braked by themselves;
fixed with `Transform::within`); a skipped `Sequence` line left `fade in` half done; UI images ignored rotation.

## Speed (2026-12-24, late): 7 frames a second on a laptop

The owner saw 7 FPS in a free ride with everything on MANY. It may not be measured on that graphics card (rule: never
draw with it), so what was measured is the software driver, and what was
done is everything that costs less on any machine:

- The street lamps burnt by day: `enable("Lamps", ...)` found a car's child of that name. The town's group is now
  `Street Lamps`. By day 26 lights instead of 1,162.
- Scanned props of Poly Haven (a barrel of 10,820 triangles, crates of 5,000 to 6,500, a tyre, a hanging lamp) were
  seven million triangles of the town between them. They are now made by `Tools/kit/props.py` (a dozen to a few
  hundred triangles each); the scans are no longer in the repository. Only the bench is still a scan.
- People: the far model has 8 % of the faces (about 1,800), is used from 10 m instead of 16, and nobody on foot is
  drawn or kept beyond 90 to 100 m.
- Small props throw no shadow; lamp lights are drawn to 80 m instead of 110.
- Options, Video: Graphics LOW / MEDIUM / HIGH, and by themselves Draw distance, Shadows (none, near 30 m, far),
  Lamps a surface (1 to 3), Picture (50 to 100 %). Settings `detail`, `view`, `shadows`, `lamps`, `renderScale`;
  `Game::onStart` applies them to the scene's environment and the cameras; nothing is drawn beyond the fog's end.
  Whoever never chose has MEDIUM (view 0.5, near shadows, two lamps, 80 %).
- The FPS line now has `drawing` (the processor's part of a picture), `card` (the wait for the card or the screen) and
  the draws and triangles; the Video page names the driver and says when it draws on the processor.

A free ride with everything on MANY, software driver, per picture: before, by day 1,518 to 1,653 draw calls, 720 to
745 thousand triangles, 553 to 782 shadow casters, 1,162 lights; by night 2,367 to 2,523 calls and 1.22 million
triangles. Now on MEDIUM: by day 710 calls, 391 thousand triangles, 183 casters, 26 lights; by night 994 calls and
508 thousand triangles. On LOW: 675 and 636 calls, 376 and 294 thousand triangles, no casters.

**Measured once on a real card**, a laptop's integrated one, at 1920x1200: the owner allowed it for that once, on 2026-12-24, drawn
off the screen. That leave is used up: the rule not to draw with the card stands again. A free ride with everything on
MANY, in real time, standing where it begins, in pictures a second:

| | LOW | MEDIUM | HIGH |
|---|---|---|---|
| by day | 63 | 51 | 41 |
| by night | 78 | 45 | 30 |

Nobody drove, and no compositor was in it. Ask the owner what the FPS line says on the desktop.

What a debugger's samples of the main thread showed (`/dev/shm/rr/gprof.sh`, gone after a reboot: start the game,
attach `gdb -p PID -batch -ex "bt 30"` two hundred times, count): the game is bound by the processor, not the card.
Three things in Studio's runtime took a third of every frame and were mended there: the interface was placed by
walking all eleven thousand entities twice a frame (11 %), physics looked at every entity in every step for a body or
a collider (8 %), and every material was made anew in every frame (13 %). What is left, at MEDIUM by night: 34 % in
the engine's draws (`EasyGLRenderer::DrawIndexedPrimitivesEx`, some 5 microseconds of the processor a draw, hardly
any of it in the driver; that is cna's, read-only here), 20 % finding what is seen (`SceneRenderer::Impl::collect`:
a world matrix and several hash lookups for each of 7,700 models), 12 % the shadow map, 6 % animation, 5 % the game.
So the next gain is fewer draws: a block of the town is some twenty parts by material and each is drawn again for a
lamp by night; or a cheaper draw in the engine.

After that measurement the draws were nearly halved, in the generator (counted with the software driver, as draw
calls do not depend on the card; not measured on the card again):

- `Palette` in `Tools/kit/shapes.py`: the plain materials of a model become one, each a square of three small
  pictures (`Assets/Textures/Palettes/Cars*`). A car's body is 5 parts where it was 14, its far model 2, a wheel 1; to
  the eye nothing changed (the same picture before and after differs by 0.3 of 255).
- `City.finish` and `City.settle` in `Tools/kit/city.py`: the pieces of road and of pavement are one model each
  (`Streets`, `Walks`), and every material of which the whole town has fewer than 10,000 triangles is one mesh for
  the whole town, `Details` (48 parts, 52 thousand triangles, always drawn). A block is 6 parts where it was 17; the
  town is 123 models where it was 363.
- So that a wall as long as a street is still lit by the lamps near the player, Studio's renderer now ranks the
  lamps that reach a surface by how near they are to the eye.

**What that broke, found and mended on 2026-12-25**: with the pavements and the roads of the whole town one mesh each,
only the one to three lamps nearest the eye lit them, and the ground under every other lamp down a street was dark by
night. `City.pools` now lays a picture of lamplight under every street lamp (`City/Pools.glb`, one mesh, one draw,
blended, a child of `Street Lamps`, so it goes out by day); it follows the kerb and the walks under trees, and
leaves out lamps on bridges. When models are merged again: look at a street by night, not only at the draw count.

Draw calls of a free ride with all crowds on MANY (before the pools, which add one): LOW by day 360 (was 671), by night 347 (632); MEDIUM by day 395
(710), by night 561 (994).

**What the owner found while trying it that evening**, each answered and each with a trial in `Tools/verify.sh`:

- An officer on foot kept up with a stolen car "like Superman", and officers appeared from nowhere: `Mind::Follow`
  brought a follower to its leader's side whenever it was 40 m behind, which is meant for friends in the story. An
  officer is no longer brought along (`Person.cpp`), gives up at 80 m (`Game::law`), and none steps into the street
  nearer than 60 m (`Traffic.cpp`). Trial `Outrun`.
- A crime was noticed by any officer within 45 or 70 m, through houses and behind his back. Now `Game::crime` wants
  one who sees it (within 45 m, not behind his back, nothing in between; from a patrol car within 28 m) or, for a
  shot or a car blown up, hears it (70 m). Trials `Unseen` and `Seen`.
- An officer pushed the player's car along: figures other than the player are moved, not walked by physics, and what
  is moved pushes with all the strength there is. Before a car or a rail car a figure now stops (`Person::move`).
  Trial `Push`.
- Cars stood for good behind anything that did not move, and walkers stood before things: a car that has stood for
  five seconds where it meant to drive (not at a red light) backs off with the wheel turned and goes round, to the
  left first (`Car::steer`, `held_`, `evade_`); a stroller that has not got on for four seconds turns round
  (`Person::walkRound`). Trial `Round`.
- "Near the police station the road turned into country with grass": not found. From above, every street round the
  precinct is there. Most likely the models of the town were being written anew while the owner
  played (the game reads a model when it first comes into view, and the street pieces had just become one file). If
  the owner sees it again after a restart, it is something else: ask where exactly.

In CNA Studio's runtime, for this (see its CHANGELOG): the player's setting `renderScale`; a scene's Shadow Distance
below nought means no shadows; `CNA_GAME_FRAME_STATS=60` logs what a frame cost and the heaviest models;
`World::drawnBy()`; `World::Profile` with `drawing`, `draws`, `triangles`; the host logs the driver. The gameplay
library has a metagl table of its own that is never loaded: asking OpenGL anything from it ends the program, so the
host asks the driver's name through `SDL_GL_GetProcAddress`.

## The owner's list of 2026-12-24, late evening (work through it, top to bottom)

The owner set a standing goal that evening: once the work in hand is done, go on improving Last Tram without end;
compare how it looks and behaves with Mafia 1, and bring it nearer to a game one could publish on Steam. And, sent
one after another while playing:

1. DONE: a shot at a wheel flattens the tyre, a second takes the wheel off (`Car::shotAtWheel`, trial `Wheel`); the
   car does not blow up from shots at its wheels, and no tyre goes flat by chance any more.
2. DONE as far as it can be without ears: the horn "does not seem to work". It was a single short sound, half as
   loud as the engine and heard from the camera. Now it sounds while the key (K or H) is held, as at the wheel, and
   as loud as a shot (trial `horn`). Ask the owner whether they hear it.
1b. DONE: "with all wheels shot off the car still drives": a wheel that is off drives nothing and drags, and with
   three or four gone the car lies where it is (`Car::strikeWheel`, story command `unwheel`, trial `NoWheels`).
3a. DONE: the wards. `city.WARDS` and `city.ward(i, j)`: Old Town, Downtown, The Harbour, The Island, Ashgrove, The
   Works; `City::kQuarters`; `Game::quarters` shows the name on coming into one (`HudQuarter`) and brings its tune up
   (`Quarter Music N`, `Music/ward_*.wav`; `Tools/kit/music.py` has four lead voices and a guitar rhythm for them).
   Out of town the music of the road plays. Trial `Quarter`. Nobody has heard the tunes: ask the owner.
3b. DONE, a first step at the layout: `city.GREENS`, seven stretches of street east of the Merrow that were "never
   cut through": a walk under trees with grass down its middle where the road would be. `link(i, j)` says a blank for
   them, as for open water, so the game needed no change: cars turn off, none is parked there, no signal stands
   there. The blocks north and south of one read as one long block, on the map too. Trial `Green`. Not where a
   service stands at the kerb (the island's garage and pump are on Quay Street).
3c. DONE, the second step (2026-12-25): the seven columns east of the East Channel are of different widths
   (`city.WIDTHS`, in bays: 22, 34, 26, 30, 20, 36, 28; the old town, the waters and the island keep 28, as the story
   is told there in plain numbers). `street_x(i)` adds them up; the builders of blocks take their width from it; the
   game has `City::kStreetX` and `Roads::streetX`, `columnOf`, `columnWide`, and no place divides by `kStepX` any
   more. Trial `East`: after a hundred seconds of traffic there every car is on a street and everybody on foot on a
   pavement. The rows are still all as deep: a row is one street across the whole town, the old town included.
3d. DONE, the third step (2026-12-25): the quarter east of the East Channel is bent. Everything there is still built
   on the straight plan; `city.bend(x, z)` then says where a place of the plan lies in the town and `city.straight`
   the other way round (`BENT` the part it holds for, `SWAY` how far; at its edges nothing moves). `city.bent(shape)`
   bends a model (called in `City.keep`), `city.bent_box` what stops things, `city.laid(x, z, turn)` a prop, a
   signal, a service, a mark; the map is drawn straight and then looked up through `straight`. The game has the same
   formula in `Roads::bend` and `Roads::straight` (`City::kBent`, `City::kSway`): `Crossing::plan()` is on the plan,
   `at()` in the town; lanes, parked cars and walks round a block are reckoned on the plan and bent at the end, and
   what asks for a column or a row asks with `straight(place)`. ANYTHING placed east of the channel by hand has to go
   through `city.laid`. Trial `East`, by `Tools/on_streets.py`. To bend another quarter (the island, say) `bend` needs
   a second field in both places. While at it: eleven trees, two crates and a bin stood in the roads of the narrow
   columns since 3c; `City.build` now refuses a town with something in the road.
3. OPEN (the layout itself, what is left): the old town, downtown, the harbour and the island are still a grid at right
   angles (the story and its trials are told there in plain numbers). The island could be bent as the east is; a
   square or a round place where streets meet at a slant is still to be invented.
4. BEGUN: the country round the town is to be more complex, as in Mafia 1. Done on 2026-12-24: three roads that
   leave the loop round the lake and come back to it (`BYWAYS` in `Tools/kit/country.py`: Hill Road along the northern
   ridge, West Road over the western hill, Quarry Road through the north-east; none steeper than one in eleven; they
   are in `self.ways`, so they have traffic, colliders and are on the map), and three places beside them (`BYSITES`:
   the wireless mast on Signal Hill, St. Anne's chapel with its graveyard, the stone quarry). Still to do there:
   more farms and fences, a dam at the lake, the south-west and the east, which are water and nothing.
   DONE on 2026-12-25: the railway (`Tools/kit/railway.py`: `Line` lays the ground to the track, `portals` the two
   tunnels, `stock` the engine and the cars; `Source/Railway.*`). Where a train is follows from the time alone
   (`Railway::nose`, `isShut`): its cars, the bell and the cars on the road all ask there. Story command `railway
   SECONDS` puts the trains' clock on; the goods train is on the crossing at 99, the express at 160. Trials `waits`,
   `goes`, `sunday` (scenes `Dev/Crossing`, `Dev/NoTrain`). Ideas: a halt by the lake where one gets on, freight one
   can rob, people who look up when it whistles. Nobody has heard the whistle, the steam or the bell: ask the owner.
   DONE on 2026-12-25 too: ragged borders of the ground (`Tools/kit/fringe.py`; one picture `Ground/fringe`, one draw
   for each piece of land, `drawDistance` 230 m, which the runtime reckons from the ORIGIN of a model).
   DONE on 2026-12-25 too: firs of boughs (`country.pines`), trees from afar and all woods as crossed cards
   (`Tools/kit/cards.py`: draws every tree from two sides into `Ground/trees.png`; `cards.afar(model)` gives a scene its
   `farModel`), a painted night sky (`Tools/kit/sky.py`; its moon stands where `play.HOURS['night']` has the light).
   DONE on 2026-12-25 too: what grows (`Tools/kit/meadow.py`: the picture `Ground/tufts.png`, patches of 4 m, and
   `chart`, the map of what grows where, exported as `Country::kGrows`; `Source/Meadow.*` sets 13 x 13 patches out round
   the camera, fits them to the ground by five rays, and lays wheat where a car goes; its reach is 13, 20 or 24 m by the
   level of graphics). Trial `wheat` (`Dev/Wheat`). The country road has a picture of its own, `ground.country_road`.
   DONE on 2026-12-25 too: rain. Studio: `SceneEnvironment::wetness` (0..1; written to the scene, in the inspector),
   `ModelRenderer::getsWet` (off for rooms, the tunnel, streetcars); in `SceneRenderer.cpp` parts that `looksUp` are
   made darker and smoother (`moisten`), and `drawMirror` / `layMirror` draw what is near once more, mirrored, at half
   size, blur it upright, take most of it away where there is no puddle, and lay it over the wet ground by a stencil.
   The player's setting "reflections" 0 (level Low, web) spares that. Only ground within 0.4 m of the level one stands
   on mirrors, so hills do not. Game: `Source/Weather.*` (kinds Fair, Rain, Changeable, Asked = the player's setting
   "rideWeather"), `play.weather(s, hour, kind)`, `Car::holdRoad`. Trials `dry`, `rain`, `shower`.
   Ideas: umbrellas and people who hurry under awnings, wipers, spray behind cars.
   Leaves reflect nothing: `Material(shine=0)` writes `KHR_materials_specular`, which Studio reads since then.
   A BUG IN CNA, for the owner (read-only here): the table of reflection is sampled with wrapping, and the shader adds
   its second share (`ab.y` in `cnaIblAmbient`, GlStockShaderSources.hpp) without the material's F90. Studio goes round
   both (`kRoughestReflection`, `kNoReflection` in `EnvironmentLight.hpp`).
   Found on the way: the photograph `gravel` was made from says of it that it is a mirror; `surface(dull=...)`.
5. DONE: the game starts with `Scenes/Intro` (five camera moves over the water, the river, the roofs, a street and up
   over the town, the menu's music under it, which goes on into the menu; Enter or Escape skips it: `Game::skipTo`).
   What one reads while playing is the group `HudPlay`, which `hold` puts away: no health bar over a cutscene.
5b. DONE on 2026-12-25 (asked for that night: "udelej i webovy export hry last tram, cna to umi"): the game as a web
   page. `Tools/web.sh DIRECTORY`; `Tools/web_data.py` makes the reduced project in `build-probe/web-data` (music and
   voices as Ogg, half-size maps and pictures of people, no `Scenes/Dev`, keys a browser takes for itself changed);
   `Tools/web.mjs` plays the page in Chrome without a window (`?play&arg=--scene=...` begins with a scene; it needs
   NODE_PATH to Playwright, which is in emsdk's node). `kInPage` in the game: low graphics, no Quit.
   - Memory was the trouble: 1.3 to 1.45 GB at first, 650 to 750 MB now. What took it was found with a preloaded
     `malloc` that notes who asked. In Studio: `SetContextRecoveryEnabled(false)` outside Windows, the renderer's
     share of every picture let go, models' points freed after upload.
   - The last of these took the ground from under everybody for an hour: physics makes its shapes from the points
     the renderer has. Every trial of `verify.sh` is headless and saw nothing. Studio now gives them back to whoever
     borrows a model, a picture test lets a thing fall on a drawn model, and `verify.sh` draws one ride.
   - For CNA (read-only here), to be told to the owner: with context recovery off, `EasyGLTextureRenderer::
     ShareCpuPixels` still keeps the picture, `UpdatePixelsLevel` still copies every smaller level, and vertex
     buffers are still held twice, because `registry_` exists whether recovery is on or not. Some 300 MB of what is
     left in a ride.
   - What the player sets is kept in the browser (`localStorage`) and is there after the page is loaded anew: tried.
   - Not tried: a graphics card, Firefox and Safari, sound, the mouse held by the page.
   - The page as last built lies in `dist/web` (ignored by git): `python3 -m http.server --directory dist/web`.
6. STANDING: the comparison with Mafia 1, look and logic, and whatever it shows. Done from it so far: people of the
   street step aside for the horn and for a car that comes at them fast (`Car::scare`, trial `HornAside`). Poles with their wire along the three new roads. Out of town wind
   and birds (`Sounds/country.wav`, `Country Sound`) come up as the town's hum dies away, in `Game::quarters`; trial
   `Outside`. A lane of earth leads from the road to each place out there. A red light driven through before an officer is a fine (`Game::law`, trial `RedLight`). While a
   scene is loaded the name of the game and a hint are over the dark (`Loading` in `Tools/kit/ui.py`, `Game::leave`,
   `kHints`; in Studio a UI Element's Over Curtain, and one closed-curtain picture before the load). The glass of a car that is shot at goes to stars (`Materials/Shattered`, `Car::hurt`; a garage mends it). A driver of the town who is knocked sounds his horn and sits a moment after a hard knock
   (`shaken_`). A soak was run by hand: a free ride of three minutes with every crowd on MANY, without pictures; of
   17 cars driving at the end none stood where a car had stood half a minute before. **A game for Windows** was built and run for the first time on 2026-12-25
   (README, "For Windows"; `build-probe/windows`; installed to `/dev/shm/rr/win-game` and run with
   `WINEPREFIX=~/deps/wineprefix-cna wine LastTram.exe --scene=... --lockstep --frames=200 --screenshot=out.png` under
   xvfb-run): it loads and draws as on Linux. Two things in Studio stood in its way and were mended there: the host's
   question to the OpenGL driver did not compile for Windows, and Direct3D 9 cannot light a scene from its sky, so
   everything out of the sun was black; it gets the sky's middling colour as ambient light now. On Windows 10 itself it was run the same day in the
   `win10` machine (started headless, the game shared from `/dev/shm/rr/win-game` as a transient folder, a `run.cmd`
   started through Win+R that copies it to `C:\lasttram`, runs six frames with a screenshot and cleans up; the
   machine shut down after): VirtualBox's Direct3D 9 refuses a texture (0x8876086C), the host falls back to the
   SOFTWARE renderer and the street is drawn. Not done: Windows with a real graphics card, an installer, an icon. Faces (2026-12-25): one more bone, `Lids`, in all
   people (`Tools/blender/people.py`), and `ModelAnimation::turnJoint` in Studio, with which `Person::lookAbout` turns
   neck and head and shuts the lids for a blink; `Person::regards` says whom one looks at, five times a second. Three
   faults found by looking closely (trial `Faces`): the hinge of the jaw, and of the lids at first, was taken from
   the bare MakeHuman mesh, eight centimetres too low (`finished` in people.py); the people of the CMU clips look at
   the floor and the walls, one walks with his head turned by 57 degrees (`level` in `Tools/moves.py` holds heads up
   and ahead of the chest); running `people.py` rewrites the sidecars of all their pictures (put them back with
   `git checkout -- Assets/Textures/People`). Not done: eyes that move by themselves, brows, lips by the sound.
   Doors (2026-12-25): `Shape.cut` in
   `Tools/kit/shapes.py` cuts triangles at a box, `cars.doors` cuts both front doors out of every body; the prefab
   has `Body Open`, `Leaf L` and `Leaf R`, which `Car::leaves` shows only while a door is open, so a car on the road
   costs no draw more. `Player::walkTo`, `gettingIn` and `stepOut` for the player (`getOut` stays the instant way, for
   arrests and stories), `Person::sitIn` and `slideOut` move a figure between the seat and the street in half a second.
   Trials `Enter`, and `DoorShow` to look at. Getting in now takes one to one and a half seconds. A driver is dragged
   out by the door (`Player::pullsOut`, trials `PullOut` and `PullMob`). Not done: rear doors, the bonnet, hands that
   really take hold of him. During a talk in the street the camera goes over the player's
   shoulder (`Game::talksWith`, `FollowCamera`). Half of every tree's crown was the grey of the
   sky: leaf cards wound with their backs outwards (`props.tree` turns each to look out of the crown now, brings its
   normals nearer to the card and gives leaves no gloss). `Tools/soak.sh` plays three rides of five minutes with keys
   pressed at random (the same ones every time) and fails on a crash, an error or a warning, or on anybody fallen
   out of the world: run it after changes to physics, cars or people; it takes some minutes. Ideas not
   begun: glass that breaks and lamps that go out on a car; faces; a loading screen with a hint.

How the layout could be made less of a grid, thought through but not begun (2026-12-24): the streets are a uniform
grid in `Tools/kit/city.py` (`STEP_X`, `STEP_Z`, `street_x(i)`) and the game knows it (`City::kStepX` in twelve
places: `Roads.cpp`, `Traffic.cpp`, `Game.cpp`). In rising order of work: (a) blocks of different sizes, by making
`street_x` and `street_z` tables (widths in whole bays of a facade) and the twelve places look them up; (b) streets
left out between some crossings, so that there are long blocks, squares and T-junctions: `link(i, j)` and
`Roads::leads` already know streets that do not exist, for the waters, but only eastwards, and the blocks, the
pavements and the walkers would have to learn it; (c) a diagonal avenue or a bend, which nothing is prepared for:
every lane, crossing and signal thinks in two directions. The country is `Tools/kit/country.py`.

Found on the way and mended in Studio: `World::find(name)` walked through every entity; the game asks it dozens of
times a frame (every `write` and `enable` of the screen). The world now keeps the first entity of each name.

## People, faces and hands (2026-12-25)

- `Tools/blender/people.py` (all 27 in 70 s, one in 5 to 9 s: give names) makes everything of a figure: `relax` (fingers bent for good),
  `under_hat`/`cap`/`HATS` (hats made to the measured skull, hair under them cut away), `dressed_hair` (long hair of the
  pack into a waved bob, the pony tail into a knot), `skirt` (lengthened, weights shared by both legs), `blouse` (cloth and
  pattern), `shoes`, `relief` (normal maps), `eyes`, `jaw`, `lids`, `features` (EyeL/R, BrowL/R, LipUp, CornerL/R from
  MakeHuman's own weights). `cast.py` says who wears what; `TALL` there are slider values, found by trial, not metres.
  Afterwards: `Tools/moves.py` (it takes Emil's skeleton), delete unused `Assets/Textures/People`, `git checkout` the
  sidecars that were only rewritten, `Tools/make.py`.
- `Tools/moves.py`: `arms` turns arms about their length by the hinge of the elbow (before, everybody's hands were bent in before the
  belly); `reach` puts a fist where it shall be; `closer` draws the legs together; `fist` prints how a thing lies in the
  hand, and `HOLD` in `kit/prefabs.py` must have the same numbers.
- `Tools/kit/lips.py` writes `Source/Lips.hpp` from the voices; `talk WHO SECONDS LINE` in a story names the line.
- Faces have dice of their own (`looks()` in Person.cpp): with the common ones a face near the camera changed who fled
  and who cowered.

## The light of the day (2026-12-25)

- `HOURS` in `Tools/kit/play.py` is the only table of light. `Tools/look_times.py` was a copy of it and now takes it from there: a trial
  that changed the copy changed nothing in the scenes, and three pictures alike to the last pixel were what gave it away.
- The middle brightness of a street picture by day was 0.20 to 0.29 of white and is 0.34 to 0.39 now; aim at that. Measured on
  Mesa's software renderer only. `UNDER_CLOUDS` (rain) and dusk and night are as they were.
- The pictures of the day in `docs/pictures` are older than this and darker than the game.
- `verify.sh`, `ride`: the free ride now begins looking west along the shops, and the check says so.

## Bodies that fall (2026-12-25)

- `Source/Fall.cpp`: eighteen points held apart by the bones (Verlet, 120 steps a second, ten rounds each), begun 0.1 to 0.3 s
  after death from the pose and the speed the animation has; the joints are then turned to the points with
  `turnJoint`, the hips moved with `moveJoint` (new in Studio, so the game needs a Studio built after it). The entity
  follows on the ground below. Sixteen at once cost about 0.2 ms a frame (headless, on this machine).
- `Person::hurt` takes a `Blow`: the speed it gives and where it struck. Weapons have theirs in `kPush`; a blast, a car
  and a train say their own.
- Only who stands in the scene itself falls so. On a seat one sinks (`slumps_`); on one's feet in a streetcar the old animation plays.
- What went wrong on the way, should it come back: a point pushed out of a crate must get no speed from it; the floor is
  looked for from hardly above the point (from higher, a crate's top lifts whoever stands beside it); above the waist
  the trunk is one piece, or the breast bends where there is no bone. `FallFace`, as filmed, is a leap: it is played only
  where nobody falls by weight.
- To look at: `Scenes/Dev/Falls`, `Thrown`, `RunDown` (hold W); `verify.sh` checks where they end up.

## Inside the car, and drivers who fight (2026-12-25, night)

- `Tools/kit/cockpit.py` makes what one sees from the seat of each car (`Cars/<Name>Inside`, `<Name>Drops`, `Steer`, `Wiper`,
  needles, `People/EmilArms`): the board is as high as the bonnet's rear edge, which it closes. `wall_of` says where a
  cabin ends behind: of a coupe right behind its one seat. `Car::showInside`, `Car::showHelm`, and
  `FollowCamera::lookOutOf` (the fourth view, key C) use it. The figure is swapped for its two arms.
- `Person::defend` and `winBack`: somebody of the street who is had out of his car fights for it with the likelihood `grit`
  (0.33), unless a gun is drawn. `Dev/PullBack` has it at 1. What he says is `OWNER` in `voices.py`, in the scenes `Chat D0..9`.
- A car behind something that stands backs off until its nose points past it (`Car::steer`, `evade_`, `backs_`); behind a car
  nobody sits in it does so at a red light too, and sooner. Before, one that stood close behind another never got away.
- Lanes: `City::kLane` is 1.95 m off the middle; 289.72 in the test scenes is where cars are parked.
- Entities are found by name in the whole scene: a new `Drops` in every car hid the `Drops` of the rain.

## Fog, menu, icon, web (2026-12-25)

- `fogFromSky` in a scene's environment: each thing fades into the sky behind it. Fog is reckoned at the corners of
  triangles, so whatever is hundreds of metres long is cut with `Shape.finer`, and the sea and the hills are in pieces.
- `Tools/kit/icon.py` draws `Icon.png`; `CMakeLists.txt` says the title and leaves `Scenes/Dev` out of what is shipped.
- `Tools/web.sh`, `web_data.py`, `web.mjs`: the page for the browser, about 194 MB. The folder for Windows is about 310 MB.

## What is open

Not verified by anybody: play by hand of anything; anything on a real graphics card (speed above all: the town is
half as large again as in the morning; ask the owner for the numbers of the FPS display); sound and music by ear, the
new engine sound and the explosion among them; fullscreen on a real desktop; whether the race can be won and the
fights are fair; Windows and web builds.

**The manual of the original was read on 2026-12-24** (the Steam store's PDF of the 2002 manual, 20 pages with a text
layer, and a fan page on its police). What it says and the game now does: a radar at the wheel (green, blue, red,
yellow, a cross for the objective); options as Controls / Audio and Video with draw distance and a volume for cars;
free ride with densities of pedestrians, traffic and police, money from taxi fares, gangsters and destroyed cars,
spent at the hospital, the garage and the gunshop; three kinds of police car, the third a highway patrol; arrest for a
weapon in the hand, forty miles over the limit and the fourth fine; no petrol for the wanted; a tank that leaks when
shot; manual gears with a clutch (here G, B/V, X; `Car::onUpdate`, and `Vehicle::manual/shift/clutch` in Studio);
tyres shot flat; a blow wound up by holding the button (`Player::arms`, `Person::windUp`); a held button and a bar to
force a car that is shut (`Car::locked`, set for cars parked by `Traffic`); one's companions and their health over
one's own (by name, not by picture); the map's colours (elevated blue, streetcar yellow, a blue cross for where to
go); a watch for what is to be done in time (`clock` in a story, and one fare in three; `Game::onUpdate`); a make
one has not sat in takes longer to force (`driven.<Model>` in the settings); Free Ride Extreme (`Game::extreme`,
`Game::tasks`, `Scenes/FreeRideExtreme`, open from chapter 7); the intro again (`play.intro`, `Scenes/Intro`); three
players, each with their own game (`Menu::choosePlayer`: the slots `player0..2` beside `save`, and `chapter.N` in the
settings). Nothing of what the manual describes is left out on purpose; what differs is how much of each there is.

Asked for and only partly there:

- **Talking**: one exchange, voiced; not a conversation, and by one press of the Use key, not a double click.
- **Taxi fares**: `verify.sh` takes one to its end by putting the cab where a driver would have brought it (the
  story's `cabto`); nobody has driven one.

Gaps against Mafia 1 that are likely to come next: boats one can board; a loading screen; overtaking in the race.

## Pitfalls

- Run slow things alone. Under load software-rendered screenshots time out and Studio tests fail by timing.
- `xvfb-run -a` started twice at the same moment can leave an orphan `Xvfb`; look for yours afterwards.
- A debug line that floods stdout through `| head` kills the game with SIGPIPE.
- A new property on a built-in Studio component rewrites existing scenes on save: add it to the templates' scenes or
  `tests/DeterministicOutputTests.cpp` fails.
- `ModelRenderer.drawDistance` is measured from the entity's position: models built in world coordinates with the
  entity at the origin must not have one.
- Figures face +Z, cars and cameras -Z; UI offsets count upwards in a +Y-up scene (`ui.up`). A site of the country
  has its +z towards the road.
- Country trees must ask the road itself for its distance (`Country.roads`), not the 8 m ground grid.
- `verify.sh` presses U and Enter all the time: a test scene in which the player sits in a car is got out of, and one
  that fails is begun again by Enter. A scene that seems to loop has failed.
- Cars are spawned and parked on level streets only (`Roads::isLevel`): on a bridge they would be put inside it, over
  the tunnel they would fall into it.
- Whatever lies below the street (the ways down into the tunnel) must be cut out of the `Land` plane under the town
  and of the country's `Lake` plane, or it is hidden from above: both were found only by looking at a picture taken
  from above while a car drove down. Look at played moments, not only at what the dump says.
- Sounds cannot be heard here, but they can be measured: peak, loudness, offset, the seam of a loop, where the
  spectrum lies. The first engine of 2026-12-24 had its weight at 100 to 150 Hz and a click at every round of its
  loop; the numbers showed both. Measure a new sound before calling it done.
- Whoever is deeper than thirty metres under the street is in a room, not in the river: `Game::onUpdate` fishes out
  only those between nine and thirty. A new room goes to y = -40 like the others.
- Quoting: a Python patch written inside a shell heredoc must not use `'''` inside `r'''`.
- A car's `turn` in a scene: 0 looks north, 90 west, **-90 east**. `Dev/TunnelTown`, `Dev/BridgeTown` and
  `Dev/TunnelPlayer` drive the tunnel and the iron bridge; look there first when either stops working.

### Added on 2026-12-25

- **Loading page**: `Source/Loading.cpp` (class `Loading`, a member of `Game` and of `Menu`), eleven hand-coloured
  postcards listed in `Tools/kit/views.py` and taken by `Tools/postcards.py [CARD...]` (needs the built game and xvfb).
  A story goes on to another scene with the verb `leave SCENE FADE`.
- **Buildings of the country**: `Tools/kit/homestead.py` (farmhouse, cottages, barn, silo, wind pump, chapel, store,
  pales, washing, kitchen garden, trough). `Country.drape` lays a site on the ground as it is, `Country.unsown` keeps
  fields off it, `Country.covered` tells the meadow where no grass grows. `WindPump` turns the wheel.
- **Beasts**: `Tools/kit/beasts.py` (models, `put`), `Source/Animal.cpp`; `land.beasts` in the country, `town.flocks`
  for pigeons; `Game::frighten` on shots and explosions. Trials flock, landed, yard, herd in `verify.sh`.
- **Fences**: `Country.fence/fenced/pasture` fill `land.spans`, `homestead.fences()` makes the span and its pieces,
  `play.py` puts each span as a child of `Fences` on the layer `Fence`, which does not touch the layer `Car`.
  `Source/Fence.cpp` shows the near ones and breaks them. Whoever looks or shoots over a fence uses `raycastOver`.
  Trials `fenced` (on foot) and `fence` (by car).
- **Dust and spray**: child `Trail` of every car (`prefabs.car`), set by `Car::raise`.
- Hills by day no longer look like a white band: `skyBrightness()` in Studio's `SceneRenderer.cpp`.
- **Shade of trees**: `cards.shade` makes `Props/<Tree>Shade.glb`; Studio's new field `shadowModel` of `ModelRenderer`.
- After a change of `Ground/meadow`, `grass` or `forest` also run `fringe.picture()` and `ground.country_road()`: both
  are made of those pictures (`make.py pictures` does all).

### Later on 2026-12-25

- **Shooting out of cars**: `Car::onUpdate` lets who sits on `Seat2` aim and `fire`; `Person::force` is how much its
  shots do; `Person::aimSeated` is the pose. Trials `Dev/Gunmen`, `Dev/LawShoots`.
- **Chasing**: `Car::turnAbout` (three moves), `clearAhead` (walls and posts), `wayPast` (cars). **Race**: `Car::race`,
  trial `Dev/Overtake`.
- **Shade under people** is `Cars/Under` (round), under cars `Cars/Shade`.
- **Woods cast shadows**: `Country/Woods*Shade.glb`; the woods themselves take none (one card would darken the other).
- **Studio**: an SDK now carries a sum of its headers (`gameplay/cmake/SdkHeaders.cmake`), so that games are compiled
  again when it changes. Before that the web and Windows builds could be linked from old objects, and crash.
- In Wine unset `SDL_VIDEODRIVER`, or the game falls back to drawing on the processor.
- **Traffic**: `Traffic::isUnseen` lets people and cars come into being before the player, behind corners. `Car::steer`:
  a far light only counts when the car points at it; a missed turning is given up; `evaded_` picks the side to go round.
  To look for stuck cars: two dumps ten seconds apart and compare (see STATUS for what was counted).
- **Asking the way**: lines `ASK`, `WAY`, `BEAT`, `COAT`, `SHY` in `Tools/kit/voices.py` (exported to `City.hpp`); `Game::ask`,
  `point`, `asking`; label `HudAsk`; trials `ask`, `askcop`. People put into a scene by `someone` are `keep` and cannot be
  spoken to: a trial uses `prefabs.person`. The arrow of a passer-by (`shown_`) gives way to the story's and to a fare's.
- **Hats**: `felt` in `Tools/blender/people.py` paints the ribbon by the height above the brim (`RIBBON`).
- **Homes** (`Tools/kit/homes.py`): `ashcans`, `geraniums`, `bicycle`, `pram`, `rail`; `THINGS` says how often and how big. `Person::gait` gives a walk its phase.
- **Packages**: `Tools/package.sh [linux] [windows] [web]` → `dist` (not in git). Direct3D 9 has no sky light: Studio stands in for it (`SceneBinder::sheen`, `CNA_GAME_SKY_LIGHT=plain` shows it on Linux).
- **Gamepad and names of keys** (2026-12-25): `Source/Keys.cpp` (`keyFor`, `withKeys`): texts of the stories write `{Use}`, `{Fire}`, `{Move}`, `{Drive}`, `{Arms}`, `{Ask}` instead of keys. Needs Studio's `Input::byGamepad`, triggers as buttons, `Text::shadow` (local commit). Trials `padask`, `paddrive`; an input script moves a stick with `FRAME %PadLeftY,1`.
- **Umbrellas**: `Tools/kit/weapons.py` (`umbrella`), child `Umbrella` of `Hand` in `prefabs.py`, `Person::shelter`; pose `Umbrella` in `Tools/moves.py`; trial `Dev/Downpour`.
- **Cargo**: `Tools/kit/docks.py` paints `Textures/Docks` (`PLACES`: where each stuff lies) and makes the heaps; `along` puts them before a front. `Material.grain` says how much finer a ground's picture lies (setts 1.9).
- **Yards**: `Tools/kit/yards.py`: `court()` paints `Ground/court` (6 m wide; `make.py pictures`), `lay` puts puddles, oil and tufts where no collider stands. `Weeds*` models lie about their own middle (`City.places`), as `drawDistance` is measured from there.

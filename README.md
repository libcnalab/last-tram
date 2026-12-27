# Last Tram

A gangster story of 1931, in a town that never was: **Port Merrow**, a harbour on a lake, with its streetcar of line 6,
its elevated railway, its speakeasies and its police of the 9th Precinct. One walks, takes cars, rides the streetcar,
works for Mr. Marchetti of the Blue Heron, and tells all of it to a newspaper reporter seven years later.

It is made with [CNA Studio](https://github.com/libcna/cna-studio) and runs on its game runtime, CnaGameplay. Nothing in it is taken from
another game: the name, the town, the people and the story are its own, and so is every model, picture and sound that
is not listed in [`docs/SOURCES.md`](docs/SOURCES.md).

**This is work in progress.** What is there and what is not: [`docs/STATUS.md`](docs/STATUS.md).

## How it looks

Every picture here was drawn by Mesa's software renderer on a virtual screen, exactly as a graphics card would draw
it, only slower. More of them are in [`docs/pictures`](docs/pictures).

| | |
|---|---|
| ![Those of the story](docs/pictures/people.jpg) | ![In 1938](docs/pictures/1938-talking.jpg) |
| Some of those the story is about, before the depot | 1938: lips, eyes and brows move to what is said |
| ![Downtown by day](docs/pictures/downtown.jpg) | ![Run down](docs/pictures/run-down.jpg) |
| Where a free ride begins | Whoever is struck falls by his weight |
| ![A pavement downtown](docs/pictures/pavement.jpg) | ![Under the elevated](docs/pictures/under-the-elevated.jpg) |
| Gratings round the trees, goods behind the glass | Cellar doors before a shop, a cover in the road |
| ![The Merrow at dusk](docs/pictures/river-at-dusk.jpg) | ![Goods before the shops](docs/pictures/goods-before-the-shops.jpg) |
| The Merrow at dusk, with the town in it | A bookstall and a florist's pails before the shops |
| ![The menu](docs/pictures/menu.jpg) | ![A crossing in the old town](docs/pictures/crossing.jpg) |
| The menu | A crossing in the old town |
| ![Out of the car](docs/pictures/from-the-seat.jpg) | ![The car encyclopedia](docs/pictures/car-encyclopedia.jpg) |
| From the seat, in the rain: the wiper keeps the glass clear | The car encyclopedia, on the quay at sunset |
| ![At the wheel](docs/pictures/at-the-wheel.jpg) | ![The plan of Port Merrow](docs/pictures/map-of-the-town.jpg) |
| At the wheel: the radar, speed, petrol, health, money | The plan one unfolds with Tab: police in blue, the mob in red |
| ![A talk in the street](docs/pictures/talking-in-the-street.jpg) | ![Downtown by night](docs/pictures/street-by-night.jpg) |
| Anybody in the street has something to say | Downtown by night, under the elevated |
| ![Hill Road bends](docs/pictures/bent-street.jpg) | ![The plan of the east](docs/pictures/map-of-the-east.jpg) |
| Hill Road, east of the Channel, where no street is straight | The same quarter on the plan |
| ![Into a car by its door](docs/pictures/getting-in.jpg) | ![Ashdown Farm](docs/pictures/harvest.jpg) |
| Into a car by its door | The fields by Shore Road |
| ![Market Street goes under the river](docs/pictures/tunnel.jpg) | ![The iron bridge](docs/pictures/iron-bridge.jpg) |
| Market Street goes under the Merrow | The iron bridge, and a tug below it |
| ![St. Bride's Hospital](docs/pictures/hospital.jpg) | ![Voss's garage](docs/pictures/garage.jpg) |
| St. Bride's Hospital on the Island | Voss mends cars, and sells petrol |
| ![A car goes up](docs/pictures/explosion.jpg) | ![The Blue Heron](docs/pictures/blue-heron.jpg) |
| A car that is shot to pieces goes up | The Blue Heron, where five chapters begin |
| ![A yard on washday](docs/pictures/yard.jpg) | ![Gardens by the lake](docs/pictures/gardens.jpg) |
| A yard behind the houses, on washday | Gardens at the north end of the town |
| ![The town by night](docs/pictures/night-town.jpg) | ![Through the wheat](docs/pictures/wheat.jpg) |
| The town by night | Through the wheat |
| ![A night of rain](docs/pictures/rain-night.jpg) | ![A day of rain](docs/pictures/rain-day.jpg) |
| A night of rain | A day of rain |
| ![In the woods](docs/pictures/wood.jpg) | ![The crossing on Shore Road](docs/pictures/goods-train.jpg) |
| The woods by Loon Lake, and the boat house | The goods train at the crossing on Shore Road |
| ![Loon Corners](docs/pictures/village.jpg) | ![The flying club](docs/pictures/airfield.jpg) |
| Loon Corners, on Shore Road | The Merrow Flying Club |
| ![The race round the lake](docs/pictures/race.jpg) | ![In the park](docs/pictures/park.jpg) |
| The race round the lake: the faster one goes past | In the park, under its trees |
| ![A free ride is set up](docs/pictures/free-ride.jpg) | ![The lake country](docs/pictures/map-of-the-country.jpg) |
| A free ride: where, in what, and how full the streets are | The sheet of the lake country |

## Building and running

It needs the game SDK of CNA Studio (`cmake --build build --target cna-game-sdk` there, which writes `build/sdk`):

    cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=../cna-studio/build/sdk
    cmake --build build --parallel 3
    build/LastTram --project=LastTram.cnaproject

Or open `LastTram.cnaproject` in CNA Studio and press Play.

**To give it to somebody else**, `Tools/package.sh` writes archives to `dist`: `LastTram-linux-x86_64.tar.xz` (125 MB)
and `LastTram-windows-x64.zip` (158 MB), each a directory that runs where it is unpacked, with its libraries, the keys in
`README.txt`, the licences, and on Linux a script that puts the game into the menu of the desktop; and the web page.
The one for Linux wants a system not older than Ubuntu 24.04 or Debian 13. Neither is signed.

**For Windows** the game is made on Linux with MinGW-w64, against the SDK that `cna-game-sdk-windows` writes to
`build/sdk-windows` in CNA Studio, and is drawn with Direct3D 9:

    sdk=../cna-studio/build/sdk-windows
    cmake -S . -B build-probe/windows -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_TOOLCHAIN_FILE=$sdk/lib/cmake/CnaGameplay/windows.cmake -DCMAKE_PREFIX_PATH=$sdk
    cmake --build build-probe/windows --parallel 3
    cmake --install build-probe/windows --prefix DIRECTORY --strip

`DIRECTORY` then holds `LastTram.exe`, its libraries and everything it reads: 246 MB. It was run in Wine 10 on a
virtual display: a street of Downtown is as bright there as on Linux, by day and by night, though Direct3D 9 gets the
sky's light as one colour from everywhere. On Windows 10 itself it was run once, in VirtualBox, whose graphics have
no driver: Direct3D 9 refused a texture there, the game went on with the renderer that needs no graphics card, and
drew the street. On a Windows machine with a graphics card nobody has run it yet.

**As a web page**, against the SDK that `cna-game-sdk-web` writes to `build/sdk-web` in CNA Studio, with Emscripten,
ffmpeg and Pillow at hand:

    Tools/web.sh DIRECTORY
    python3 -m http.server --directory DIRECTORY      # then open http://localhost:8000

`DIRECTORY` can be put on any web server. It is 194 MB, some 90 MB of them over the wire if the server compresses what it sends.
The page asks before it loads, begins on the lowest level of graphics, and leaves alone the keys a browser keeps for
itself: one crouches with Q only, as Ctrl and W would close the page, and the limiter is T instead of F5. It was
played in Chrome without a window, from the intro through the menu into a ride by day and by night; how fast it is
with a graphics card, how it sounds, and other browsers nobody has tried.

The keys are those of the game it takes after, as far as they could be found out:

| On foot | |
|------|---|
| W A S D or the arrows, mouse | go and look; one runs |
| Shift; Caps Lock | walk while it is held; walk until it is pressed again |
| E or Numpad 0 | jump |
| Q or Ctrl | down on one's heels, and up again |
| Right mouse button or U | get in, board, use, buy; go in by a door, and out; speak to somebody in the street, who can then be asked the way with 1 to 4; take a dead man's gun; held, it forces the door of a car that is shut |
| Left mouse button or F | fire; a gun that is drawn is aimed where the cross is. In a streetcar and on the elevated too. With the fists or a bat: hold to wind up, let go to strike |
| Mouse wheel, Page Up, Page Down; 1 2 3 4 | another weapon |
| L or R | reload |
| H; Backspace | put the weapon away or draw it; drop it |
| Y; F1; Tab | what one carries; what is asked; the map |

| At the wheel | |
|------|---|
| The arrows or W A S D | gas, brake and reverse, steer |
| Space | hand brake |
| F5 | the limiter: under forty miles an hour, which the police let pass |
| K | horn |
| G; B and V; X | gears by hand, and back; up and down; the clutch |
| C | another view of the car: from behind, nearer, farther off, and from its seat with the hands on the wheel |
| Q; E; both | look to the left; to the right; behind |
| Left mouse button or F | fire out of the car, where the picture looks |
| Right mouse button or U | get out; beside a pump, fill the tank; before a garage, have the car mended |

| On a gamepad | |
|------|---|
| Left stick; right stick | go, and steer; look |
| RT; LT | fire; walk while it is held. At the wheel gas; brake and reverse |
| X | get in and out, board, use, buy, speak to somebody |
| D-pad | the four questions, once somebody has answered. Otherwise up puts the weapon away or draws it, down is down on one's heels, or the limiter at the wheel, left says what one carries, right is another view of the car |
| A | jump; the hand brake; leave a scene of the story |
| B; Y; RB | reload; another weapon; fire, at the wheel too |
| LB; R3; L3 | look behind the car; its horn; walk for good |
| Back; Start | the map; pause. B leaves both |

| Always | |
|------|---|
| Enter | leave a scene of the story |
| Esc | pause |
| F11 | the whole screen |

**If the game is slow**: Options, Video, and set Graphics to LOW; a Picture on AUTO or smaller and fewer Lamps a surface gain
most. Turn Frames a second on to see where the time of a picture goes. The same page names the driver that draws the
game: if it says the game is drawn on the processor, the machine's graphics driver is not in use, and that is the
thing to mend.

Every one of them can be changed in the game, under Options and Controls; what the game comes with is in
`Settings/Input.json`. What the game says of keys names the ones that are set, on whichever of the two was touched last, and Esc
lists them. A gamepad shakes when one fires, is hit or drives into something, unless the options say no. Gears change by themselves unless one takes them over.

## The town's money

Money comes from the chapters of the story and, in a free ride, from fast driving (a dollar for every second above
sixty miles an hour, two above eighty), from fares (sit in a cab, stop beside whoever waves, take them where they
say) and from the town's gangsters (forty dollars a man, a hundred a car). It goes
to the doctor at St. Bride's Hospital and to Harlow the gunsmith, whose doors one goes in by, to Voss's garage, and into the tank: a car has fifty
litres, a bar under the speedometer shows them, and pumps stand at the kerb in town and at two places on Shore Road.
The map shows all of them. A fine is ten dollars; an arrest in a free ride is fifty and what one carried.

The menu also plays the intro again, keeps three players' games apart (PLAYER: ONE, TWO, THREE), and, once the
story is told, opens Free Ride Extreme: no police, and three things to do that are each paid with one of the fast cars.

## Cheats

Typed while one plays, letter by letter, as in the games of that time:

| | |
|---|---|
| `TYPEWRITER` | every weapon, and rounds for them |
| `IRONSIDES` | nothing harms you; typed again, it does |
| `DOCTOR` | health as new |
| `BANKROLL` | a thousand dollars |
| `QUIETNIGHT` | the police see nothing; typed again, they do |
| `SUNDAYDRIVE` | the Brannock Special stands before you |
| `LASTSTOP` | every chapter is open |

## Where things come from

Almost everything under `Assets` and `Scenes` is **written by programs** in `Tools`: the town and its houses, the
pictures of their walls, the signs, the cars, the streetcar, the country, the Blue Heron, the noises, the music, and
the scenes of the seven chapters with their voices.

    python3 Tools/make.py            # all of it; needs NumPy, SciPy and Pillow, and the sources in ~/deps
    python3 Tools/moves.py           # the animations, from motion capture
    blender -b --python Tools/blender/people.py     # the people; see Tools/blender/common.py
    python3 Tools/postcards.py       # what one looks at while a scene is loaded; needs the game to be built, and xvfb-run
    blender -b --python-use-system-env --python Tools/blender/windows.py && python3 Tools/windows.py     # what the shops show

A file that would come out as it is stays untouched. The scenes are ordinary scenes: they can be opened and changed in
CNA Studio, but `Tools/make.py` writes them again.

`Source` is the game's own code, in C++: who people are and what they do (`Person`), the player (`Player`), cars and how
the town drives them (`Car`, `Roads`, `Traffic`), the streetcar and the elevated (`Rail`), the law, what is on the
window and the lines of the story (`Game`), and the menu (`Menu`).

## Licence

The code in `Source` and `Tools` is under the MIT licence. What was made by these tools is too. What came from
elsewhere keeps its own licence: [`docs/SOURCES.md`](docs/SOURCES.md).

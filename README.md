# Last Tram

A gangster story of 1931, in a town that never was: **Port Merrow**, a harbour on a lake, with its streetcar of line 6,
its elevated railway, its speakeasies and its police of the 9th Precinct. One walks, takes cars, rides the streetcar,
works for Mr. Marchetti of the Blue Heron, and tells all of it to a newspaper reporter seven years later.

It is made with [CNA Studio](../cna-studio) and runs on its game runtime, CnaGameplay. Nothing in it is taken from
another game: the name, the town, the people and the story are its own, and so is every model, picture and sound that
is not listed in [`docs/SOURCES.md`](docs/SOURCES.md).

**This is work in progress.** What is there and what is not: [`docs/STATUS.md`](docs/STATUS.md).

## Building and running

It needs the game SDK of CNA Studio (`cmake --build build --target cna-game-sdk` there, which writes `build/sdk`):

    cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=../cna-studio/build/sdk
    cmake --build build --parallel 4
    build/LastTram --project=LastTram.cnaproject

Or open `LastTram.cnaproject` in CNA Studio and press Play.

The keys are those of the game it takes after, as far as they could be found out:

| On foot | |
|------|---|
| W A S D or the arrows, mouse | go and look; one runs |
| Shift; Caps Lock | walk while it is held; walk until it is pressed again |
| E or Numpad 0 | jump |
| Q or Ctrl | down on one's heels, and up again |
| Right mouse button or U | get in, board, use, talk |
| Left mouse button or F | fire, strike; a gun that is drawn is aimed where the cross is |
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
| C | another view of the car |
| Q; E; both | look to the left; to the right; behind |
| Right mouse button or U | get out |

| Always | |
|------|---|
| Enter | leave a scene of the story |
| Esc | pause |
| F11 | the whole screen |

Every one of them can be changed in the game, under Options and Controls; what the game comes with is in
`Settings/Input.json`. Gears change by themselves; there is no clutch.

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

A file that would come out as it is stays untouched. The scenes are ordinary scenes: they can be opened and changed in
CNA Studio, but `Tools/make.py` writes them again.

`Source` is the game's own code, in C++: who people are and what they do (`Person`), the player (`Player`), cars and how
the town drives them (`Car`, `Roads`, `Traffic`), the streetcar and the elevated (`Rail`), the law, what is on the
window and the lines of the story (`Game`), and the menu (`Menu`).

## Licence

The code in `Source` and `Tools` is under the MIT licence. What was made by these tools is too. What came from
elsewhere keeps its own licence: [`docs/SOURCES.md`](docs/SOURCES.md).

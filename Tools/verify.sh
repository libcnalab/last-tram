#!/usr/bin/env bash
# Plays parts of the game without a window, by keys from a script, and says whether they came out as they should.
#
#   Tools/verify.sh [the game's executable]
#
# It needs no screen and no sound. What it leaves behind is in build/verify.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
game="${1:-$root/build/LastTram}"
work="$root/build/verify"
rm -rf "${work:?}"; mkdir -p "$work"; cd "$work"

# play <name> <scene> <frames> <keys>: all of them at once, each in a process of its own; `played` waits for them
play() {
    printf '%s\n' "$4" > "$1.keys"
    (env -u DISPLAY -u WAYLAND_DISPLAY SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 100 "$game" "--project=$root/LastTram.cnaproject" "--scene=$2" --headless --lockstep "--frames=$3" \
        "--input-script=$1.keys" "--save-directory=$work/$1-save" "--dump-world=$1.json" > "$1.log" 2>&1; echo $? > "$1.code") &
}
played() {
    wait
    for name in "$@"; do
        [[ "$(cat "$name.code")" == 0 ]] || { echo "$name: the game failed"; cat "$name.log"; exit 1; }
        if grep -E '\[(warn|error)\]' "$name.log"; then echo "$name: the game complained"; exit 1; fi
    done
}
# Whoever says something in a scene has a mouth that moves to it: each line of each story is in Lips.hpp.
python3 - "$root" <<'P' || exit 1
import json, pathlib, re, sys
root = pathlib.Path(sys.argv[1]); known = set(re.findall(r'\{"([^"]+)", "', (root / 'Source' / 'Lips.hpp').read_text())); said = set()
for scene in root.glob('Scenes/**/*.cnascene'): said |= set(re.findall(r'(?:^|\\n)talk \w+ [0-9.]+ ([\w-]+)', scene.read_text()))
if len(said) < 100 or said - known: print('no lips for', sorted(said - known), 'of', len(said)); sys.exit(1)
P
# expect <name> <python that is true>, with `world`, `by` (entities by name) and `text` (of a Text) at hand
expect() {
    python3 - "$1.json" "$2" <<'P' || { echo "$1: not so: $2"; exit 1; }
import json, math, sys
world = json.load(open(sys.argv[1])); by = {e['name']: e for e in world['entities']}
def text(name): return by[name]['components']['CNA.Text']['text']
def part(name, kind): return by[name]['components']['LastTram.' + kind]
def near(a, b, metres): return sum((p - q) ** 2 for p, q in zip(by[a]['position'], by[b]['position'])) ** 0.5 < metres
def flat(a, b): p, q = by[a]['position'], by[b]['position']; return ((p[0] - q[0]) ** 2 + (p[2] - q[2]) ** 2) ** 0.5
def turned(q, v):
    x, y, z, w = q; ux, uy, uz = v; cx, cy, cz = y * uz - z * uy, z * ux - x * uz, x * uy - y * ux
    return (ux + 2 * (w * cx + y * cz - z * cy), uy + 2 * (w * cy + z * cx - x * cz), uz + 2 * (w * cz + x * cy - y * cx))
def rides(who, car):
    """Whether somebody on a seat looks the way the car does: a figure looks along +Z, a car along -Z."""
    return sum(a * b for a, b in zip(turned(by[who]['rotation'], (0, 0, 1)), turned(by[car]['rotation'], (0, 0, -1)))) > 0.95
sys.exit(0 if eval(sys.argv[2]) else 1)
P
}

play ride Scenes/FreeRide.cnascene 600 '5 +W'
play drive Scenes/Dev/M1drive.cnascene 480 $'20 +U\n24 -U'
play fight Scenes/Dev/M1fight.cnascene 900 ''
play back Scenes/Dev/M1back.cnascene 2700 '10 +W'
play country Scenes/Country.cnascene 480 $'30 +U\n34 -U\n60 +W'
# All of the mission's lines in one go: Enter leaves each line that is spoken, E gets into the car, and what needs skill is done by the scene.
play whole Scenes/Dev/M1whole.cnascene 3000 "$(for f in $(seq 10 12 2990); do echo "$f +Enter"; echo "$((f + 2)) -Enter"; echo "$((f + 4)) +U"; echo "$((f + 6)) -U"; done)"
play second Scenes/Dev/M2whole.cnascene 3600 "$(for f in $(seq 10 12 3590); do echo "$f +Enter"; echo "$((f + 2)) -Enter"; echo "$((f + 4)) +U"; echo "$((f + 6)) -U"; done)"
played ride drive fight back country whole second
# The chapters after those, each by itself in the same way, and the Blue Heron before two of them. Not all at once: the
# machine has other work.
keys="$(for f in $(seq 10 12 7190); do echo "$f +Enter"; echo "$((f + 2)) -Enter"; echo "$((f + 4)) +U"; echo "$((f + 6)) -U"; done)"
play bar3 Scenes/Dev/Bar3whole.cnascene 3000 "$keys"
play bar7 Scenes/Dev/Bar7whole.cnascene 3000 "$keys"
play third Scenes/Dev/M3whole.cnascene 5400 "$keys"
play fourth Scenes/Dev/M4whole.cnascene 3000 "$keys"
played bar3 bar7 third fourth
play fifth Scenes/Dev/M5whole.cnascene 7200 "$keys"
play sixth Scenes/Dev/M6whole.cnascene 5400 "$keys"
play seventh Scenes/Dev/M7whole.cnascene 4000 "$keys"
# The race as it is played, but for the player, who gets into the car and then sits: the others must go round the lake.
play carshot Scenes/Dev/CarShot.cnascene 600 ''
play tramshot Scenes/Dev/TramShot.cnascene 600 ''
play tutorial Scenes/Dev/Tutorialwhole.cnascene 7200 "$keys"
play tale Scenes/Dev/Tale3whole.cnascene 1500 "$keys"
play race Scenes/Mission4.cnascene 3600 "$(for f in $(seq 10 12 400); do echo "$f +Enter"; echo "$((f + 2)) -Enter"; echo "$((f + 4)) +U"; echo "$((f + 6)) -U"; done)"
played fifth sixth seventh carshot tramshot tutorial tale race
play deck Scenes/Dev/Deck.cnascene 240 '30 +W'
play blast Scenes/Dev/Blast.cnascene 420 ''
play arrest Scenes/Dev/Arrest.cnascene 420 ''
play doctor Scenes/Dev/Doctor.cnascene 120 $'60 +U\n64 -U'
play pump Scenes/Dev/Pump.cnascene 120 $'60 +U\n64 -U'
play mob Scenes/Dev/Mob.cnascene 600 ''
play patrols Scenes/Dev/Patrols.cnascene 300 ''
played deck blast arrest doctor pump mob patrols
play loot Scenes/Dev/Loot.cnascene 120 $'60 +U\n64 -U'
play talk Scenes/Dev/Talk.cnascene 220 $'60 +U\n64 -U'
play ask Scenes/Dev/Talk.cnascene 460 $'60 +U\n64 -U\n300 +D2\n304 -D2'
play askcop Scenes/Dev/AskCop.cnascene 460 $'60 +U\n64 -U\n300 +D3\n304 -D3'
play padask Scenes/Dev/Talk.cnascene 460 $'60 +PadX\n64 -PadX\n300 +PadDPadRight\n304 -PadDPadRight'
play paddrive Scenes/Dev/Gears.cnascene 420 $'60 %PadRightTrigger,1\n60 %PadLeftY,-0.6'
play downpour Scenes/Dev/Downpour.cnascene 200 ''
play taxi Scenes/Dev/Taxi.cnascene 900 ''
play driveby Scenes/Dev/DriveBy.cnascene 300 $'60 +F\n240 -F'
played loot talk ask askcop padask paddrive downpour driveby taxi
play taxiwhole Scenes/Dev/TaxiWhole.cnascene 1200 ''
play tunneltown Scenes/Dev/TunnelTown.cnascene 3000 ''
play bridgetown Scenes/Dev/BridgeTown.cnascene 2400 ''
play tunnelplayer Scenes/Dev/TunnelPlayer.cnascene 1100 '40 +W'
played taxiwhole tunneltown bridgetown tunnelplayer
play lock Scenes/Dev/Lock.cnascene 560 '30 +U'
play clock Scenes/Dev/Clock.cnascene 300 ''
play dooropen Scenes/Dev/Rooms.cnascene 130 $'60 +U\n64 -U'
play roomin Scenes/Dev/Rooms.cnascene 230 $'60 +U\n64 -U'
play roomout Scenes/Dev/Rooms.cnascene 420 $'60 +U\n64 -U\n240 +U\n244 -U'
play dent Scenes/Dev/Dent.cnascene 420 '40 +W'
play intro Scenes/Intro.cnascene 420 ''
play extreme Scenes/FreeRideExtreme.cnascene 300 ''
play gears Scenes/Dev/Gears.cnascene 420 $'30 +G\n34 -G\n60 +W'
played lock gears clock intro extreme dent dooropen roomin roomout

# A free ride: one walks, the town fills with cars and people, and nobody is hurt by standing about.
expect ride "sum('LastTram.Car' in e['components'] for e in world['entities']) >= 12"
expect ride "sum('LastTram.Person' in e['components'] for e in world['entities']) >= 12"
# It begins with the street before one: straight on, along the shops, is thirty metres of pavement and more.
expect ride "part('Emil', 'Person')['health'] == 100 and by['Emil']['position'][0] < 106 and abs(by['Emil']['position'][1]) < 0.3 and 290 < by['Emil']['position'][2] < 297"
expect ride "any(part(e['name'], 'RailCar')['line'] == 'tram' and e['position'][1] > -1 for e in world['entities'] if 'LastTram.RailCar' in e['components'])"

# The first mission from where one is to get into the car: one does, the two get in too, and Rourke's men come after.
expect drive "part('Start', 'Car')['driver'] == 'Player' and part('Chaser', 'Car')['driver'] == 'Chase'"
expect drive "text('HudGoal').startswith('Drive to the Blue Heron')"
expect drive "near('Nico', 'Start', 2.5) and near('Leo', 'Start', 2.5) and near('G1', 'Chaser', 2.5)"
expect drive "by['Chaser']['position'][2] > 180"
# Whoever sits in a car looks ahead, whichever way they looked when they got in.
expect drive "rides('Emil', 'Start') and rides('Nico', 'Start') and rides('Leo', 'Start') and rides('G1', 'Chaser')"

# Its fight: weapons are handed out, and those who were told to fight do.
expect fight "part('Emil', 'Person')['arm'] == 'Pistol' and part('Nico', 'Person')['arm'] == 'Pistol' and part('Leo', 'Person')['arm'] == 'Shotgun'"
expect fight "min(part(n, 'Person')['health'] for n in ('G1', 'G2', 'T3', 'T4', 'Nico', 'Leo', 'Emil')) < 100"
expect fight "text('HudGoal').startswith('Rourke')"

# Its end: back in the yard the last scene is played, one is paid, the chapter counts, and all of it is saved.
expect back "by['DoneMenu']['active'] and text('HudMoney') == '\$ 50'"
python3 -c "
import json, sys
saved = json.load(open('back-save/save.json'))['values']; settings = json.load(open('back-save/settings.json'))['values']
sys.exit(0 if saved.get('money') == 50 and saved.get('chapter') == 1 and settings.get('chapter') == 1 else 1)" || { echo "back: what was saved is not what was earned"; cat back-save/*.json; exit 1; }
# The whole mission, by itself: every line of it was run to the last, it was paid for, and it counts as done. (Enter then
# goes on from the menu into a new game, so it is what was saved that tells.)
python3 -c "
import json, sys
saved = json.load(open('whole-save/save.json'))['values']
sys.exit(0 if saved.get('money') == 50 and saved.get('chapter') == 1 else 1)" || { echo "whole: the mission did not come to its end"; cat whole-save/save.json; exit 1; }

# The second mission, by itself: three calls, a fight, and thirty dollars for the morning on top of what was collected.
python3 -c "
import json, sys
saved = json.load(open('second-save/save.json'))['values']
sys.exit(0 if saved.get('money') == 160 and saved.get('chapter') == 2 else 1)" || { echo "second: the mission did not come to its end"; cat second-save/save.json; exit 1; }

# The country: the ground carries one, the car that stands there is got into and driven along the road.
expect country "part('Start', 'Car')['driver'] == 'Player' and by['Start']['position'][1] > 1.0 and abs(by['Start']['position'][1] - by['Emil']['position'][1]) < 2.0"
expect country "sum(e['name'].startswith('Ground') for e in world['entities']) > 200"
# Out there people have somewhere to go: one of the village has left where the scene put her.
expect country "(lambda was, now: sum((a - b) ** 2 for a, b in zip(was, now)) ** 0.5 > 3.0)(next(e for e in __import__('json').load(open('$root/Scenes/Land.cnascene'))['entities'] if e['name'] == 'Walker 0')['components']['CNA.Transform']['position'], by['Walker 0']['position'])"

# saved <name> <python that is true of `saved`, the values of the saved game>
saved() {
    python3 -c "
import json, sys
saved = json.load(open('$1-save/save.json'))['values']
sys.exit(0 if ($2) else 1)" || { echo "$1: what was saved is not so: $2"; cat "$1-save/save.json"; exit 1; }
}
# The Blue Heron: one talks to the boss and to Old Hobbs, is armed, and leaves by the back door.
saved bar3 "saved.get('left') is True and saved.get('arm4') == 14 and saved.get('checkpoint') == 'armed'"
saved bar7 "saved.get('left') is True and saved.get('arm5', 0) >= 200"
# Chapters three to seven came to their ends and were paid for; each goes on to what follows it.
saved third "saved.get('money') == 120 and saved.get('chapter') == 3 and saved.get('scene') == 'Scenes/Bar4.cnascene'"
saved fourth "saved.get('money') == 200 and saved.get('chapter') == 4 and saved.get('place') == 1"
saved fifth "saved.get('money') == 150 and saved.get('chapter') == 5"
saved sixth "saved.get('money') == 300 and saved.get('chapter') == 6 and saved.get('scene') in ('Scenes/Tale7.cnascene', 'Scenes/Bar7.cnascene')"
saved seventh "saved.get('chapter') == 7"
# A car is no armour: who sits in one that is shot at is hurt, and so is the car.
expect carshot "part('Emil', 'Person')['health'] < 100 and part('Start', 'Car')['health'] < 100"
# Nor is a streetcar: of those who ride in one that is shot at, the one who plays or somebody on a bench, one at least is hurt.
expect tramshot "by['Emil']['position'][1] > 0.6 and any('LastTram.Person' in e['components'] and 0.6 < e['position'][1] < 1.1 and e['components']['LastTram.Person']['health'] < 100 for e in world['entities'])"
# The tutorial was gone through to its last line; and what is told between the chapters was told.
saved tutorial "saved.get('taught') is True"
saved tale "saved.get('told') is True"
# The race: the fastest of the others is a kilometre on after three quarters of a minute, whole, and still on the road;
# the player, who has not moved, is told that they are last.
expect race "part('R1', 'Car')['driver'] == 'Script' and part('R1', 'Car')['health'] == 100"
expect race "sum((a - b) ** 2 for a, b in zip(by['R1']['position'], by['Start']['position'])) ** 0.5 > 700"
expect race "text('HudWanted').startswith('PLACE  4 / 4')"
# The track of the elevated carries whoever walks along it: one does not fall through to the street.
expect deck "by['Emil']['position'][1] > 6.0"
# A car that is shot to pieces burns and goes up, and it is thrown by it; who stands twenty metres off is not hurt.
# Whoever is struck down falls by his weight and stays lying: near to where he stood, on what is below him, and dead.
play falls Scenes/Dev/Falls.cnascene 400 ''
play thrown Scenes/Dev/Thrown.cnascene 420 ''
play rundown Scenes/Dev/RunDown.cnascene 480 '20 +W'
played falls thrown rundown
expect falls "all(part(f'Struck{k}', 'Person')['health'] == 0 and -0.05 < by[f'Struck{k}']['position'][1] < 1.2 for k in range(6))"
expect falls "all(0.3 < flat(f'Struck{k}', 'Crate' if k == 4 else 'Wall' if k == 3 else 'Landing' if k == 2 else 'Struck0') < 3.5 for k in (1, 2, 3, 4, 5)) and by['Struck2']['position'][1] > 0.9"
expect thrown "all(part(f'Thrown{k}', 'Person')['health'] == 0 and 0.0 < by[f'Thrown{k}']['position'][1] < 0.3 and 1.0 < ((by[f'Thrown{k}']['position'][0] - x) ** 2 + (by[f'Thrown{k}']['position'][2] - z) ** 2) ** 0.5 < 12.0 for k, x, z in ((0, 105.6, 292.0), (1, 109.6, 291.8)))"
expect rundown "part('Struck', 'Person')['health'] == 0 and 64 < by['Struck']['position'][0] < 80 and abs(by['Struck']['position'][1]) < 0.2"
expect blast "part('Target', 'Car')['health'] <= -100 and part('Emil', 'Person')['health'] == 100"
# An arrest in a free ride: fifty dollars, what one carried, and one stands before the precinct.
expect arrest "text('HudMoney') == '\$ 30' and text('HudWanted') == '' and part('Emil', 'Person')['arm'] == 'Fists' and by['Emil']['position'][0] > 250"
# Money buys a doctor on foot and petrol at the wheel.
expect doctor "part('Emil', 'Person')['health'] == 100 and text('HudMoney') != '\$ 100'"
expect pump "part('Start', 'Car')['fuel'] > 49 and text('HudMoney') == '\$ 95'"
# The town's gangsters: one is hit, both are after whoever did it, and they have drawn.
expect mob "part('Mobster', 'Person')['faction'] == 'Rivals' and part('Mobster 2', 'Person')['faction'] == 'Rivals' and part('Mobster 2', 'Person')['arm'] in ('Pistol', 'Tommy')"
# A dead man's gun is taken, with what was in it; somebody in the street answers when spoken to; and out of a car one shoots.
expect loot "part('Emil', 'Person')['arm'] == 'Pistol' and part('Emil', 'Person')['spare'] >= 14 and part('Mobster', 'Person')['arm'] == 'None'"
expect talk "text('Subtitle').startswith('Passer-by:') and text('HudAsk').startswith('[1]')"
# Asked for the way, he says it and an arrow points there; an officer who is asked for a gun shows one nothing.
expect ask "text('Subtitle').startswith('Passer-by:  You want Voss') and text('HudDistance').endswith(' m')"
expect askcop "text('Subtitle').startswith('Officer:  I shall forget') and text('HudDistance') == ''"
# The same on a gamepad, which is named where the keys were: the D-pad asks, and does nothing else then; the triggers drive,
# whatever the stick that steers says of forwards and back.
expect padask "text('Subtitle').startswith('Passer-by:  You want Voss') and text('HudDistance').endswith(' m')"
expect paddrive "by['Start']['position'][0] > 150 and part('Start', 'Car')['driver'] == 'Player'"
# In the rain most of those in the street have an umbrella up, and some have forgotten it.
expect downpour "2 <= sum(e['name'] == 'Umbrella' and e['active'] and 114 < e['position'][0] < 128 and 290 < e['position'][2] < 295 for e in world['entities']) <= 5"
# A cab in a free ride is hailed.
expect taxi "text('HudGoal').startswith('A fare:') and part('Start', 'Car')['driver'] == 'Player'"
expect driveby "part('Mark', 'Person')['health'] < 100 and part('Start', 'Car')['driver'] == 'Player'"
# The fare was taken aboard, brought where they wanted to go, and paid.
expect taxiwhole "text('HudMoney') != '\$ 0' and not text('HudGoal').startswith('A fare') and not text('HudGoal').startswith('Your fare')"
# The town's own driving goes under the river and comes up on the island; and it goes up on to the iron bridge, which rises.
saved tunneltown "saved.get('through') is True"
expect tunneltown "by['Start']['position'][0] > $(python3 -c "import sys; sys.path.insert(0, '$root/Tools'); from kit import city; print(city.walls(city.TUNNEL[0])[1])") and abs(by['Start']['position'][1]) < 0.6 and part('Start', 'Car')['health'] > 80"
saved bridgetown "saved.get('over') is True"
expect bridgetown "by['Start']['position'][1] > 1.5 and part('Start', 'Car')['health'] > 80"
# Whoever plays drives in at one end of the tunnel with the foot down and is out at the other, on the island, whole.
expect tunnelplayer "by['Start']['position'][0] > $(python3 -c "import sys; sys.path.insert(0, '$root/Tools'); from kit import city; print(city.street_x(city.TUNNEL[0] + 2))") and by['Start']['position'][1] > -1.0 and part('Start', 'Car')['health'] > 50 and part('Emil', 'Person')['health'] == 100"
# A car that is shut is forced open by holding the key, and then one sits in it; gears changed by hand stay in the first.
expect lock "part('Start', 'Car')['driver'] == 'Player' and part('Start', 'Car')['locked'] is False"
expect gears "text('HudGear') == '1.' and by['Start']['position'][0] > 128"
# A watch that runs out ends what it was set for; the intro plays; and the other free ride says what there is to do.
expect clock "by['FailedMenu']['active'] and text('FailedWhy') == 'Too late.'"
expect intro "text('HudTitle') == 'Port Merrow, 1931'"
expect extreme "text('HudGoal').startswith('Free Ride Extreme.') and 'Fares' in text('HudGoal')"
# A car that runs into a wall is pushed in, and shows it.
expect dent "part('Start', 'Car')['dented'] > 0.05 and part('Start', 'Car')['health'] < 100"
# Through the door of the hospital one stands in its room, deep under the house, where the sister is; and through the room's door in the street again.
expect dooropen "by['Emil']['position'][1] > -1 and min((e for e in world['entities'] if e['name'] == 'Leaf'), key=lambda e: math.dist(e['position'], by['Emil']['position']))['rotation'][1] > 0.4"
expect roomin "by['Emil']['position'][1] < -30 and near('Emil', 'Sister', 8) and part('Emil', 'Person')['health'] == 100"
expect roomout "-1 < by['Emil']['position'][1] < 2"
# Two officers to a car of the police.
expect patrols "sum(1 for e in world['entities'] if e['components'].get('LastTram.Car', {}).get('driver') == 'Police') >= 1"
expect patrols "sum(1 for e in world['entities'] if e['components'].get('LastTram.Person', {}).get('faction') == 'Police') == 2 * sum(1 for e in world['entities'] if e['components'].get('LastTram.Car', {}).get('driver') == 'Police')"
# The law is where its officers are: a car taken behind an officer's back is nobody's business, before his eyes it is.
play unseen Scenes/Dev/Unseen.cnascene 560 '30 +U'
play seen Scenes/Dev/Seen.cnascene 560 '30 +U'
play outrun Scenes/Dev/Outrun.cnascene 600 '40 +W'
play push Scenes/Dev/Push.cnascene 480 ''
play round Scenes/Dev/Round.cnascene 1500 ''
play wheel Scenes/Dev/Wheel.cnascene 400 ''
play horn Scenes/Dev/Gears.cnascene 70 '60 +K'
play quarter Scenes/Dev/Quarter.cnascene 300 '20 +W'
play nowheels Scenes/Dev/NoWheels.cnascene 480 '90 +W'
play green Scenes/Dev/Green.cnascene 1500 ''
play hornaside Scenes/Dev/HornAside.cnascene 200 '90 +K'
play outside Scenes/Dev/Outside.cnascene 300 ''
play redlight Scenes/Dev/RedLight.cnascene 900 '420 +W'
play glass Scenes/Dev/Glass.cnascene 120 ''
play enter Scenes/Dev/Enter.cnascene 80 $'30 +U\n34 -U'
play entered Scenes/Dev/Enter.cnascene 180 $'30 +U\n34 -U'
play pullout Scenes/Dev/PullOut.cnascene 300 $'30 +U\n34 -U'
play pullmob Scenes/Dev/PullMob.cnascene 300 $'30 +U\n34 -U'
play pullback Scenes/Dev/PullBack.cnascene 300 $'30 +U\n34 -U'
play wonback Scenes/Dev/PullBack.cnascene 1600 $'30 +U\n34 -U\n260 +S'
play gotaway Scenes/Dev/PullBack.cnascene 480 $'30 +U\n34 -U\n112 +W'
play stepped Scenes/Dev/Enter.cnascene 290 $'30 +U\n34 -U\n200 +U\n204 -U'
play east Scenes/Dev/East.cnascene 6000 ''
play waits Scenes/Dev/Crossing.cnascene 960 ''
play goes Scenes/Dev/Crossing.cnascene 2100 ''
play sunday Scenes/Dev/NoTrain.cnascene 960 ''
play dry Scenes/Dev/Dry.cnascene 420 $'10 +W\n300 -W\n300 +Space'
play rain Scenes/Dev/Rain.cnascene 420 $'10 +W\n300 -W\n300 +Space'
play shower Scenes/Dev/Shower.cnascene 1500 ''
play wheat Scenes/Dev/Wheat.cnascene 200 $'30 +W\n190 -W'
play flock Scenes/Dev/Flock.cnascene 400 '10 +W'
play landed Scenes/Dev/Flock.cnascene 2700 $'10 +W\n330 -W\n335 +S\n900 -S'
play yard Scenes/Dev/Yard.cnascene 300 ''
play herd Scenes/Dev/Herd.cnascene 420 ''
play fenced Scenes/Dev/Fenced.cnascene 420 '20 +W'
play fence Scenes/Dev/Fence.cnascene 330 '30 +W'
play gunmen Scenes/Dev/Gunmen.cnascene 900 ''
play lawshoots Scenes/Dev/LawShoots.cnascene 600 ''
play overtake Scenes/Dev/Overtake.cnascene 900 ''
play called Scenes/Dev/Called.cnascene 780 ''
play came Scenes/Dev/Called.cnascene 2650 ''
play bends Scenes/Dev/Pad.cnascene 290 $'20 +W\n200 -W\n200 +A'
play lake Scenes/Dev/Lake.cnascene 420 '20 +W'
play merrow Scenes/Dev/Merrow.cnascene 300 ''
play stops Scenes/Dev/Pad.cnascene 290 $'20 +W\n200 -W\n200 +S'
played unseen seen outrun push round wheel horn quarter nowheels green hornaside outside redlight glass east waits goes sunday wheat flock landed yard herd fenced fence gunmen lawshoots called came bends stops lake merrow overtake dry rain shower enter entered stepped pullout pullmob pullback wonback gotaway
# Beasts: all pigeons of a flock go up when somebody runs at them, and are down again when he has gone; the dog of the farm
# comes to see who it is; and cows run from a shot, but not out of their pasture.
expect flock "sum(by[f'Pigeon 0 {k}']['position'][1] > 3 for k in range(8)) == 8 and all(by[f'Pigeon 1 {k}']['position'][1] < 1 for k in range(8))"
expect landed "sum(by[f'Pigeon 0 {k}']['position'][1] < 0.5 for k in range(8)) == 8 and flat('Emil', 'Pigeon 0 0') > 9"
expect yard "flat('Emil', 'Dog 0') < 3"
# A car that begins with its back to whom it is after turns round between the houses, goes past what is parked there
# and comes up to them; he who sits beside its driver fires on the way, and so does an officer who was told to.
expect gunmen "part('Start', 'Car')['health'] < 100 and part('Chaser', 'Car')['health'] > 80 and flat('Chaser', 'Start') < 12"
expect lawshoots "part('C2', 'Person')['arm'] == 'Pistol' and part('Start', 'Car')['health'] < 100 and part('Law', 'Car')['health'] > 80 and flat('Law', 'Start') < 12"
# Who races goes past a slower car, and neither is the worse for it.
expect overtake "by['Quick']['position'][2] - by['Slow']['position'][2] > 60 and part('Quick', 'Car')['health'] == 100 and part('Slow', 'Car')['health'] == 100"
# A fence stops whoever walks; a car takes one span of it out, whose post stands, and goes on inside.
expect fenced "by['Emil']['position'][0] < 1155 and not [e for e in world['entities'] if e['name'] == 'Splinter']"
expect fence "by['Rammer']['position'][2] < -730 and 4 <= len([e for e in world['entities'] if e['name'] == 'Splinter']) <= 12"
expect herd "min(flat('Emil', f'Cow {k}') for k in range(4)) > 9 and all(flat('Emil', f'Cow {k}') < 45 for k in range(8))"
# Whoever sat at the wheel is out of the car and gone, and the car is the player's; two of the mob do not run, and make him pay for it.
expect pullout "part('Start', 'Car')['driver'] == 'Player' and part('Rider0', 'Person')['mind'] == 'Flee' and abs(by['Rider0']['position'][0] - 129.5) + abs(by['Rider0']['position'][2] - 289.7) > 6"
expect pullmob "part('Rider0', 'Person')['mind'] == 'Attack' and part('Rider1', 'Person')['mind'] == 'Attack' and part('Emil', 'Person')['health'] < 100"
# And one who will not have it has the thief out of the car again. Who runs from him then loses it, and he drives on past what stands before it;
# who puts his foot down in time has the car, and leaves him standing in the road.
expect pullback "part('Start', 'Car')['driver'] == 'None' and part('Rider0', 'Person')['mind'] == 'Attack' and part('Emil', 'Person')['health'] < 100 and by['Emil']['position'][1] < 0.3"
expect wonback "part('Start', 'Car')['driver'] == 'Traffic' and by['Start']['position'][0] > 160 and part('Emil', 'Person')['health'] > 50"
expect gotaway "part('Start', 'Car')['driver'] == 'Player' and by['Start']['position'][0] - by['Rider0']['position'][0] > 20 and part('Rider0', 'Person')['mind'] == 'Stand'"
# Into a car by its door: it stands open while one gets in, and the car is in one piece again when one sits; and out of it the same way.
expect enter "by['Leaf L']['active'] or any(e['name'] == 'Leaf L' and e['active'] for e in world['entities'])"
expect entered "part('Start', 'Car')['driver'] == 'Player' and not any(e['name'] in ('Leaf L', 'Leaf R') and e['active'] for e in world['entities'])"
expect stepped "part('Start', 'Car')['driver'] == 'None' and 285 < by['Emil']['position'][2] < 288.9 and not any(e['name'] in ('Leaf L', 'Leaf R') and e['active'] for e in world['entities'])"
# The railway: with a train on the crossing the bell rings, and who drives on Shore Road stands before it; when it is through
# he goes on. Whoever was on the rails is dead, and a car left there lies beside them, the worse for it. On the day of the race no train runs.
expect waits "9.5 < flat('Waits', 'Level Crossing') < 17 and abs(part('Waits', 'Car')['health'] - 100) < 1 and by['Level Crossing']['components']['LastTram.LevelCrossing'] is not None and flat('Goods 2', 'Level Crossing') < 40"
expect goes "flat('Waits', 'Level Crossing') > 40 and part('Waits', 'Car')['health'] > 99 and part('Tramp', 'Person')['health'] <= 0 and part('Stuck', 'Car')['health'] < 60"
expect sunday "flat('Waits', 'Level Crossing') > 25 and by['Goods 0']['position'][1] < -50 and part('Tramp', 'Person')['health'] > 0 and part('Stuck', 'Car')['health'] > 99"
# Rain wets the streets and tyres hold less on them; fair weather is none; a shower comes up by itself.
expect dry "not by['Drops']['active'] and all(e['components']['CNA.Wheel']['grip'] > 0.9 for e in world['entities'] if 'CNA.Wheel' in e['components'])"
expect rain "part('Weather', 'Weather')['wet'] == 1 and part('Weather', 'Weather')['rain'] == 1 and by['Drops']['components']['CNA.ParticleEmitter']['rate'] > 400 and all(e['components']['CNA.Wheel']['grip'] < 2.0 for e in world['entities'] if 'CNA.Wheel' in e['components'])"
expect shower "0.7 < part('Weather', 'Weather')['rain'] < 1 and 0.1 < part('Weather', 'Weather')['wet'] < 0.6"
# Wheat stands all round the car, and lies where it has gone.
expect wheat "len([e for e in world['entities'] if e['name'].startswith('Patch ') and e['active'] and e['scale'][1] > 0.9]) > 25 and len([e for e in world['entities'] if e['name'].startswith('Patch ') and e['active'] and e['components']['CNA.ModelRenderer']['model'] == by['Meadow']['components']['LastTram.Meadow']['laid'] and (e['position'][0] - by['Plough']['position'][0]) ** 2 + (e['position'][2] - by['Plough']['position'][2]) ** 2 < 300]) >= 3"
# East of the channel, where no two blocks are as wide: after a hundred seconds every car that drives is on a street,
# and everybody on foot is on a street or its pavement, none in the middle of a block.
expect east "$(python3 -B "$root/Tools/on_streets.py" "$work/east.json")"
# A car that is shot at is hurt, and the game goes on with its glass in stars (the picture of it was looked at).
expect glass "60 < part('Start', 'Car')['health'] < 100"
# Two seconds after they are told to shoot nobody of the police has come out of the air: where nobody was, nobody is. Half
# a minute later a car is there, one or two and not a precinct, and those who sat in it have gone round it and found him.
police="[e for e in world['entities'] if e['position'][1] > -5 and 'LastTram.Person' in e['components'] and e['components']['LastTram.Person'].get('faction') == 'Police']"
expect called "text('HudWanted') == 'POLICE:  THEY SHOOT' and not [e for e in $police if flat(e['name'], 'Emil') < 100]"
expect came "len($police) in (2, 4) and part('Emil', 'Person')['health'] < 100 and sum(1 for e in $police if math.dist(e['position'], by['Emil']['position']) < 12 and e['components']['LastTram.Person']['mind'] == 'Attack') == 2"
# Whoever drives into the water drowns, on a free ride as well: the lake off its bank, the river from above.
for one in lake merrow; do expect $one "text('FailedWhy') == 'The water closed over the car, and over you.' and part('Emil', 'Person')['health'] <= 0 and part('Start', 'Car')['health'] <= 0"; done
# At forty the wheel hard over turns a car by more than a quarter in a second and a half, and the brakes stop it in nine metres.
expect bends "2 * math.degrees(math.asin(abs(by['Start']['rotation'][1]))) > 60 and by['Start']['position'][1] > -0.1"
expect stops "by['Start']['position'][2] > -26.7"
# Over a crossing against the light where an officer sees it: a fine.
expect redlight "text('HudWanted') == 'POLICE:  A FINE' and by['Start']['position'][0] > 178"
# Out of town: wind and birds and the music of the road; the town and its tunes are not heard.
expect outside "by['Country Sound']['components']['CNA.AudioSource']['volume'] > 0.3 and by['Town Sound']['components']['CNA.AudioSource']['volume'] < 0.05 and by['Music']['components']['CNA.AudioSource']['volume'] > 0.2 and all(by[f'Quarter Music {k}']['components']['CNA.AudioSource']['volume'] == 0 for k in range(6))"
# The horn is what it is for: somebody who stood before the car has stepped aside.
expect hornaside "abs(by['Idler']['position'][2] - 289.72) > 1.2"
# Where a street was never cut through, a car of the town goes another way: it has gone on, and it is not on the walk under the trees.
expect green "$(python3 -c "import sys; sys.path.insert(0, '$root/Tools'); from kit import city; print(f\"abs(by['Mover']['position'][0] - {city.street_x(12) + 30.0}) + abs(by['Mover']['position'][2] - {city.street_z(2)}) > 60 and not ({city.street_x(13) + 7.0} < by['Mover']['position'][0] < {city.street_x(15) - 7.0} and abs(by['Mover']['position'][2] - {city.street_z(2)}) < 7.0)\")")"
# With every wheel shot off the car lies where it is, foot down or not.
expect nowheels "abs(by['Start']['position'][0] - 129.5) < 1.0 and sum(1 for e in world['entities'] if e['name'] == 'Loose Wheel') == 4"
# Out of the Old Town into Downtown: its name is on the screen and its tune comes up as the other dies away.
expect quarter "text('HudQuarter') == 'Downtown' and by['Quarter Music 1']['components']['CNA.AudioSource']['volume'] > 0.1 and by['Quarter Music 0']['components']['CNA.AudioSource']['volume'] < by['Quarter Music 1']['components']['CNA.AudioSource']['volume'] and by['Music']['components']['CNA.AudioSource']['volume'] < 0.2"
# The horn of one's own car sounds as at the wheel, for as long as it is held down.
expect horn "sum(1 for e in world['entities'] if e['name'] == 'Horn' and not e['components']['CNA.AudioSource']['is3D'] and e['components']['CNA.AudioSource']['loop']) == 1"
# A shot at a wheel lets the air out of it, a second one takes it off and sends it down the street; the car is none the worse.
expect wheel "part('Start', 'Car')['health'] == 100 and sum(1 for e in world['entities'] if e['name'] == 'Loose Wheel') == 1"
expect wheel "sorted(round(e['components']['CNA.Wheel']['grip'], 2) for e in world['entities'] if e['name'].startswith('Wheel ') and abs(e['position'][0] - 129.5) < 3 and abs(e['position'][2] - 289.72) < 2) == [0.22, 0.98, 2.7, 2.8]"
expect unseen "text('HudWanted') == '' and part('Start', 'Car')['driver'] == 'Player'"
expect seen "text('HudWanted') == 'POLICE:  ARREST'"
# An officer on foot runs as a man does: a car leaves him behind, and he is not brought to its door.
expect outrun "by['Start']['position'][0] - by['Officer']['position'][0] > 15 and by['Officer']['position'][0] < 170"
# Nor does he push the car he has come up to.
expect push "abs(by['Start']['position'][0] - 129.5) < 0.2 and by['Officer']['position'][0] < 134"
# A car of the town goes round one that was left in its lane, and does not touch it.
expect round "by['Mover']['position'][0] > 135 and abs(by['Left']['position'][0] - 120.0) < 0.3"
# All of the above runs without pictures. With them the models come by another way, and once physics got the town's
# ground without its points: everybody fell through it, and nothing up here saw it. So one ride is drawn, by the
# software renderer on a virtual display: the player and every car stand on the ground.
if command -v xvfb-run > /dev/null; then
    : > drawn.keys
    env -u DISPLAY -u WAYLAND_DISPLAY SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy LIBGL_ALWAYS_SOFTWARE=1 timeout 200 xvfb-run -a -s "-screen 0 640x480x24" \
        "$game" "--project=$root/LastTram.cnaproject" --scene=Scenes/FreeRide.cnascene --lockstep --frames=150 --size=320x180 --input-script=drawn.keys \
        "--save-directory=$work/drawn-save" --dump-world=drawn.json > drawn.log 2>&1 || { echo "drawn: the game failed"; tail -20 drawn.log; exit 1; }
    expect drawn "part('Emil', 'Person')['health'] == 100 and by['Emil']['position'][1] > -0.5 and all(e['position'][1] > -1.0 for e in world['entities'] if 'LastTram.Car' in e['components'])"
else
    echo "no xvfb-run here: nothing was tried with pictures"
fi
echo "Last Tram: a free ride, the tutorial, all seven chapters by themselves, what is told between them, the Blue Heron, the race and the country are right"

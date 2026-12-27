#!/usr/bin/env bash
# Tools/soak.sh: three rides of five minutes each with keys pressed at random, without pictures.
#
# What Tools/verify.sh tries is what somebody thought of. This tries what nobody thought of: the keys of the game in
# any order, in the town by day, by night and in the country, with every crowd on MANY. The game has to live through
# it: no crash, no error or warning in its log, and nobody and nothing that has a body fallen out of the world.
# The keys are the same every time, so what it finds can be found again.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
game="$root/build/LastTram"
work="$root/build/soak"
rm -rf "$work"; mkdir -p "$work"; cd "$work"

python3 - <<'EOF'
import random
keys = ['W', 'W', 'W', 'A', 'D', 'S', 'U', 'U', 'K', 'H', 'F', 'Space', 'Q', 'G', 'B', 'V', 'Tab', 'LeftShift', 'F5', 'MouseLeft', 'R']
taps = ('U', 'Tab', 'H', 'G', 'B', 'V', 'F5', 'R', 'Q')      # Pressed and let go at once; the others are held until they come up again.
for seed in (1, 2, 3):
    rng = random.Random(seed); lines = []; frame = 30; down = set()
    while frame < 17800:
        key = rng.choice(keys)
        if key in down: lines.append(f'{frame} -{key}'); down.discard(key)
        else:
            lines.append(f'{frame} +{key}'); down.add(key)
            if key in taps: lines.append(f'{frame + 4} -{key}'); down.discard(key)
        frame += rng.randint(8, 70)
    open(f'keys{seed}.txt', 'w').write('\n'.join(lines) + '\n')
EOF

# ride <number> <scene>: false when something was wrong with it, after saying what
ride() {
    mkdir -p "save$1"
    echo '{"version": 1, "values": {"rideCars": 3, "rideWalkers": 3, "ridePolice": 3, "rideMob": 3}}' > "save$1/settings.json"
    env -u DISPLAY -u WAYLAND_DISPLAY SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy timeout 600 "$game" "--project=$root/LastTram.cnaproject" \
        "--scene=Scenes/$2.cnascene" --headless --lockstep --frames=18000 "--input-script=keys$1.txt" "--save-directory=$work/save$1" \
        "--dump-world=world$1.json" > "run$1.log" 2>&1 || { echo "$2: the game did not live through it"; tail -20 "run$1.log"; return 1; }
    if grep -E '\[error\]|\[warn\]|ERROR' "run$1.log" > "said$1.txt"; then echo "$2: the game complained"; sort "said$1.txt" | uniq -c | sort -rn | head -10; return 1; fi
    python3 - "$1" "$2" <<'EOF' || return 1
import json, sys
world = json.load(open(f'world{sys.argv[1]}.json'))
fallen = [(e['name'], [round(v) for v in e['position']]) for e in world['entities']
          if e['position'][1] < -60 and any(c in e['components'] for c in ('CNA.RigidBody', 'LastTram.Person', 'LastTram.Car'))]
if fallen: sys.exit(f'{sys.argv[2]}: fallen out of the world: {fallen[:8]}')
EOF
}
# At the same time: each is a process of its own and uses one core.
ride 1 FreeRide & one=$!
ride 2 FreeRideNight & two=$!
ride 3 Country & three=$!
well=0
for run in "$one" "$two" "$three"; do wait "$run" || well=1; done
[[ "$well" == 0 ]] || exit 1
echo "Last Tram: three rides of five minutes with keys at random, and nothing went wrong"

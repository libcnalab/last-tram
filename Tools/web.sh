#!/usr/bin/env bash
# Tools/web.sh DIRECTORY: the game as a web page, for any web server.
#
# Needs CNA Studio's SDK for the web (`cmake --build build --target cna-game-sdk-web` there; CNA_WEB_SDK names it when
# it is not in ../cna-studio), Emscripten (EMSDK, else ~/emsdk), ffmpeg and Pillow. It works in build-probe.
# To try the page: python3 -m http.server --directory DIRECTORY, and node Tools/web.mjs for a look without a window.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
out="$(mkdir -p "$1" && cd "$1" && pwd)"
sdk="$(cd "${CNA_WEB_SDK:-$root/../cna-studio/build/sdk-web}" && pwd)"
emsdk="${EMSDK:-$HOME/emsdk}"
export BINARYEN_CORES=4      # Its optimiser would take every core there is.
data="$root/build-probe/web-data"

python3 -B "$root/Tools/web_data.py" "$data"
cmake -S "$data" -B "$root/build-probe/web" -G Ninja -DCMAKE_BUILD_TYPE=Release \
    "-DCMAKE_TOOLCHAIN_FILE=$emsdk/upstream/emscripten/cmake/Modules/Platform/Emscripten.cmake" \
    "-DCMAKE_FIND_ROOT_PATH=$sdk" "-DCMAKE_PREFIX_PATH=$sdk" -DCMAKE_CXX_COMPILER_LAUNCHER=ccache > "$root/build-probe/web-configure.log"
cmake --build "$root/build-probe/web" --parallel 4 > "$root/build-probe/web-build.log" || { tail -40 "$root/build-probe/web-build.log"; exit 1; }
cmake --install "$root/build-probe/web" --prefix "$out" > /dev/null

# The page asks before it loads: it is a lot to load, and a browser lets a page be heard only once somebody has clicked in it.
python3 - "$out" <<'EOF'
import os, pathlib, re, sys
out = pathlib.Path(sys.argv[1]); page = out / 'index.html'; text = page.read_text()
size = sum(os.path.getsize(out / f'index.{part}') for part in ('data', 'wasm', 'js')) / 1048576
script = re.search(r'<script[^>]*\bsrc="?index\.js"?[^>]*></script>', text)
if not script: sys.exit('the page has no script to put off: Tools/web.sh and the page of the SDK no longer fit each other')
begin = '''<style>canvas:focus{outline:none}#play{position:fixed;inset:0;display:grid;place-items:center;background:#0b0a09;color:#e9dcc0;font-family:Georgia,serif;text-align:center;z-index:9}
#play h1{font-size:clamp(2.6rem,8vw,5.5rem);letter-spacing:.12em;color:#d6ac5c;margin:0 0 .4rem;font-weight:400}#play p{margin:.3rem 0;opacity:.8}
#play button{margin:1.8rem 0 1.2rem;padding:.8rem 3rem;font:inherit;font-size:1.3rem;letter-spacing:.15em;color:#0b0a09;background:#d6ac5c;border:0;cursor:pointer}
#play button:hover,#play button:focus{background:#f0c878}#play small{opacity:.6;line-height:1.7}</style>
<div id="play"><div><h1>LAST TRAM</h1><p>Port Merrow &middot; 1931</p><button autofocus>PLAY</button>
<p><small>%d MB to load. For a computer with a keyboard and a mouse; tried in Chrome.<br>W A S D and the mouse to go, right button or U to use, Tab for the map, Escape to stop.</small></p></div></div>
<script>document.querySelector('#play button').addEventListener('click',function(){document.getElementById('play').remove();document.getElementById('canvas').focus();
var s=document.createElement('script');s.src='index.js';document.body.appendChild(s)});if(new URLSearchParams(location.search).has('play'))document.querySelector('#play button').click()</script>''' % round(size)
text = text.replace(script.group(0), begin).replace('<title>LastTram</title>', '<title>Last Tram</title>')
page.write_text(text); print(f'the page: {size:.0f} MB, in {out}')
EOF

#!/usr/bin/env bash
# Tools/package.sh [linux] [windows] [web]: what one gives to whoever wants to play, in dist. Without a word, all three.
#
#   dist/LastTram-linux-x86_64.tar.xz    a directory that runs where it is unpacked
#   dist/LastTram-windows-x64.zip        the same for Windows
#   dist/web                             the page, for a web server: see Tools/web.sh
#
# Linux needs the game to be built in build; Windows the SDK that `cna-game-sdk-windows` makes in CNA Studio, and MinGW.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
what="${*:-linux windows web}"
# In memory where there is any: it is written once more into the archive, and then it is gone.
stage="$(mktemp -d "$([ -w /dev/shm ] && echo /dev/shm || echo "${TMPDIR:-/tmp}")/last-tram.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
mkdir -p "$root/dist"

# What goes with the game into every directory: how it is played, and whose work is in it.
papers()
{
    python3 -B "$root/Tools/readme_txt.py" "$root/README.md" "$2" > "$1/README.txt"
    cp "$root/docs/SOURCES.md" "$1/Licenses/SOURCES.md"
    rm -f "$1/Assets/Fonts/OFL.txt.cnaasset"
    # Scenes that only try things do not belong to it, and nothing may point back to where it was built.
    [ ! -e "$1/Scenes/Dev" ] || { echo "Scenes/Dev is in the package" >&2; exit 1; }
}

if [[ " $what " == *" linux "* ]]; then
    dir="$stage/LastTram"
    cmake --install "$root/build" --prefix "$dir" --strip > /dev/null
    papers "$dir" linux
    cat > "$dir/add-to-menu.sh" <<'EOF'
#!/bin/sh
# Puts Last Tram among the programs of this desktop, for you alone; with --remove, takes it out again.
here="$(cd "$(dirname "$0")" && pwd)"
file="${XDG_DATA_HOME:-$HOME/.local/share}/applications/last-tram.desktop"
if [ "$1" = "--remove" ]; then rm -f "$file"; echo "Last Tram is out of the menu."; exit 0; fi
mkdir -p "$(dirname "$file")"
cat > "$file" <<ENTRY
[Desktop Entry]
Type=Application
Name=Last Tram
GenericName=Gangster game
Comment=A story of Port Merrow, 1931
Exec="$here/LastTram"
Path=$here
Icon=$here/Icon.png
Terminal=false
Categories=Game;ActionGame;AdventureGame;
ENTRY
echo "Last Tram is in the menu. Should you move this directory, run this again."
EOF
    chmod +x "$dir/add-to-menu.sh"
    tar -C "$stage" --owner=0 --group=0 --sort=name -cf - LastTram | xz -T4 -6 > "$root/dist/LastTram-linux-x86_64.tar.xz"
    rm -rf "$dir"
    echo "dist/LastTram-linux-x86_64.tar.xz: $(du -m "$root/dist/LastTram-linux-x86_64.tar.xz" | cut -f1) MB"
fi

if [[ " $what " == *" windows "* ]]; then
    sdk="$(cd "${CNA_WINDOWS_SDK:-$root/../cna-studio/build/sdk-windows}" && pwd)"; dir="$stage/LastTram"
    cmake -S "$root" -B "$root/build-probe/windows" -G Ninja -DCMAKE_BUILD_TYPE=Release "-DCMAKE_TOOLCHAIN_FILE=$sdk/lib/cmake/CnaGameplay/windows.cmake" \
        "-DCMAKE_PREFIX_PATH=$sdk" -DCMAKE_CXX_COMPILER_LAUNCHER=ccache > "$root/build-probe/windows-configure.log"
    cmake --build "$root/build-probe/windows" --parallel 4 > "$root/build-probe/windows-build.log" || { tail -40 "$root/build-probe/windows-build.log"; exit 1; }
    cmake --install "$root/build-probe/windows" --prefix "$dir" --strip > /dev/null
    papers "$dir" windows
    sed -i 's/$/\r/' "$dir/README.txt"
    rm -f "$root/dist/LastTram-windows-x64.zip"
    (cd "$stage" && zip -q -r -X -7 "$root/dist/LastTram-windows-x64.zip" LastTram)
    rm -rf "$dir"
    echo "dist/LastTram-windows-x64.zip: $(du -m "$root/dist/LastTram-windows-x64.zip" | cut -f1) MB"
fi

[[ " $what " != *" web "* ]] || "$root/Tools/web.sh" "$root/dist/web"

cmake_minimum_required(VERSION 3.30)
project(LastTram LANGUAGES CXX)

# Last Tram is built with CNA Studio's game SDK. Every .cpp file under Source is part of it.
#
#   cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=<CnaGameplay SDK>
#   cmake --build build --parallel 4
#   cmake --install build --prefix dist --strip   # a directory that runs on its own

find_package(CnaGameplay 0.1 REQUIRED CONFIG)

cna_gameplay_add_game(LastTram TITLE "Last Tram" EXCLUDE Scenes/Dev)      # Scenes/Dev only tries things.

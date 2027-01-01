#!/bin/sh
# Build the firmware. usage: firmware/build.sh <path to a qmk_firmware checkout>
# Needs the qmk command and an ARM compiler: https://docs.qmk.fm/newbs_getting_started
set -e
here="$(cd "$(dirname "$0")" && pwd)"
qmk_home="${1:?usage: firmware/build.sh <path to qmk_firmware>}"
mkdir -p "$qmk_home/keyboards/shoji"
cp -r "$here/shoji/." "$qmk_home/keyboards/shoji/"
cd "$qmk_home"
QMK_HOME="$PWD" qmk lint -kb shoji
QMK_HOME="$PWD" qmk compile -kb shoji -km default

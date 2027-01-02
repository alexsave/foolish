#!/bin/bash
# The Steam builds of Foolish, from this checkout, in foolish/godot/build/{windows,macos,linux}.
#
#   STEAM_SDK=<steamworks sdk folder> tools/ship.sh
#
# It builds the C library for the three platforms, exports the game, puts Valve's library
# beside ours, signs the Mac app and writes build/steam/app_build.vdf. Then upload:
#
#   steamcmd +login <build account> +run_app_build <repo>/foolish/godot/build/steam/app_build.vdf +quit
#
# NO_STEAM=1 builds without the SDK, for a test of the export: such a build can not sign in
# with Steam. NO_SIGN=1 leaves the Mac app with an ad hoc signature.
# NOTARY=<notarytool keychain profile> sends the Mac app to Apple and staples the answer.
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT=${GODOT:-$(command -v godot || echo /Applications/Godot.app/Contents/MacOS/Godot)}
APP=$(sed -n 's/^#define FOOLISH_STEAM_APP_ID *\([0-9]*\).*/\1/p' gdext/steam_app.h)
say() { echo "ship: $*"; }
die() { say "$*" >&2; exit 1; }

[ -n "${STEAM_SDK:-}" ] || [ -n "${NO_STEAM:-}" ] || die "set STEAM_SDK to the Steamworks SDK folder (its redistributable_bin has the libraries)"
[ "$APP" != 480 ] || [ -n "${NO_STEAM:-}" ] || die "gdext/steam_app.h still has Valve's test app 480"

mkdir -p build/logs build/steam
# An old build must not mix with this one. It goes to TMPDIR, which macOS empties.
if [ -d build/macos ] || [ -d build/windows ] || [ -d build/linux ]; then
    OLD=$(mktemp -d)
    for d in macos windows linux; do if [ -d build/$d ]; then mv build/$d "$OLD/"; fi; done
fi
mkdir -p build/macos build/windows build/linux

make -C gdext ship >build/logs/gdext.log 2>&1 || die "the C build failed: build/logs/gdext.log"
"$GODOT" --headless --path . --import >build/logs/import.log 2>&1 || die "the import failed: build/logs/import.log"
# Godot writes project.binary to one fixed name in TMPDIR, so each export has a TMPDIR of its own.
pids=()
export_() { TMPDIR=$(mktemp -d)/ "$GODOT" --headless --path . --export-release "$1" "$2" >"build/logs/$3.log" 2>&1; }
export_ "Windows Desktop" build/windows/Foolish.exe windows & pids+=($!)
export_ "macOS" build/macos/Foolish.app macos & pids+=($!)
export_ "Linux" build/linux/Foolish.x86_64 linux & pids+=($!)
for p in "${pids[@]}"; do wait "$p" || die "an export failed: build/logs"; done
if grep -l '^ERROR' build/logs/{windows,macos,linux}.log; then die "an export had errors"; fi

FW=build/macos/Foolish.app/Contents/Frameworks
if [ -n "${STEAM_SDK:-}" ]; then
    cp "$STEAM_SDK/redistributable_bin/win64/steam_api64.dll" build/windows/
    cp "$STEAM_SDK/redistributable_bin/osx/libsteam_api.dylib" "$FW/"
    cp "$STEAM_SDK/redistributable_bin/linux64/libsteam_api.so" build/linux/
fi
for f in build/windows/{Foolish.exe,Foolish.pck,libfoolish_gdext.dll} build/linux/{Foolish.x86_64,Foolish.pck,libfoolish_gdext.so} "$FW/libfoolish_gdext.dylib"; do
    [ -s "$f" ] || die "$f is missing"
done

if [ -z "${NO_SIGN:-}" ]; then
    ID=$(security find-identity -v -p codesigning | sed -n 's/.*"\(Developer ID Application: .*\)"/\1/p' | head -1)
    [ -n "$ID" ] || die "no Developer ID Application certificate; NO_SIGN=1 leaves the app unsigned"
    codesign --force --timestamp --options runtime -s "$ID" "$FW"/*.dylib 2>>build/logs/sign.log || die "codesign: build/logs/sign.log"
    codesign --force --timestamp --options runtime --entitlements steam/macos.entitlements -s "$ID" build/macos/Foolish.app 2>>build/logs/sign.log || die "codesign: build/logs/sign.log"
else
    codesign --force -s - "$FW"/*.dylib 2>/dev/null
    codesign --force -s - build/macos/Foolish.app 2>/dev/null
fi
codesign --verify --deep --strict build/macos/Foolish.app || die "the Mac app's signature does not verify"
if [ -n "${NOTARY:-}" ]; then
    ditto -c -k --keepParent build/macos/Foolish.app build/notary.zip
    xcrun notarytool submit build/notary.zip --keychain-profile "$NOTARY" --wait >build/logs/notary.log || die "notarytool: build/logs/notary.log"
    xcrun stapler staple build/macos/Foolish.app >>build/logs/notary.log || die "stapler: build/logs/notary.log"
fi

sed -e '1d' -e "s/@APP@/$APP/; s/@WINDOWS@/$((APP + 1))/; s/@MACOS@/$((APP + 2))/; s/@LINUX@/$((APP + 3))/" \
    -e "s/@DESC@/Foolish $(git rev-parse --short HEAD)/" steam/app_build.vdf.in >build/steam/app_build.vdf
say "app $APP, $(du -sh build/windows | cut -f1) windows, $(du -sh build/macos | cut -f1) macos, $(du -sh build/linux | cut -f1) linux"

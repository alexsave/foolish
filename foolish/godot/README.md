# Foolish for Steam

## Quick start

```bash
brew install --cask godot        # 4.8
make -C gdext all                # the C library for this computer
make -C ../../c_base build/cbase build/test/fake_steam
tests/all.sh                     # the C tests and every live test
godot --path .                   # the game
```

## What is where

| Path | What it is |
|---|---|
| `gdext/` | The C library: the game kernel (`../c/src`), the website's server client, and the bridge to Steam. |
| `scripts/`, `scenes/` | The GDScript that draws. It takes every rule, time and string from C. |
| `tests/` | `e2e.sh` runs one live test on a server of its own, `all.sh` runs them all. |
| `tools/ship.sh` | The builds for Steam. |
| `tools/store_art.gd` | The capsules, the library art, the achievement icons and the achievement import files. |
| `steam/store_page.md` | The text of the store page and the answers that Steamworks asks for. |

`FOOLISH_BACKEND_URL` names another server than foolish.cards.

## Sign in with Steam

1. The game asks Steam for a web API ticket for the identity `foolish` and sends it to `POST /v1/auth/oidc`.
2. The server asks Steam about the ticket. It knows the player by the Steam ID.
3. A new player gets an account with the Steam name. If that name is taken, the game asks for another one, or for the foolish.cards account to link.
4. The session stays in `user://foolish_session.bin`, which only the player can read.

If Steam does not run, the game shows the website's sign-in form.
`STEAM=1 tests/e2e.sh tests/e2e_steam.gd` tests all of this against a fake Steam, in the client and behind the server.

## Release

1. Put the app ID into `gdext/steam_app.h`. It is the only place.
2. Set these on the server, then deploy it:
   - `CBASE_STEAM_WEB_API_KEY`: a publisher web API key from Steamworks, Users & Permissions -> Manage Groups.
   - `CBASE_STEAM_APP_ID`: the app ID.
   - `CBASE_STEAM_IDENTITY`: `foolish`.
3. Run `STEAM_SDK=<sdk folder> NOTARY=<notarytool profile> tools/ship.sh`.
4. Upload with `steamcmd +login <build account> +run_app_build "$PWD/build/steam/app_build.vdf" +quit`.
5. In Steamworks, set the launch options: `Foolish.exe` (Windows), `Foolish.app` (macOS), `Foolish.x86_64` (Linux).
6. Draw the store material: `godot --path . -s tools/store_art.gd -- build/store`.
7. Test the uploaded build on a Windows computer and on a Linux computer or a Steam Deck before the release.

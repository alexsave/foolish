# Foolish for Steam (Godot 4)

## Quick start

1. Build and test the C GDExtension:
```bash
cd foolish/godot/gdext && make test && make all
```
2. Install Godot 4.3 from https://godotengine.org or `brew install --cask godot`.
3. Open `foolish/godot/project.godot` in Godot 4.3 and run the project.

## Architecture

This desktop client runs on the shared C kernel in `foolish/c/src`.
The pure C GDExtension in `gdext/` compiles the full rules engine, all 21 bots, the 33-achievement tracker (`foolish/c/src/achievements.c`), and the flat C Steamworks bridge (`gdext/steam_bridge.c`) into `bin/libfoolish_gdext.dylib`.
Online play and Steam sign-in use the binary wire protocol of `c_base` (`POST /v1/auth/oidc` with `CBW_IDP_STEAM = 2`).

## Steam Auth and Username Collisions (Option A)

1. The client sends the Steam auth ticket to `POST /v1/auth/oidc` with `CBW_IDP_STEAM`.
2. Existing Steam accounts sign in at once.
3. For a new Steam account, the client submits the player's sanitized Steam persona name.
4. If that username exists on `foolish.cards` (`CBW_ACCOUNT_E_EXISTS`), the collision dialog offers two actions:
   - Sign in with the existing `foolish.cards` account and link Steam (`CBW_OIDC_LINK`).
   - Pick a new username and create the account with the same unspent Steam ticket.

## Steamworks $5 Release Checklist

1. Register the app in Steamworks Partner (`https://partner.steamgames.com`) and set the price to $4.99 USD.
2. Replace `480` in `steam_appid.txt` with your assigned Steam App ID.
3. Set `CBASE_STEAM_WEB_API_KEY` and `CBASE_STEAM_APP_ID` in `~/.config/cbase/ops.env` on the backend.
4. Copy `libsteam_api.dylib` (macOS), `steam_api64.dll` (Windows), and `libsteam_api.so` (Linux) from the Steamworks SDK into `foolish/godot/bin/`.
5. Configure the 33 achievement API names from `foolish/c/src/achievements.c` in Steamworks -> Stats & Achievements.
6. Export macOS, Windows, and Linux builds from Godot and upload depots with `steamcmd`.

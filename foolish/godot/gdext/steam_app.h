// steam_app.h - the one place that says which Steam app this is.
#ifndef FOOLISH_STEAM_APP_H
#define FOOLISH_STEAM_APP_H

// 480 is Valve's public test app (Spacewar). Put the app ID of Foolish here, in
// ../steam_appid.txt and in ../steam/*.vdf when Steamworks gives it.
#define FOOLISH_STEAM_TEST_APP_ID 480
#define FOOLISH_STEAM_APP_ID      480

// Who asks for the sign-in ticket. The server sends the same word to
// ISteamUserAuth/AuthenticateUserTicket (c_base auth/oidc.c).
#define FOOLISH_STEAM_IDENTITY "foolish"

#endif

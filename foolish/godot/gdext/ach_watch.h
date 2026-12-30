// ach_watch.h - Achievements for a game on the server: the boards and the steps that
// the client reads go to the kernel's rules (achievements.h).
//
// The rules want the whole game, and an online player can come in late, lose the
// stream, or open a finished game. So this file keeps three facts per game: is it
// followed, was it followed from the deal, and is my result counted.
#ifndef FOOLISH_ACH_WATCH_H
#define FOOLISH_ACH_WATCH_H

#include "achievements.h"
#include "client_table.h"

typedef struct {
    AchMatchTracker t;
    char     gid[ROSTER_GAME_ID_MAX + 1];
    uint32_t version;     // the last board that this file read
    bool     on;          // a dealt game with me in a seat is followed
    bool     whole;       // it is followed from the deal, so "never" is known
    bool     counted;     // my result is known; the rest of the game says nothing new
} AchWatch;

// A board that was read whole (GET, or a pushed view). Returns the new unlocks.
uint64_t ach_watch_board(AchWatch *w, AchProfile *p, const TableView *v, uint32_t version);
// One step of a push, with the board after it. Returns the new unlocks.
uint64_t ach_watch_step(AchWatch *w, AchProfile *p, const PushEvent *ev, const TableView *v);
// The board at the end of a push, at its version. Returns the new unlocks.
uint64_t ach_watch_push_end(AchWatch *w, AchProfile *p, const TableView *v, uint32_t version);

#endif

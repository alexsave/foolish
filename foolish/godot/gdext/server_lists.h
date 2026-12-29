// server_lists.h - the server's lists for the menu screens: my games, the bots, the
// leaderboard and my match history. The kernel's netwire.h reads each body; this file
// keeps the rows, puts them in the order a screen shows, and gives them out as ints and
// text. A screen knows no byte of a body.
#ifndef FOOLISH_SERVER_LISTS_H
#define FOOLISH_SERVER_LISTS_H

#include "client_table.h"
#include <stdint.h>

// The lists. FL_LIVE is the board on screen, with the fields of an FL_GAMES row.
#define FL_LIVE    0
#define FL_GAMES   23   // == NW_GAMES
#define FL_BOTS    25   // == NW_BOTS
#define FL_BOARD   26   // == NW_BOARD
#define FL_HISTORY 27   // == NW_HISTORY

// The leaderboard holds the best 100 of the merged list, as the website does.
#define FL_BOARD_SIZE 100

// Row -1 of FL_HISTORY is the totals of the rows.
#define FL_TOTALS (-1)

// Reads `body` as list `kind` and keeps it. The row count, or -1 for a body that is not
// one; the rows that were kept stay when the body is refused.
int fl_load(int kind, const uint8_t *body, int len);

// The numbers of row `row`, or -1. By kind:
//   FL_LIVE, FL_GAMES   status, n_players, my_seat, power_suit, cards left (the stock and
//                       the trump), defender, first_attacker, passing, can_set_rules,
//                       can_join, then per seat: status, is_ai, hand_count
//   FL_BOTS             (none)
//   FL_BOARD            rank, is_bot, rating, games
//   FL_HISTORY          n_players, my seat, my rank, the fool's seat (-1 none),
//                       seconds (-1 none), survived, created (s, unix)
//   FL_HISTORY totals   has_rating, rating, games, times the fool, survival (percent)
int fl_ints(int kind, int row, int32_t *out, int cap);

// Text field `field` of row `row`, NUL-terminated: its length, or -1. By kind:
//   FL_LIVE, FL_GAMES   0 game id, 1 title, 10 + s seat s's name, 20 + s seat s's id
//   FL_BOTS             0 id, 1 stored nickname
//   FL_BOARD            0 id, 1 stored name ("#<id>" for a deleted account)
//   FL_HISTORY          0 id, 10 + s seat s's name
int fl_text(int kind, int row, int field, char *out, int cap);

#endif

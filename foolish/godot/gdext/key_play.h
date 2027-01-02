// key_play.h - A game from the keyboard, the website's rule (KeyboardPlayMode.tsx).
//
// Left and Right move a cursor over my hand. Up plays the card, or the selection. Down
// picks up or says Good. A card that can go to several places opens the targets: Left and
// Right change the target, Up plays, Down goes back. Shift selects the card at the cursor;
// Shift with an arrow moves and selects; Command with an arrow moves the card in the hand.
//
// The letters are KeyboardInputHandler.tsx's: 1 to 9, 0, - and = select a card by its place.
// Each letter presses the button of its name, when the board shows it: A attacks, C covers,
// P passes, U picks up, G says Good. Space attacks or covers.
#ifndef FOOLISH_KEY_PLAY_H
#define FOOLISH_KEY_PLAY_H

#include "client_table.h"

enum { KEY_LEFT = 0, KEY_RIGHT = 1, KEY_UP = 2, KEY_DOWN = 3, KEY_SHIFT = 4,
       KEY_SPACE = 5, KEY_ATTACK = 6, KEY_COVER = 7, KEY_PASS = 8, KEY_PICKUP = 9, KEY_GOOD = 10,
       KEY_CARD = 16 };    // and on: KEY_CARD + i selects card i of my hand
enum { KEY_MOD_SHIFT = 1, KEY_MOD_CMD = 2, KEY_MOD_OTHER = 4 };
enum {
    KEY_ACT_IGNORED = 0,   // not a key of this mode now
    KEY_ACT_CURSOR  = 1,   // the cursor or the target moved, or nothing did
    KEY_ACT_TOGGLE  = 2,   // select or deselect card[0]
    KEY_ACT_SWAP    = 3,   // card[0] and card[1] change places in the hand
    KEY_ACT_PLAY    = 4,   // play the cards on `target`
    KEY_ACT_PICKUP  = 5,
    KEY_ACT_GOOD    = 6
};

#define KEY_TARGET_PASS (-1)

typedef struct {
    int cursor;                    // index in the hand, -1 none
    int n_targets, target;         // the open targets, and the one that is aimed at
    int targets[MAX_BATTLES + 1];  // battle indices, KEY_TARGET_PASS last
} KeyPlay;

typedef struct {
    int  act;                      // KEY_ACT_*
    int  target;                   // for fb_play
    int  n_cards;
    Card cards[MAX_MOVE_CARDS];
} KeyAct;

void key_play_reset(KeyPlay *k);
// The hand and the board changed: the cursor stays on a card.
void key_play_fit(KeyPlay *k, const TableView *v, int n_hand);
// One key press. `hand` is my hand in the order on screen, `sel` the selection.
void key_play_press(KeyPlay *k, int key, int mods, const TableView *v,
                    const Card *hand, int n_hand, const Card *sel, int n_sel, KeyAct *out);

#endif

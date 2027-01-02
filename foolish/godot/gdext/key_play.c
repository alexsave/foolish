#include "key_play.h"

#include <string.h>

#include "foolish_bridge.h"
#include "legal.h"

void key_play_reset(KeyPlay *k) {
    memset(k, 0, sizeof *k);
    k->cursor = -1;
}

void key_play_fit(KeyPlay *k, const TableView *v, int n_hand) {
    if (k->cursor >= n_hand) k->cursor = n_hand - 1;
    if (v->status != GAME_STATUS_PLAYING || v->my_seat < 0) key_play_reset(k);
    for (int i = 0; i < k->n_targets; i++)
        if (v->defender != v->my_seat || k->targets[i] >= v->num_battles
            || (k->targets[i] >= 0 && !card_is_none(v->battles[k->targets[i]].defense))) k->n_targets = 0;
}

static void play(KeyAct *out, const Card *cards, int n, int target) {
    out->act = KEY_ACT_PLAY;
    out->target = target;
    out->n_cards = n;
    memcpy(out->cards, cards, (size_t)n * sizeof *cards);
}

static void one(KeyAct *out, int act, Card c) {
    out->act = act;
    out->n_cards = 1;
    out->cards[0] = c;
}

static void up(KeyPlay *k, const TableView *v, Card card, const Card *sel, int n_sel, KeyAct *out) {
    const bool defends = v->defender == v->my_seat;
    const bool many = n_sel > 0;
    const Card *cards = many ? sel : &card;
    const int n = many ? n_sel : 1;
    ClientPlay p;
    if (!fb_play(cards, n, CLIENT_PLAY_COVER_BUTTON, &p)) return;
    if (!defends) {
        if (p.pills & PLAY_PILL_ATTACK) play(out, cards, n, PLAY_TARGET_TABLE);
        return;
    }
    const bool pass = p.pills & PLAY_PILL_PASS;
    if (many) {
        if (p.move_type == MOVE_COVER) play(out, cards, n, CLIENT_PLAY_COVER_BUTTON);
        else if (pass) play(out, cards, n, PLAY_TARGET_TABLE);
        return;
    }
    if (p.n_coverable + pass == 0) return;
    if (p.n_coverable + pass == 1) {
        play(out, cards, 1, pass ? PLAY_TARGET_TABLE : p.coverable[0]);
        return;
    }
    k->n_targets = 0;
    k->target = 0;
    for (int i = 0; i < p.n_coverable; i++) k->targets[k->n_targets++] = p.coverable[i];
    if (pass) k->targets[k->n_targets++] = KEY_TARGET_PASS;
}

// A key that is a button, or a card by its place.
static void letter(int key, int mods, const TableView *v, const Card *hand, int n_hand,
                   const Card *sel, int n_sel, KeyAct *out) {
    if (mods & ~KEY_MOD_SHIFT) return;
    if (key >= KEY_CARD) {
        if (!mods && key - KEY_CARD < n_hand) one(out, KEY_ACT_TOGGLE, hand[key - KEY_CARD]);
        return;
    }
    const bool defends = v->defender == v->my_seat;
    if (key == KEY_SPACE) key = defends ? KEY_COVER : KEY_ATTACK;
    ClientPlay p;
    if (!fb_play(sel, n_sel, CLIENT_PLAY_COVER_BUTTON, &p)) return;
    if (key == KEY_ATTACK && !defends && p.pills & PLAY_PILL_ATTACK) play(out, sel, n_sel, PLAY_TARGET_TABLE);
    if (key == KEY_COVER && defends && n_sel > 0 && p.move_type == MOVE_COVER) play(out, sel, n_sel, CLIENT_PLAY_COVER_BUTTON);
    if (key == KEY_PASS && p.pills & PLAY_PILL_PASS) play(out, sel, n_sel, PLAY_TARGET_TABLE);
    if (key == KEY_PICKUP && p.pills & PLAY_PILL_PICKUP) out->act = KEY_ACT_PICKUP;
    if (key == KEY_GOOD && p.pills & PLAY_PILL_GOOD) out->act = KEY_ACT_GOOD;
}

void key_play_press(KeyPlay *k, int key, int mods, const TableView *v,
                    const Card *hand, int n_hand, const Card *sel, int n_sel, KeyAct *out) {
    memset(out, 0, sizeof *out);
    key_play_fit(k, v, n_hand);
    if (v->status != GAME_STATUS_PLAYING || v->my_seat < 0 || n_sel > MAX_MOVE_CARDS) return;
    if (key > KEY_SHIFT) {
        letter(key, mods, v, hand, n_hand, sel, n_sel, out);
        return;
    }
    const bool on_card = k->cursor >= 0 && k->cursor < n_hand;
    const bool side = key == KEY_LEFT || key == KEY_RIGHT;
    const int step = key == KEY_LEFT ? -1 : 1;

    if (key == KEY_SHIFT) {
        if (!(mods & ~KEY_MOD_SHIFT) && on_card && !k->n_targets) one(out, KEY_ACT_TOGGLE, hand[k->cursor]);
        return;
    }
    if (mods == KEY_MOD_SHIFT && side) {
        out->act = KEY_ACT_CURSOR;
        if (n_hand == 0 || k->n_targets) return;
        k->cursor = on_card ? (k->cursor + step + n_hand) % n_hand : 0;
        one(out, KEY_ACT_TOGGLE, hand[k->cursor]);
        return;
    }
    if (mods == KEY_MOD_CMD && side) {
        out->act = KEY_ACT_CURSOR;
        const int to = k->cursor + step;
        if (!on_card || to < 0 || to >= n_hand) return;
        one(out, KEY_ACT_SWAP, hand[k->cursor]);
        out->cards[1] = hand[to];
        out->n_cards = 2;
        k->cursor = to;
        return;
    }
    if (mods) return;

    out->act = KEY_ACT_CURSOR;
    if (k->n_targets) {
        const int t = k->targets[k->target];
        if (side) k->target = (k->target + step + k->n_targets) % k->n_targets;
        else {
            k->n_targets = 0;
            if (key == KEY_UP && on_card) play(out, &hand[k->cursor], 1, t == KEY_TARGET_PASS ? PLAY_TARGET_TABLE : t);
        }
        return;
    }
    if (key == KEY_DOWN) {
        ClientPlay p;
        if (!fb_play(sel, n_sel, CLIENT_PLAY_COVER_BUTTON, &p)) return;
        if (p.pills & PLAY_PILL_PICKUP) out->act = KEY_ACT_PICKUP;
        else if (p.pills & PLAY_PILL_GOOD) out->act = KEY_ACT_GOOD;
        return;
    }
    if (side) {
        if (n_hand > 0) k->cursor = on_card ? (k->cursor + step + n_hand) % n_hand : 0;
        return;
    }
    if (on_card) up(k, v, hand[k->cursor], sel, n_sel, out);
}

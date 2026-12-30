#include "ach_watch.h"
#include "bot_roster.h"
#include "evwire.h"
#include <string.h>

static void start(AchWatch *w, const TableView *v, bool whole) {
    ach_tracker_init(&w->t, v->my_seat, v->power_suit, false);
    memcpy(w->gid, v->game_id, sizeof w->gid);
    w->on = true;
    w->whole = whole;
    w->counted = false;
}

// Nobody has moved: each hand is a dealt hand, and nothing is on the table or gone.
static bool is_opening(const TableView *v) {
    if (v->num_battles || v->discard_pile_length || v->num_eliminated) return false;
    for (int s = 0; s < v->num_players; s++) if (v->seats[s].hand_count != 6) return false;
    return true;
}

static bool i_am_out(const TableView *v) {
    for (int i = 0; i < v->num_eliminated && i < MAX_PLAYERS; i++) {
        if (v->elimination[i] == v->my_seat) return true;
    }
    return false;
}

// A seat that is out can not be the fool, so its win counts at once: a player may leave
// the table before the others finish.
static bool result_known(const TableView *v) {
    return v->status == GAME_STATUS_GAME_OVER || i_am_out(v);
}

static uint64_t look(AchWatch *w, AchProfile *p, const TableView *v) {
    w->t.trump_suit = v->power_suit;
    int counts[MAX_PLAYERS] = {0};
    bool active[MAX_PLAYERS] = {false};
    for (int s = 0; s < v->num_players; s++) {
        counts[s] = v->seats[s].hand_count;
        active[s] = v->seats[s].status == PLAYER_STATUS_IN;
    }
    return ach_on_hand_state(&w->t, p, v->my_hand, v->my_hand_count, counts, active, v->num_players);
}

static uint64_t finish(AchWatch *w, AchProfile *p, const TableView *v) {
    if (w->counted || !result_known(v)) return 0;
    w->counted = true;
    const bool out = i_am_out(v);
    if (!w->whole) w->t.ever_held_trump = w->t.ever_attacked = w->t.ever_covered = true;
    static char keys[MAX_PLAYERS][BOT_ROSTER_KEY_MAX + 1];
    const char *beaten[MAX_PLAYERS];
    int n = 0;
    for (int s = 0; out && s < v->num_players; s++) {
        const ViewSeat *seat = &v->seats[s];
        BotNickname nick;
        if (s == v->my_seat || !seat->is_ai) continue;
        if (bot_nickname_read(seat->name, seat->name_len, &nick) != BOT_NICK_CITY) continue;
        memcpy(keys[n], nick.key, nick.key_len);
        keys[n][nick.key_len] = 0;
        beaten[n] = keys[n];
        n++;
    }
    return ach_on_game_over(&w->t, p, out, v->drawn && !out, beaten, n);
}

uint64_t ach_watch_board(AchWatch *w, AchProfile *p, const TableView *v, uint32_t version) {
    const bool same = w->on && strcmp(w->gid, v->game_id) == 0;
    const uint32_t before = w->version;
    w->version = version;
    if (v->my_seat < 0 || v->status == GAME_STATUS_WAITING) { w->on = false; return 0; }
    if (is_opening(v) && v->status != GAME_STATUS_GAME_OVER) {
        if (!same || w->counted || !w->whole) start(w, v, true);
    } else if (!same) {
        start(w, v, false);
        w->counted = result_known(v);    // it ended before I looked: an old result
    } else if (version != before) {
        w->whole = false;                // pushes went by unseen
        ach_on_bout_end(&w->t);
    }
    if (w->counted) return 0;
    uint64_t u = look(w, p, v);
    return u | finish(w, p, v);
}

uint64_t ach_watch_step(AchWatch *w, AchProfile *p, const PushEvent *ev, const TableView *v) {
    if (v->my_seat < 0) return 0;
    if (ev->type == EVW_T_DEAL && (!w->on || w->counted)) start(w, v, true);
    if (!w->on || w->counted) return 0;
    uint64_t u = 0;
    switch (ev->type) {
    case EVW_T_ATTACK_PASS:
        u |= ev->msg == EVW_MSG_PASSED ? ach_on_pass(&w->t, p, ev->seat, ev->cards, ev->n_cards)
                                       : ach_on_attack(&w->t, p, ev->seat, ev->cards, ev->n_cards);
        break;
    case EVW_T_COVER:
        if (ev->has_target && ev->n_cards == 1 && ev->seat >= 0)
            u |= ach_on_cover(&w->t, p, ev->seat, &ev->target, ev->cards, 1, v->seats[ev->seat].hand_count);
        break;
    case EVW_T_PICKUP:
    case EVW_T_DISCARD:
    case EVW_T_CARDS_TO_TRASH:
        ach_on_bout_end(&w->t);
        break;
    default:
        break;
    }
    return u | look(w, p, v);
}

uint64_t ach_watch_push_end(AchWatch *w, AchProfile *p, const TableView *v, uint32_t version) {
    w->version = version;
    if (v->my_seat < 0 || !w->on || w->counted) return 0;
    uint64_t u = look(w, p, v);
    return u | finish(w, p, v);
}

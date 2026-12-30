// foolish_bridge.h - Pure C desktop bridge over the Foolish C kernel,
// achievements, and Steamworks. Consumed by Godot via GDExtension (gdext_entry.c)
// and verified by foolish_bridge_test.c.
#ifndef FOOLISH_DESKTOP_BRIDGE_H
#define FOOLISH_DESKTOP_BRIDGE_H

#include "achievements.h"
#include "bot_roster.h"
#include "card.h"
#include "client_table.h"
#include "game.h"
#include "hand_layout.h"
#include "legal.h"
#include <stdbool.h>
#include <stdint.h>

// Single-line deterministic seed override: 0 uses OS entropy, non-zero fixes
// every deal and bot RNG draw to a reproducible sequence.
void fb_set_fixed_seed(uint64_t seed);

// Lifecycle.
bool fb_init(uint32_t steam_app_id);
void fb_shutdown(void);
void fb_poll(void);

// Start a local match: seat 0 is the human, seats 1..num_players-1 are bots
// chosen by roster keys (e.g. "cordite", "espresso", "random").
// `no_pass`: true for Podkidnoy, false for Perevodnoy.
bool fb_new_local_game(int num_players, const char *const *bot_keys, bool no_pass);

// Read-only snapshot of the current game for the renderer.
typedef struct {
    int  status;            // GAME_STATUS_*
    int  num_players;
    int  viewer_seat;
    int  first_attacker;
    int  defender;
    int  trump_suit;
    Card trump_card;
    int  deck_count;
    int  discard_count;
    int  hand_counts[MAX_PLAYERS];
    int  player_status[MAX_PLAYERS];
    int  viewer_hand_len;
    Card viewer_hand[MAX_HAND_SIZE];
    int  battle_count;
    Battle battles[MAX_BATTLES];
    bool viewer_can_pass;
    bool viewer_can_take;
    bool viewer_can_done;
    int  fool_seat;         // -1 if none or not over
    bool is_stalemate;
    uint64_t recent_achievements;   // newly unlocked since last fb_take_unlocked_achievements()
    // The kernel's display rules (client_table.h ViewRules): a screen draws these
    // and decides none of them. Filled for a server game only.
    ViewRules rules;
    uint32_t  good_mask;            // bit per seat: that seat has said Good
    bool      is_ai[MAX_PLAYERS];
} FbSnapshot;

void     fb_get_snapshot(FbSnapshot *out);
uint64_t fb_take_unlocked_achievements(void);

// Legal moves for the human (seat 0).
int  fb_legal_moves(LegalMove *out, int cap);

// Human actions (returns true if accepted by the C kernel).
bool fb_play_attack(const Card *cards, int count);
bool fb_play_cover(Card attack_card, Card cover_card);
bool fb_play_pass(const Card *cards, int count);
bool fb_play_take(void);
bool fb_play_done(void);

// Steps one bot action if a bot is due to act. Returns true if a bot moved.
bool fb_step_bot(void);

// Bot roster info.
int         fb_bot_count(void);
const char *fb_bot_key(int idx);

// Achievements profile & persistence.
const AchProfile *fb_ach_profile(void);
bool              fb_save_profile(const char *local_path);
bool              fb_load_profile(const char *local_path);

// Steam Auth binary request encoder for POST /v1/auth/oidc (CBW_IDP_STEAM = 2).
// Writes the exact binary body c_base expects (auth_wire.h). Returns length or -1.
int fb_encode_steam_oidc_request(const char *ticket_hex, const char *nonce,
                                 const char *username, bool link_flag,
                                 uint8_t *out, int cap);

// Server-backed gameplay over c_base binary surface (client_table.h, netwire.h, ask.h, awire.h):
// Decodes a binary NW_VIEW response body from POST /v1/create or GET /v1/games/<gid>
// into the active snapshot slot. Writes the game_id into gid_out and returns true on success.
bool fb_apply_server_view(const uint8_t *nw_view_body, int len, char *gid_out, int gid_cap);
// Encodes a binary POST /v1/meta body (ASK_ADD_BOT=5, ASK_START=2, ASK_SET_RULES=9, etc.).
int  fb_encode_ask(int kind, const char *gid, const char *bot_id, bool passing, uint8_t *out, int cap);
// The /v1/meta body of a lobby ask that carries text, or -1 for a value that is not one:
//   ASK_JOIN               `text` unused
//   ASK_EXIT               `text` the player to remove ("" for me); a bot when `is_bot`
//   ASK_UPDATE_NAME        `text` the new title
//   ASK_REARRANGE_PLAYERS  `text` every seat's id in the new order, a comma between two
int  fb_encode_lobby_ask(int kind, const char *gid, const char *text, bool is_bot, uint8_t *out, int cap);
// The board of the server game on screen, or NULL when there is none.
const TableView *fb_server_view(void);
// Encodes a binary POST /v1/action body (move_type: MOVE_ATTACK/COVER/PASS/PICKUP/GOOD).
int  fb_encode_action(const char *gid, int move_type, Card c1, Card c2, uint8_t *out, int cap);
// How `count` cards of my hand sit in `width` px: the same rule and the same units
// as the website's hand (handShape.tsx WEB_HAND). HAND_EOK or a HAND_E*.
int  fb_hand_layout(int count, double width, HandLayout *out);
// What `cards` dropped on `target` means on the server board (client_play): the
// buttons to draw (PLAY_PILL_*) and the move it makes. `target` is a battle index,
// PLAY_TARGET_*, or CLIENT_PLAY_COVER_BUTTON. False when there is no server board
// with a seat of mine.
bool fb_play(const Card *cards, int n, int target, ClientPlay *out);
// The POST /v1/action body of the move that fb_play resolves, or -1 for no legal move.
int  fb_encode_play(const char *gid, const Card *cards, int n, int target, uint8_t *out, int cap);
// The role marks at this frame (role_coins.h), `dt_ms` after the last one. `plan_ms` is the
// time in the running plan, or -1 when no plan runs. Writes:
//   n_seats, per seat: mark (ROLE_*), width in millionths
//   n_flights, the way they have come in millionths, per flight: mark, from seat, to seat
//   n_strikes (0 or 1): take, start_ms, gain_pm, rate_pm, backwards
#define FB_ROLES_AT_MAX (1 + 2 * MAX_PLAYERS + 2 + 6 + 6)
int  fb_roles_at(int plan_ms, double dt_ms, int32_t *out, int cap);
// The end of the game on screen (anim_finish_ask, the ratings that the kernel stamped):
//   over, rated, drawn, whether the game has to be read again first (ViewRules.wants_envelope),
//   n_rows, per row from the winner to the fool: place, seat, is_me, before, after, change
//   n_strikes (0 or 1): take, start_ms, gain_pm, rate_pm, backwards - the sound of the end,
//   for `sound` only
#define FB_FINISH_MAX (5 + 6 * (MAX_PLAYERS + 1) + 6)
int  fb_finish(bool sound, int32_t *out, int cap);
// My hand on screen is in my own order: two cards change places. False for a card not held.
bool fb_hand_swap(Card a, Card b);
// The order of the server's board again.
void fb_hand_order_reset(void);
// The /v1/meta body that saves my order, or -1.
int  fb_encode_hand_order(const char *gid, uint8_t *out, int cap);
// A key press (key_play.h KEY_*), or key -1 to read the state. Writes KEY_ACT_*, the cursor's
// card in the hand (-1 none), whether a target is open, the battle it aims at (KEY_TARGET_PASS
// for a pass), then the target and the cards of the act: target, n, (suit, value) * n.
#define FB_KEY_MAX (6 + 2 * MAX_MOVE_CARDS)
int  fb_key(int key, int mods, const Card *sel, int n_sel, int32_t *out, int cap);
// Copies seat `s` name from the active server view into out.
int  fb_server_seat_name(int s, char *out, int cap);

// Applies a binary NW_WS_CAST / NW_WS_VIEW WebSocket push frame from c_base,
// decodes its evwire steps via client_cast_open + client_plan (anim_plan.c),
// and packs the planned animation steps into out_ints:
//   [0] = n_steps
//   per step: type, seat, from, to, start_ms, duration_ms, hold_ms,
//             has_target, target_suit, target_val, n_cards, (suit, val) * n_cards
//   then the sound cues (AnimPlan.cues): n_cues,
//   per cue: at_ms, kind (ANIM_CUE_*), hits, n_cards, undoes
//   then what those cues sound like, by the kernel's voice (cue_voice.h): n_strikes,
//   per strike: the index of its cue, take (fb_cue_take), start_ms from the plan's start,
//   gain_pm and rate_pm (1000 = as written), backwards
// Returns the number of int32s written. A push that changes the board and moves no
// card writes n_steps = 0 and n_cues = 0. 0 is a push with nothing new: the watchers'
// copy of a seated player's cast, or a version the board already holds. -1 is a push the kernel refused: read the
// game again with GET /v1/games/<gid>.
int  fb_apply_server_cast(const uint8_t *ws_frame, int len, int32_t *out_ints, int cap_ints);

// The file stem of a take ("deal_3"), or "".
const char *fb_cue_take(int take);

// The last push's plan at `now_ms` from its start (anim_plan_at with the kernel's view
// rules). Writes int32s: step (-1 for none), elapsed_ms, landed, next_ms (-1 for never),
// done, deck_pile, deck_badge, discard, deck_lifted, the flipped card's suit and value,
// the suit and value of the trump in the air (-1, -1 for none), n_players, the hand count
// of each seat, n_veiled, the suit and value of each veiled card, and show_trump_icon (the
// stock and the trump are gone at this moment). The stock can still be lifted when `done`
// is 1. Then the battles on the table at this moment: their number, and for each one the
// attack, the cover (-1, -1 for none) and its FB_CELL_* bits. Returns the number written, or
// -1 when there is no plan.
#define FB_CELL_ATTACK_FLIES 1    // the attack card is in the air: its cell is empty
#define FB_CELL_COVER_FLIES  2    // the cover card is in the air
#define FB_CELL_TURNED       4    // the attack lies turned, or turns now under its cover
#define FB_PLAN_AT_MAX (17 + MAX_PLAYERS + 2 * 52 + 5 * MAX_BATTLES)
int  fb_plan_at(int now_ms, int32_t *out, int cap);

#endif

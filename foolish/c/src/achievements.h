// achievements.h - Steam / platform achievement tracking, evaluated directly
// from real kernel Card/Game events so every client agrees on every unlock.
#ifndef CNITRO_ACHIEVEMENTS_H
#define CNITRO_ACHIEVEMENTS_H

#include "card.h"
#include "game.h"
#include <stdbool.h>
#include <stdint.h>

// Canonical card value aliases (card.h: 2=1 .. 6=5 .. 10=9, J=10, Q=11, K=12, A=13).
#define ACH_VAL_6   5
#define ACH_VAL_7   6
#define ACH_VAL_8   7
#define ACH_VAL_9   8
#define ACH_VAL_10  9
#define ACH_VAL_J   10
#define ACH_VAL_Q   11
#define ACH_VAL_K   12
#define ACH_VAL_A   13

typedef enum {
    ACH_FIRST_WIN = 0,
    ACH_WINS_10,
    ACH_WINS_100,
    ACH_BEAT_RANDOM,
    ACH_BEAT_SIMPLE_HEURISTIC,
    ACH_BEAT_HANDWRITTEN,
    ACH_BEAT_ESPRESSO,
    ACH_BEAT_ROBUSTA,
    ACH_BEAT_FIRECRACKER,
    ACH_BEAT_GUNPOWDER,
    ACH_BEAT_BLACKPOWDER,
    ACH_BEAT_CORDITE,
    ACH_BEAT_OCTOGEN,
    ACH_FIRST_ATTACK,
    ACH_FIRST_COVER,
    ACH_FIRST_PASS,
    ACH_COVER_6_WITH_7,
    ACH_COVER_6_WITH_9,
    ACH_QUADRUPLE_ATTACK,
    ACH_WIN_LAST_NONTRUMP_678,
    ACH_WIN_NO_TRUMP_EVER,
    ACH_COVER_ALL_6_PLUS,
    ACH_STALEMATE,
    ACH_COVER_4OAK_WITH_4OAK,
    ACH_PASS_CHAIN_3,
    ACH_PASS_CHAIN_4,
    ACH_ROYAL_FLUSH,
    ACH_WIN_NO_ATTACK,
    ACH_WIN_NO_COVER,
    ACH_HOLD_12_AND_WIN,
    ACH_COMEBACK_VS_1_CARD,
    ACH_USE_LADDER,
    ACH_THREE_SIXES,
    ACH_COUNT
} AchId;

_Static_assert(ACH_COUNT <= 64, "Achievements must fit in a uint64_t bitmask");

typedef struct {
    AchId       id;
    const char *api_name;     // Steamworks Achievement API Name (e.g. "ACH_FIRST_WIN")
    const char *title;
    const char *description;
    bool        hidden;
} AchDef;

// Metadata lookup.
int           ach_count(void);
const AchDef *ach_def(AchId id);
int           ach_find_by_api_name(const char *api_name);
// Maps a bot roster key (e.g. "cordite") to its ACH_BEAT_* id, or -1.
int           ach_for_bot_key(const char *bot_key);

// Persistent player profile (saved to Steam Cloud / local file).
typedef struct {
    uint64_t unlocked_mask;
    uint32_t total_wins;
    uint32_t total_games;
} AchProfile;

static inline bool ach_is_unlocked(const AchProfile *p, AchId id) {
    return id >= 0 && id < ACH_COUNT && ((p->unlocked_mask & (1ULL << (uint32_t)id)) != 0);
}

// Per-match tracker for one viewer seat. Reset at deal time.
typedef struct {
    int8_t  viewer_seat;
    int8_t  trump_suit;
    bool    is_ladder;
    bool    ever_held_trump;
    bool    ever_attacked;
    bool    ever_covered;
    bool    ever_held_12_plus;
    bool    saw_only_opp_with_1_card;
    int     pass_chain;
    int     bout_covers_by_viewer;
    int     bout_attack_rank_counts[16];
    int     bout_cover_rank_counts[16];
    Card    last_move_cards[8];
    int     last_move_count;
    bool    last_move_valid;
} AchMatchTracker;

void ach_tracker_init(AchMatchTracker *t, int viewer_seat, int trump_suit, bool is_ladder);

// Observe the viewer's current hand + remaining opponents' hand counts (after deal / move / refill).
// Returns bitmask of newly unlocked achievements.
uint64_t ach_on_hand_state(AchMatchTracker *t, AchProfile *p,
                           const Card *hand, int hand_len,
                           const int *seat_hand_counts, const bool *seat_active, int num_players);

// Observe an attack / throw-in by `actor_seat`. Returns bitmask of newly unlocked achievements.
uint64_t ach_on_attack(AchMatchTracker *t, AchProfile *p, int actor_seat,
                       const Card *cards, int count);

// Observe a cover by `actor_seat` (`attack_cards[i]` covered by `cover_cards[i]`).
// `hand_after` is the actor's remaining hand count after this cover.
uint64_t ach_on_cover(AchMatchTracker *t, AchProfile *p, int actor_seat,
                      const Card *attack_cards, const Card *cover_cards, int count,
                      int hand_after);

// Observe a pass (transfer) by `actor_seat`.
uint64_t ach_on_pass(AchMatchTracker *t, AchProfile *p, int actor_seat,
                     const Card *cards, int count);

// Reset per-bout counters when a bout ends (discard or pickup).
void ach_on_bout_end(AchMatchTracker *t);

// Observe game end.
// `viewer_won`: true if viewer won (not the fool, finished first or beat bot).
// `is_stalemate`: true if the game ended in a draw/stalemate.
// `beaten_bot_keys`: array of bot roster keys (e.g. "cordite") beaten in this match (may be NULL).
uint64_t ach_on_game_over(AchMatchTracker *t, AchProfile *p,
                          bool viewer_won, bool is_stalemate,
                          const char *const *beaten_bot_keys, int num_beaten_bots);

// Compact deterministic serialization for Steam Cloud (16 bytes: magic + version + profile).
#define ACH_PROFILE_WIRE_SIZE 20
int  ach_profile_encode(const AchProfile *p, uint8_t *out, int cap);
bool ach_profile_decode(const uint8_t *in, int len, AchProfile *out);

#endif

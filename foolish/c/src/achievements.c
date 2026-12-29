// achievements.c - Pure C achievement evaluation engine (achievements.h).
#include "achievements.h"
#include <string.h>

static const AchDef ACH_DEFS[ACH_COUNT] = {
    [ACH_FIRST_WIN]             = { ACH_FIRST_WIN,             "ACH_FIRST_WIN",             "First Victory",         "Win your first game of Foolish.",                                     false },
    [ACH_WINS_10]               = { ACH_WINS_10,               "ACH_WINS_10",               "Seasoned Player",       "Win 10 games of Foolish.",                                            false },
    [ACH_WINS_100]              = { ACH_WINS_100,              "ACH_WINS_100",              "Durak Veteran",         "Win 100 games of Foolish.",                                           false },
    [ACH_BEAT_RANDOM]           = { ACH_BEAT_RANDOM,           "ACH_BEAT_RANDOM",           "Beginner's Luck",       "Beat the Random bot for the first time.",                             false },
    [ACH_BEAT_SIMPLE_HEURISTIC] = { ACH_BEAT_SIMPLE_HEURISTIC, "ACH_BEAT_SIMPLE_HEURISTIC", "Rule of Thumb",         "Beat the Simple Heuristic bot for the first time.",                   false },
    [ACH_BEAT_HANDWRITTEN]      = { ACH_BEAT_HANDWRITTEN,      "ACH_BEAT_HANDWRITTEN",      "By the Book",           "Beat the Handwritten bot for the first time.",                        false },
    [ACH_BEAT_ESPRESSO]         = { ACH_BEAT_ESPRESSO,         "ACH_BEAT_ESPRESSO",         "Short Shot",            "Beat the Espresso bot for the first time.",                           false },
    [ACH_BEAT_ROBUSTA]          = { ACH_BEAT_ROBUSTA,          "ACH_BEAT_ROBUSTA",          "Dark Roast",            "Beat the Robusta bot for the first time.",                            false },
    [ACH_BEAT_FIRECRACKER]      = { ACH_BEAT_FIRECRACKER,      "ACH_BEAT_FIRECRACKER",      "Spark",                 "Beat the Firecracker bot for the first time.",                        false },
    [ACH_BEAT_GUNPOWDER]        = { ACH_BEAT_GUNPOWDER,        "ACH_BEAT_GUNPOWDER",        "Black Match",           "Beat the Gunpowder bot for the first time.",                          false },
    [ACH_BEAT_BLACKPOWDER]      = { ACH_BEAT_BLACKPOWDER,      "ACH_BEAT_BLACKPOWDER",      "Heavy Charge",          "Beat the Blackpowder bot for the first time.",                        false },
    [ACH_BEAT_CORDITE]          = { ACH_BEAT_CORDITE,          "ACH_BEAT_CORDITE",          "Smokeless",             "Beat the Cordite bot for the first time.",                            false },
    [ACH_BEAT_OCTOGEN]          = { ACH_BEAT_OCTOGEN,          "ACH_BEAT_OCTOGEN",          "Grandmaster of Durak",  "Beat the Octogen bot for the first time.",                            false },
    [ACH_FIRST_ATTACK]          = { ACH_FIRST_ATTACK,          "ACH_FIRST_ATTACK",          "First Blood",           "Play your first attack or throw-in.",                                 false },
    [ACH_FIRST_COVER]           = { ACH_FIRST_COVER,           "ACH_FIRST_COVER",           "Shield Up",             "Cover an attacking card for the first time.",                         false },
    [ACH_FIRST_PASS]            = { ACH_FIRST_PASS,            "ACH_FIRST_PASS",            "Pass the Buck",         "Transfer an attack to the next player for the first time.",           false },
    [ACH_COVER_6_WITH_7]        = { ACH_COVER_6_WITH_7,        "ACH_COVER_6_WITH_7",        "67",                    "Cover a 6 with a 7.",                                                 false },
    [ACH_COVER_6_WITH_9]        = { ACH_COVER_6_WITH_9,        "ACH_COVER_6_WITH_9",        "Nice",                  "Cover a 6 with a 9.",                                                 false },
    [ACH_QUADRUPLE_ATTACK]      = { ACH_QUADRUPLE_ATTACK,      "ACH_QUADRUPLE_ATTACK",      "Quadruple Attack",      "Attack or throw in with all four cards of the same rank in a bout.",  false },
    [ACH_WIN_LAST_NONTRUMP_678] = { ACH_WIN_LAST_NONTRUMP_678, "ACH_WIN_LAST_NONTRUMP_678", "Humble Finisher",       "Win with your final move being a non-trump 6, 7, or 8.",              false },
    [ACH_WIN_NO_TRUMP_EVER]     = { ACH_WIN_NO_TRUMP_EVER,     "ACH_WIN_NO_TRUMP_EVER",     "No Trumps Needed",      "Win a game without ever holding a trump card.",                       false },
    [ACH_COVER_ALL_6_PLUS]      = { ACH_COVER_ALL_6_PLUS,      "ACH_COVER_ALL_6_PLUS",      "Full Wall",             "Cover using 6 or more cards in a single bout.",                       false },
    [ACH_STALEMATE]             = { ACH_STALEMATE,             "ACH_STALEMATE",             "Stalemate",             "Finish a game in a stalemate.",                                       true  },
    [ACH_COVER_4OAK_WITH_4OAK]  = { ACH_COVER_4OAK_WITH_4OAK,  "ACH_COVER_4OAK_WITH_4OAK",  "Four for Four",         "Cover four of a kind with four of a kind in the same bout.",          false },
    [ACH_PASS_CHAIN_3]          = { ACH_PASS_CHAIN_3,          "ACH_PASS_CHAIN_3",          "Hot Potato",            "Pass the attack 3 times in a single bout.",                           false },
    [ACH_PASS_CHAIN_4]          = { ACH_PASS_CHAIN_4,          "ACH_PASS_CHAIN_4",          "Relay Race",            "Pass the attack 4 times in a single bout.",                           false },
    [ACH_ROYAL_FLUSH]           = { ACH_ROYAL_FLUSH,           "ACH_ROYAL_FLUSH",           "Royal Flush",           "Hold 10, J, Q, K, and A of the same suit in your hand at once.",      false },
    [ACH_WIN_NO_ATTACK]         = { ACH_WIN_NO_ATTACK,         "ACH_WIN_NO_ATTACK",         "Pacifist",              "Win a game without ever attacking or throwing in.",                   true  },
    [ACH_WIN_NO_COVER]          = { ACH_WIN_NO_COVER,          "ACH_WIN_NO_COVER",          "Untouchable",           "Win a game without ever covering a card.",                            false },
    [ACH_HOLD_12_AND_WIN]       = { ACH_HOLD_12_AND_WIN,       "ACH_HOLD_12_AND_WIN",       "Heavy Burden",          "Hold 12 or more cards at once and still win the game.",               false },
    [ACH_COMEBACK_VS_1_CARD]    = { ACH_COMEBACK_VS_1_CARD,    "ACH_COMEBACK_VS_1_CARD",    "Against the Wall",      "Have the only remaining opponent hold 1 card and still win.",         false },
    [ACH_USE_LADDER]            = { ACH_USE_LADDER,            "ACH_USE_LADDER",            "Ladder Climber",        "Play a game on the bot ladder.",                                      false },
    [ACH_THREE_SIXES]           = { ACH_THREE_SIXES,           "ACH_THREE_SIXES",           "Triple Sixes",          "Hold or attack with three 6s at once.",                               false },
};

int ach_count(void) { return ACH_COUNT; }

const AchDef *ach_def(AchId id) {
    if (id < 0 || id >= ACH_COUNT) return NULL;
    return &ACH_DEFS[id];
}

int ach_find_by_api_name(const char *api_name) {
    if (!api_name) return -1;
    for (int i = 0; i < ACH_COUNT; i++) {
        if (strcmp(ACH_DEFS[i].api_name, api_name) == 0) return i;
    }
    return -1;
}

int ach_for_bot_key(const char *bot_key) {
    if (!bot_key) return -1;
    if (strcmp(bot_key, "random") == 0)           return ACH_BEAT_RANDOM;
    if (strcmp(bot_key, "simple_heuristic") == 0) return ACH_BEAT_SIMPLE_HEURISTIC;
    if (strcmp(bot_key, "handwritten") == 0)      return ACH_BEAT_HANDWRITTEN;
    if (strcmp(bot_key, "espresso") == 0)         return ACH_BEAT_ESPRESSO;
    if (strcmp(bot_key, "robusta") == 0)          return ACH_BEAT_ROBUSTA;
    if (strcmp(bot_key, "firecracker") == 0)      return ACH_BEAT_FIRECRACKER;
    if (strcmp(bot_key, "gunpowder") == 0)        return ACH_BEAT_GUNPOWDER;
    if (strcmp(bot_key, "blackpowder") == 0)      return ACH_BEAT_BLACKPOWDER;
    if (strcmp(bot_key, "cordite") == 0)          return ACH_BEAT_CORDITE;
    if (strcmp(bot_key, "octogen") == 0)          return ACH_BEAT_OCTOGEN;
    return -1;
}

static uint64_t grant(AchProfile *p, AchId id) {
    if (!p || id < 0 || id >= ACH_COUNT) return 0;
    uint64_t bit = 1ULL << (uint32_t)id;
    if (p->unlocked_mask & bit) return 0;
    p->unlocked_mask |= bit;
    return bit;
}

void ach_tracker_init(AchMatchTracker *t, int viewer_seat, int trump_suit, bool is_ladder) {
    memset(t, 0, sizeof *t);
    t->viewer_seat = (int8_t)viewer_seat;
    t->trump_suit  = (int8_t)trump_suit;
    t->is_ladder   = is_ladder;
}

static void record_last_move(AchMatchTracker *t, const Card *cards, int count) {
    if (!cards || count <= 0) return;
    int n = count > 8 ? 8 : count;
    memcpy(t->last_move_cards, cards, (size_t)n * sizeof(Card));
    t->last_move_count = n;
    t->last_move_valid = true;
}

uint64_t ach_on_hand_state(AchMatchTracker *t, AchProfile *p,
                           const Card *hand, int hand_len,
                           const int *seat_hand_counts, const bool *seat_active, int num_players) {
    if (!t || !p) return 0;
    uint64_t unlocked = 0;

    if (t->is_ladder) unlocked |= grant(p, ACH_USE_LADDER);

    if (hand_len >= 12) t->ever_held_12_plus = true;

    // Check trump possession, royal flush (10,J,Q,K,A of same suit), and 3x 6s.
    uint8_t royal_bits[NUM_SUITS] = { 0, 0, 0, 0 };
    int six_count = 0;
    for (int i = 0; i < hand_len; i++) {
        Card c = hand[i];
        if (c.suit < 0 || c.suit >= NUM_SUITS) continue;
        if (c.suit == t->trump_suit) t->ever_held_trump = true;
        if (c.value == ACH_VAL_6) six_count++;
        if (c.value >= ACH_VAL_10 && c.value <= ACH_VAL_A) {
            royal_bits[c.suit] |= (uint8_t)(1U << (c.value - ACH_VAL_10));
        }
    }
    for (int s = 0; s < NUM_SUITS; s++) {
        if (royal_bits[s] == 0x1F) unlocked |= grant(p, ACH_ROYAL_FLUSH);
    }
    if (six_count >= 3) unlocked |= grant(p, ACH_THREE_SIXES);

    // Check "only remaining opponent holds 1 card".
    if (seat_hand_counts && seat_active && num_players > 1) {
        int active_opps = 0;
        int sole_opp_cards = -1;
        for (int s = 0; s < num_players; s++) {
            if (s == t->viewer_seat) continue;
            if (seat_active[s]) {
                active_opps++;
                sole_opp_cards = seat_hand_counts[s];
            }
        }
        if (active_opps == 1 && sole_opp_cards == 1) {
            t->saw_only_opp_with_1_card = true;
        }
    }

    return unlocked;
}

uint64_t ach_on_attack(AchMatchTracker *t, AchProfile *p, int actor_seat,
                       const Card *cards, int count) {
    if (!t || !p || !cards || count <= 0) return 0;
    uint64_t unlocked = 0;

    int sixes_in_move = 0;
    for (int i = 0; i < count; i++) {
        int v = cards[i].value;
        if (v >= 0 && v < 16) t->bout_attack_rank_counts[v]++;
        if (v == ACH_VAL_6) sixes_in_move++;
    }

    if (actor_seat == t->viewer_seat) {
        t->ever_attacked = true;
        record_last_move(t, cards, count);
        unlocked |= grant(p, ACH_FIRST_ATTACK);
        if (sixes_in_move >= 3) unlocked |= grant(p, ACH_THREE_SIXES);
        for (int v = 0; v < 16; v++) {
            if (t->bout_attack_rank_counts[v] >= 4) {
                unlocked |= grant(p, ACH_QUADRUPLE_ATTACK);
                break;
            }
        }
    }
    return unlocked;
}

uint64_t ach_on_cover(AchMatchTracker *t, AchProfile *p, int actor_seat,
                      const Card *attack_cards, const Card *cover_cards, int count,
                      int hand_after) {
    if (!t || !p || !attack_cards || !cover_cards || count <= 0) return 0;
    uint64_t unlocked = 0;

    for (int i = 0; i < count; i++) {
        int cv = cover_cards[i].value;
        if (cv >= 0 && cv < 16) t->bout_cover_rank_counts[cv]++;
    }

    if (actor_seat == t->viewer_seat) {
        t->ever_covered = true;
        t->bout_covers_by_viewer += count;
        record_last_move(t, cover_cards, count);
        unlocked |= grant(p, ACH_FIRST_COVER);

        for (int i = 0; i < count; i++) {
            if (attack_cards[i].value == ACH_VAL_6 && cover_cards[i].value == ACH_VAL_7) {
                unlocked |= grant(p, ACH_COVER_6_WITH_7);
            }
            if (attack_cards[i].value == ACH_VAL_6 && cover_cards[i].value == ACH_VAL_9) {
                unlocked |= grant(p, ACH_COVER_6_WITH_9);
            }
        }

        if (t->bout_covers_by_viewer >= 6 && hand_after >= 0) {
            unlocked |= grant(p, ACH_COVER_ALL_6_PLUS);
        }

        // Cover 4 of a kind with 4 of a kind in the same bout.
        bool atk_4oak = false, cov_4oak = false;
        for (int v = 0; v < 16; v++) {
            if (t->bout_attack_rank_counts[v] >= 4) atk_4oak = true;
            if (t->bout_cover_rank_counts[v] >= 4)  cov_4oak = true;
        }
        if (atk_4oak && cov_4oak) {
            unlocked |= grant(p, ACH_COVER_4OAK_WITH_4OAK);
        }
    }
    return unlocked;
}

uint64_t ach_on_pass(AchMatchTracker *t, AchProfile *p, int actor_seat,
                     const Card *cards, int count) {
    if (!t || !p || !cards || count <= 0) return 0;
    uint64_t unlocked = 0;

    t->pass_chain++;
    for (int i = 0; i < count; i++) {
        int v = cards[i].value;
        if (v >= 0 && v < 16) t->bout_attack_rank_counts[v]++;
    }

    if (actor_seat == t->viewer_seat) {
        record_last_move(t, cards, count);
        unlocked |= grant(p, ACH_FIRST_PASS);
        if (t->pass_chain >= 3) unlocked |= grant(p, ACH_PASS_CHAIN_3);
        if (t->pass_chain >= 4) unlocked |= grant(p, ACH_PASS_CHAIN_4);
    }
    return unlocked;
}

void ach_on_bout_end(AchMatchTracker *t) {
    if (!t) return;
    t->pass_chain = 0;
    t->bout_covers_by_viewer = 0;
    memset(t->bout_attack_rank_counts, 0, sizeof t->bout_attack_rank_counts);
    memset(t->bout_cover_rank_counts, 0, sizeof t->bout_cover_rank_counts);
}

uint64_t ach_on_game_over(AchMatchTracker *t, AchProfile *p,
                          bool viewer_won, bool is_stalemate,
                          const char *const *beaten_bot_keys, int num_beaten_bots) {
    if (!t || !p) return 0;
    uint64_t unlocked = 0;

    p->total_games++;
    if (t->is_ladder) unlocked |= grant(p, ACH_USE_LADDER);
    if (is_stalemate) unlocked |= grant(p, ACH_STALEMATE);

    if (viewer_won) {
        p->total_wins++;
        if (p->total_wins >= 1)   unlocked |= grant(p, ACH_FIRST_WIN);
        if (p->total_wins >= 10)  unlocked |= grant(p, ACH_WINS_10);
        if (p->total_wins >= 100) unlocked |= grant(p, ACH_WINS_100);

        if (!t->ever_held_trump)          unlocked |= grant(p, ACH_WIN_NO_TRUMP_EVER);
        if (!t->ever_attacked)            unlocked |= grant(p, ACH_WIN_NO_ATTACK);
        if (!t->ever_covered)             unlocked |= grant(p, ACH_WIN_NO_COVER);
        if (t->ever_held_12_plus)         unlocked |= grant(p, ACH_HOLD_12_AND_WIN);
        if (t->saw_only_opp_with_1_card)  unlocked |= grant(p, ACH_COMEBACK_VS_1_CARD);

        // Win with last move being a non-trump 6, 7, or 8 (all cards in the final move).
        if (t->last_move_valid && t->last_move_count > 0) {
            bool all_nontrump_678 = true;
            for (int i = 0; i < t->last_move_count; i++) {
                Card c = t->last_move_cards[i];
                if (c.suit == t->trump_suit || c.value < ACH_VAL_6 || c.value > ACH_VAL_8) {
                    all_nontrump_678 = false;
                    break;
                }
            }
            if (all_nontrump_678) unlocked |= grant(p, ACH_WIN_LAST_NONTRUMP_678);
        }

        if (beaten_bot_keys && num_beaten_bots > 0) {
            for (int i = 0; i < num_beaten_bots; i++) {
                int aid = ach_for_bot_key(beaten_bot_keys[i]);
                if (aid >= 0) unlocked |= grant(p, (AchId)aid);
            }
        }
    }

    return unlocked;
}

static void put_u32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)(v & 0xFF);
    p[1] = (uint8_t)((v >> 8) & 0xFF);
    p[2] = (uint8_t)((v >> 16) & 0xFF);
    p[3] = (uint8_t)((v >> 24) & 0xFF);
}
static uint32_t get_u32(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

int ach_profile_encode(const AchProfile *p, uint8_t *out, int cap) {
    if (!p || !out || cap < ACH_PROFILE_WIRE_SIZE) return -1;
    out[0] = 'F'; out[1] = 'A'; out[2] = 'C'; out[3] = 1; // Foolish Achievements v1
    put_u32(out + 4,  (uint32_t)(p->unlocked_mask & 0xFFFFFFFFULL));
    put_u32(out + 8,  (uint32_t)(p->unlocked_mask >> 32));
    put_u32(out + 12, p->total_wins);
    put_u32(out + 16, p->total_games);
    return ACH_PROFILE_WIRE_SIZE;
}

bool ach_profile_decode(const uint8_t *in, int len, AchProfile *out) {
    if (!in || !out || len < ACH_PROFILE_WIRE_SIZE) return false;
    if (in[0] != 'F' || in[1] != 'A' || in[2] != 'C' || in[3] != 1) return false;
    uint64_t lo = get_u32(in + 4);
    uint64_t hi = get_u32(in + 8);
    out->unlocked_mask = lo | (hi << 32);
    out->total_wins    = get_u32(in + 12);
    out->total_games   = get_u32(in + 16);
    return true;
}

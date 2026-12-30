// achievements_test.c - Unit tests for all Steam achievements in achievements.c.
#include "achievements.h"
#include "bot_roster.h"
#include "bots.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static Card C(int suit, int val) { return (Card){ .suit = (int8_t)suit, .value = (int8_t)val }; }

static void test_metadata_and_bots(void) {
    assert(ach_count() == ACH_COUNT);
    for (int i = 0; i < ACH_COUNT; i++) {
        const AchDef *d = ach_def((AchId)i);
        assert(d != NULL);
        assert((int)d->id == i);
        assert(d->api_name && d->api_name[0]);
        assert(d->title && d->title[0]);
        assert(ach_find_by_api_name(d->api_name) == i);
    }
    // One for each bot that the website deals, by the city its players see, and for no other.
    int beat = 0;
    for (int i = 0; i < bot_roster_count(); i++) {
        const BotDef *b = bot_roster_at(i);
        const int id = ach_for_bot_key(b->key);
        assert((id >= 0) == (b->seeded != 0));
        if (id < 0) continue;
        char want[64];
        snprintf(want, sizeof want, "Beat %s for the first time.", b->city);
        assert(strcmp(ach_def((AchId)id)->description, want) == 0);
        beat++;
    }
    int with_key = 0;
    for (int i = 0; i < ACH_COUNT; i++) with_key += ach_def((AchId)i)->bot_key != NULL;
    assert(beat == 8 && with_key == beat);
    assert(ach_for_bot_key("random") == ACH_BEAT_RANDOM);
    assert(ach_for_bot_key("fusion") == ACH_BEAT_FUSION);
    assert(ach_for_bot_key("cordite") == ACH_BEAT_CORDITE);
    assert(ach_for_bot_key("octogen") == ACH_BEAT_OCTOGEN);
    assert(ach_for_bot_key("unknown") == -1);
}

static void test_cover_and_attack_achievements(void) {
    AchProfile p = {0};
    AchMatchTracker t;
    ach_tracker_init(&t, 0, SUIT_HEARTS);

    // 67 & Nice
    Card a6 = C(SUIT_SPADES, ACH_VAL_6);
    Card c7 = C(SUIT_SPADES, ACH_VAL_7);
    Card c9 = C(SUIT_SPADES, ACH_VAL_9);
    uint64_t u = ach_on_cover(&t, &p, 0, &a6, &c7, 1, 5);
    assert(u & (1ULL << ACH_FIRST_COVER));
    assert(u & (1ULL << ACH_COVER_6_WITH_7));
    u = ach_on_cover(&t, &p, 0, &a6, &c9, 1, 4);
    assert(u & (1ULL << ACH_COVER_6_WITH_9));

    // Cover 6+ cards in one bout
    Card bulk_a[4] = { C(SUIT_CLUBS, ACH_VAL_6), C(SUIT_CLUBS, ACH_VAL_7), C(SUIT_CLUBS, ACH_VAL_8), C(SUIT_CLUBS, ACH_VAL_9) };
    Card bulk_c[4] = { C(SUIT_CLUBS, ACH_VAL_10), C(SUIT_CLUBS, ACH_VAL_J), C(SUIT_CLUBS, ACH_VAL_Q), C(SUIT_CLUBS, ACH_VAL_K) };
    u = ach_on_cover(&t, &p, 0, bulk_a, bulk_c, 4, 0);
    assert(u & (1ULL << ACH_COVER_ALL_6_PLUS));
    ach_on_bout_end(&t);

    // Four of a rank on the table, two of them mine and in two moves: not a quadruple attack.
    Card eights[4] = { C(0, ACH_VAL_8), C(1, ACH_VAL_8), C(2, ACH_VAL_8), C(3, ACH_VAL_8) };
    u = ach_on_attack(&t, &p, 1, eights, 2);
    u |= ach_on_attack(&t, &p, 0, eights + 2, 1);
    u |= ach_on_attack(&t, &p, 0, eights + 3, 1);
    assert(u & (1ULL << ACH_FIRST_ATTACK));
    assert(!(u & (1ULL << ACH_QUADRUPLE_ATTACK)));
    ach_on_bout_end(&t);

    // Holding three 6s alone must NOT unlock Triple Sixes; attacking with three 6s must.
    Card held_sixes[3] = { C(0, ACH_VAL_6), C(1, ACH_VAL_6), C(2, ACH_VAL_6) };
    u = ach_on_hand_state(&t, &p, held_sixes, 3, NULL, NULL, 0);
    assert(!(u & (1ULL << ACH_THREE_SIXES)));
    u = ach_on_attack(&t, &p, 0, held_sixes, 3);
    assert(u & (1ULL << ACH_THREE_SIXES));
    ach_on_bout_end(&t);

    // Quadruple attack & 4-of-a-kind covered by 4-of-a-kind
    Card four_sixes[4] = { C(0, ACH_VAL_6), C(1, ACH_VAL_6), C(2, ACH_VAL_6), C(3, ACH_VAL_6) };
    u = ach_on_attack(&t, &p, 0, four_sixes, 4);
    assert(u & (1ULL << ACH_QUADRUPLE_ATTACK));

    Card four_aces[4] = { C(0, ACH_VAL_A), C(1, ACH_VAL_A), C(2, ACH_VAL_A), C(3, ACH_VAL_A) };
    u = ach_on_cover(&t, &p, 0, four_sixes, four_aces, 4, 2);
    assert(u & (1ULL << ACH_COVER_4OAK_WITH_4OAK));
}

static void test_pass_chains_and_hands(void) {
    AchProfile p = {0};
    AchMatchTracker t;
    ach_tracker_init(&t, 0, SUIT_DIAMONDS);

    // Pass chain 3x and 4x
    Card pass_card = C(SUIT_SPADES, ACH_VAL_8);
    ach_on_pass(&t, &p, 1, &pass_card, 1);
    ach_on_pass(&t, &p, 2, &pass_card, 1);
    uint64_t u = ach_on_pass(&t, &p, 0, &pass_card, 1);
    assert(u & (1ULL << ACH_FIRST_PASS));
    assert(u & (1ULL << ACH_PASS_CHAIN_3));
    assert(!(u & (1ULL << ACH_PASS_CHAIN_4)));
    u = ach_on_pass(&t, &p, 0, &pass_card, 1);
    assert(u & (1ULL << ACH_PASS_CHAIN_4));

    // Royal flush + 12+ cards + comeback vs 1 card
    Card hand[12] = {
        C(SUIT_SPADES, ACH_VAL_10), C(SUIT_SPADES, ACH_VAL_J), C(SUIT_SPADES, ACH_VAL_Q),
        C(SUIT_SPADES, ACH_VAL_K),  C(SUIT_SPADES, ACH_VAL_A),
        C(SUIT_CLUBS, ACH_VAL_6),   C(SUIT_CLUBS, ACH_VAL_7),  C(SUIT_CLUBS, ACH_VAL_8),
        C(SUIT_CLUBS, ACH_VAL_9),   C(SUIT_CLUBS, ACH_VAL_10), C(SUIT_CLUBS, ACH_VAL_J),
        C(SUIT_CLUBS, ACH_VAL_Q),
    };
    int counts[2] = { 12, 1 };
    bool active[2] = { true, true };
    u = ach_on_hand_state(&t, &p, hand, 12, counts, active, 2);
    assert(u & (1ULL << ACH_ROYAL_FLUSH));

    // Finish with non-trump 8, no trump ever held, no attacks, no covers
    Card final_move = C(SUIT_SPADES, ACH_VAL_8);
    ach_on_pass(&t, &p, 0, &final_move, 1);
    const char *bots[1] = { "octogen" };
    u = ach_on_game_over(&t, &p, true, false, bots, 1);
    assert(u & (1ULL << ACH_FIRST_WIN));
    assert(u & (1ULL << ACH_BEAT_OCTOGEN));
    assert(u & (1ULL << ACH_WIN_NO_TRUMP_EVER));
    assert(u & (1ULL << ACH_WIN_NO_ATTACK));
    assert(u & (1ULL << ACH_WIN_NO_COVER));
    assert(u & (1ULL << ACH_HOLD_12_AND_WIN));
    assert(u & (1ULL << ACH_COMEBACK_VS_1_CARD));
    assert(u & (1ULL << ACH_WIN_LAST_NONTRUMP_678));
}

static void test_milestones_stalemate_and_wire(void) {
    AchProfile p = {0};
    p.total_wins = 9;
    AchMatchTracker t;
    ach_tracker_init(&t, 0, SUIT_HEARTS);
    uint64_t u = ach_on_game_over(&t, &p, true, true, NULL, 0);
    assert(u & (1ULL << ACH_WINS_10));
    assert(u & (1ULL << ACH_STALEMATE));

    p.total_wins = 99;
    u = ach_on_game_over(&t, &p, true, false, NULL, 0);
    assert(u & (1ULL << ACH_WINS_100));

    uint8_t buf[ACH_PROFILE_WIRE_SIZE];
    assert(ach_profile_encode(&p, buf, sizeof buf) == ACH_PROFILE_WIRE_SIZE);
    AchProfile p2 = {0};
    assert(ach_profile_decode(buf, sizeof buf, &p2));
    assert(p2.unlocked_mask == p.unlocked_mask);
    assert(p2.total_wins == p.total_wins);
    assert(p2.total_games == p.total_games);
    buf[3] = 1;    // version 1 had other ids at these bits
    assert(!ach_profile_decode(buf, sizeof buf, &p2));
}

int main(void) {
    test_metadata_and_bots();
    test_cover_and_attack_achievements();
    test_pass_chains_and_hands();
    test_milestones_stalemate_and_wire();
    printf("ok achievements_test: all %d achievements verified\n", ach_count());
    return 0;
}

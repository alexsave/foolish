// foolish_bridge_test.c - End-to-end native C test of the Godot desktop bridge.
#include "foolish_bridge.h"
#include "steam_bridge.h"

#include <assert.h>
#include <stdio.h>
#include <string.h>

static void test_full_local_game_and_achievements(void) {
    fb_set_fixed_seed(0x123456789ABCDEF0ULL);
    assert(fb_init(480));
    assert(fb_bot_count() >= 10);

    const char *bots[1] = { "random" };
    assert(fb_new_local_game(2, bots, false, true));

    FbSnapshot snap;
    fb_get_snapshot(&snap);
    assert(snap.status == GAME_STATUS_PLAYING);
    assert(snap.num_players == 2);
    assert(snap.viewer_hand_len == 6);
    assert(snap.hand_counts[1] == 6);

    // Play a complete game to GAME_OVER using real kernel moves.
    LegalMove moves[256];
    int safety = 0;
    while (snap.status == GAME_STATUS_PLAYING && safety < 2000) {
        safety++;
        bool bot_acted = fb_step_bot();
        fb_get_snapshot(&snap);
        if (snap.status == GAME_STATUS_GAME_OVER) break;
        if (bot_acted) continue;

        int n = fb_legal_moves(moves, 256);
        bool human_acted = false;
        for (int i = 0; i < n; i++) {
            const LegalMove *m = &moves[i];
            if (m->type == MOVE_WAIT) continue;
            if (m->type == MOVE_ATTACK && fb_play_attack(m->cards, m->n_cards)) { human_acted = true; break; }
            if (m->type == MOVE_COVER  && m->n_cards >= 1 && fb_play_cover(m->attack_cards[0], m->cards[0])) { human_acted = true; break; }
            if (m->type == MOVE_PASS   && fb_play_pass(m->cards, m->n_cards)) { human_acted = true; break; }
            if (m->type == MOVE_GOOD   && fb_play_done()) { human_acted = true; break; }
            if (m->type == MOVE_PICKUP && fb_play_take()) { human_acted = true; break; }
        }
        fb_get_snapshot(&snap);
        assert(human_acted || snap.status == GAME_STATUS_GAME_OVER);
    }

    assert(snap.status == GAME_STATUS_GAME_OVER);
    const AchProfile *prof = fb_ach_profile();
    assert(prof->total_games == 1);
    assert(ach_is_unlocked(prof, ACH_USE_LADDER));

    // Save and reload binary profile.
    const char *tmp = "/tmp/foolish_bridge_profile.bin";
    assert(fb_save_profile(tmp));
    assert(fb_load_profile(tmp));

    // Verify Steam OIDC binary wire encoder (CBW_V=1, CBW_OIDC=7, CBW_IDP_STEAM=2).
    uint8_t wire[512];
    int wlen = fb_encode_steam_oidc_request("deadbeef01", "foolish", "Alex", false, wire, (int)sizeof wire);
    assert(wlen > 0);
    assert(wire[0] == 1 && wire[1] == 7 && wire[2] == 2 && wire[3] == 0);
    assert(wire[4] == 10 && wire[5] == 0); // ticket length = 10

    fb_shutdown();
}

static void test_eight_player_match(void) {
    fb_set_fixed_seed(0x8888777766665555ULL);
    assert(fb_init(480));

    const char *bots[7] = { "random", "random", "random", "random", "random", "random", "random" };
    assert(fb_new_local_game(8, bots, false, false));

    FbSnapshot snap;
    fb_get_snapshot(&snap);
    assert(snap.status == GAME_STATUS_PLAYING);
    assert(snap.num_players == 8);
    assert(snap.viewer_hand_len == 6);
    // 8 players use the 52-card deck: 48 dealt, 1 flipped trump, 3 left in stock.
    assert(snap.deck_count == 3);
    assert(!card_is_none(snap.trump_card));

    LegalMove moves[256];
    int safety = 0;
    while (snap.status == GAME_STATUS_PLAYING && safety < 5000) {
        safety++;
        bool bot_acted = fb_step_bot();
        fb_get_snapshot(&snap);
        if (snap.status == GAME_STATUS_GAME_OVER) break;
        if (bot_acted) continue;

        int n = fb_legal_moves(moves, 256);
        bool human_acted = false;
        for (int i = 0; i < n; i++) {
            const LegalMove *m = &moves[i];
            if (m->type == MOVE_WAIT) continue;
            if (m->type == MOVE_ATTACK && fb_play_attack(m->cards, m->n_cards)) { human_acted = true; break; }
            if (m->type == MOVE_COVER  && m->n_cards >= 1 && fb_play_cover(m->attack_cards[0], m->cards[0])) { human_acted = true; break; }
            if (m->type == MOVE_PASS   && fb_play_pass(m->cards, m->n_cards)) { human_acted = true; break; }
            if (m->type == MOVE_GOOD   && fb_play_done()) { human_acted = true; break; }
            if (m->type == MOVE_PICKUP && fb_play_take()) { human_acted = true; break; }
        }
        fb_get_snapshot(&snap);
        assert(human_acted || snap.status == GAME_STATUS_GAME_OVER);
    }
    assert(snap.status == GAME_STATUS_GAME_OVER);
    fb_shutdown();
}

int main(void) {
    test_full_local_game_and_achievements();
    test_eight_player_match();
    printf("ok foolish_bridge_test: 2P and 8P kernel matches, achievements, profile I/O, and Steam wire verified\n");
    return 0;
}

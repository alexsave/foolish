// foolish_bridge_test.c - End-to-end native C test of the Godot desktop bridge.
#include "foolish_bridge.h"
#include "steam_bridge.h"
#include "ask.h"
#include "i18n_table.h"
#include "netwire.h"
#include "qr.h"
#include "server_lists.h"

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

static void test_lobby_asks(void) {
    uint8_t b[ASK_BYTES_MAX];
    TableAsk a;
    int n = fb_encode_lobby_ask(ASK_REARRANGE_PLAYERS, "abc123", "id-b,id-a,id-long", false, b, (int)sizeof b);
    assert(n > 0 && ask_decode(b, n, &a) == ASK_OK);
    assert(a.kind == ASK_REARRANGE_PLAYERS && a.n_order == 3 && a.gid_len == 6 && !memcmp(a.gid, "abc123", 6));
    assert(a.order[0].len == 4 && !memcmp(a.order[0].id, "id-b", 4) && a.order[2].len == 7);
    assert(fb_encode_lobby_ask(ASK_REARRANGE_PLAYERS, "abc123", "a,b,c,d,e,f,g,h,i", false, b, (int)sizeof b) < 0);

    n = fb_encode_lobby_ask(ASK_UPDATE_NAME, "abc123", "Туз", false, b, (int)sizeof b);
    assert(n > 0 && ask_decode(b, n, &a) == ASK_OK && a.title_len == 6 && !memcmp(a.title, "Туз", 6));

    n = fb_encode_lobby_ask(ASK_EXIT, "abc123", "bot-1", true, b, (int)sizeof b);
    assert(n > 0 && ask_decode(b, n, &a) == ASK_OK && a.bot_len == 5 && a.player_len == 0);
    n = fb_encode_lobby_ask(ASK_EXIT, "abc123", "user-1", false, b, (int)sizeof b);
    assert(n > 0 && ask_decode(b, n, &a) == ASK_OK && a.bot_len == 0 && a.player_len == 6);

    n = fb_encode_lobby_ask(ASK_JOIN, "abc123", "", false, b, (int)sizeof b);
    assert(n > 0 && ask_decode(b, n, &a) == ASK_OK && a.kind == ASK_JOIN);
    assert(fb_encode_lobby_ask(ASK_JOIN, "", "", false, b, (int)sizeof b) < 0);

    // A bot's UUID fills its field to the last byte.
    const char *uuid = "176d94a4-71f2-4542-9510-5603e52058d1";
    n = fb_encode_ask(ASK_ADD_BOT, "abc123", uuid, true, b, (int)sizeof b);
    assert(n > 0 && ask_decode(b, n, &a) == ASK_OK && a.bot_len == 36 && !memcmp(a.bot, uuid, 36));
    assert(fb_encode_ask(ASK_ADD_BOT, "abc123", "176d94a4-71f2-4542-9510-5603e52058d12", true, b, (int)sizeof b) < 0);
}

static int field(char *to, const char *s) { memcpy(to, s, strlen(s)); return (int)strlen(s); }

static void test_server_lists(void) {
    uint8_t b[4096];
    int32_t v[64];
    char s[128];

    // Bots come out in ladder order, then by number, whatever order the server has.
    static const char *const bots[4][2] = {
        { "%Moscow 2", "octogen" }, { "%Miami 10", "random" }, { "%Moscow 1", "octogen" }, { "%Miami 2", "random" } };
    int at = nw_list_head(NW_BOTS, 4, b, (int)sizeof b);
    for (int i = 0; i < 4; i++) {
        NwBot r;
        memset(&r, 0, sizeof r);
        r.id_len = (uint8_t)field(r.id, bots[i][0] + 1);
        r.nickname_len = (uint8_t)field(r.nickname, bots[i][0]);
        r.key_len = (uint8_t)field(r.key, bots[i][1]);
        at += nw_put_bot(&r, b + at, (int)sizeof b - at);
    }
    assert(fl_load(FL_BOTS, b, at) == 4);
    assert(fl_load(FL_BOTS, b, at - 1) == -1 && fl_load(FL_BOARD, b, at) == -1);
    assert(fl_text(FL_BOTS, 0, 1, s, (int)sizeof s) > 0 && !strcmp(s, "%Miami 2"));
    assert(fl_text(FL_BOTS, 1, 1, s, (int)sizeof s) > 0 && !strcmp(s, "%Miami 10"));
    assert(fl_text(FL_BOTS, 2, 0, s, (int)sizeof s) > 0 && !strcmp(s, "Moscow 1"));
    assert(fl_text(FL_BOTS, 4, 0, s, (int)sizeof s) == -1);

    // The board is by rating, and equal ratings keep the server's order.
    static const struct { const char *name; uint32_t elo; } rows[4] = { { "A", 1200 }, { "B", 1300 }, { "", 1200 }, { "D", 1250 } };
    at = nw_list_head(NW_BOARD, 4, b, (int)sizeof b);
    for (int i = 0; i < 4; i++) {
        NwBoardRow r;
        memset(&r, 0, sizeof r);
        r.id_len = (uint8_t)field(r.id, "0123456789");
        r.name_len = (uint8_t)field(r.name, rows[i].name);
        r.rating = rows[i].elo;
        r.games = (uint32_t)i;
        at += nw_put_board(&r, b + at, (int)sizeof b - at);
    }
    assert(fl_load(FL_BOARD, b, at) == 4);
    static const char *const want[4] = { "B", "D", "A", "#01234567" };
    for (int i = 0; i < 4; i++) {
        fl_text(FL_BOARD, i, 1, s, (int)sizeof s);
        assert(!strcmp(s, want[i]));
        assert(fl_ints(FL_BOARD, i, v, 64) == 4 && v[0] == i + 1);
    }

    // Three games lost once of three; a row with no summary does not count.
    static const uint8_t ranks[4] = { 1, 3, 0, 2 };
    at = nw_history_head(1, 1234, 4, b, (int)sizeof b);
    for (int i = 0; i < 4; i++) {
        NwHistoryRow r;
        memset(&r, 0, sizeof r);
        r.id_len = (uint8_t)field(r.id, "replay");
        r.created_ms = 1700000000000ull;
        r.n_players = 3;
        r.rank = ranks[i];
        r.fool = i == 1 ? 0 : 2;
        r.duration_s = i == 0 ? NW_HISTORY_NO_TIME : 65;
        at += nw_put_history(&r, b + at, (int)sizeof b - at);
    }
    assert(fl_load(FL_HISTORY, b, at) == 3);
    assert(fl_ints(FL_HISTORY, FL_TOTALS, v, 64) == 5);
    assert(v[0] == 1 && v[1] == 1234 && v[2] == 3 && v[3] == 1 && v[4] == 67);
    assert(fl_ints(FL_HISTORY, 0, v, 64) == 7 && v[4] == -1 && v[5] == 1 && v[6] == 1700000000);
    assert(fl_ints(FL_HISTORY, 1, v, 64) == 7 && v[4] == 65 && v[5] == 0 && v[3] == 0);
    assert(fl_text(FL_HISTORY, 0, 12, s, (int)sizeof s) == 2 && !strcmp(s, "#3"));
}

// The rows that the website's encoder (qrcode.react) draws for this link.
static void test_qr(void) {
    static const char *const want[21] = {
        "#######..#..#.#######",
        "#.....#.#####.#.....#",
        "#.###.#...##..#.###.#",
        "#.###.#.#####.#.###.#",
        "#.###.#..##.#.#.###.#",
        "#.....#.##....#.....#",
        "#######.#.#.#.#######",
        ".........#...........",
        "#####.####...#.#.#.#.",
        ".#...#.##..###.##....",
        "#####.#.#........#...",
        "#..#...#...#.####....",
        "..#####...#.#.#..####",
        "........####..##.###.",
        "#######.#.###.....##.",
        "#.....#...###.#.#....",
        "#.###.#.##..##.##..##",
        "#.###.#.#..##.####...",
        "#.###.#.#..##.#......",
        "#.....#.##...#.###..#",
        "#######.##.##.##.....",
    };
    uint8_t m[QR_SIZE_MAX * QR_SIZE_MAX];
    assert(qr_encode("WWW.FOOLISH.CARDS/ABC123", m) == 21);
    for (int y = 0; y < 21; y++)
        for (int x = 0; x < 21; x++) assert(m[y * 21 + x] == (want[y][x] == '#'));
    assert(qr_encode("lower", m) == -1 && qr_encode("", m) == -1);
}

static void test_i18n(void) {
    assert(!strcmp(i18n_str("en", "join"), "Join"));
    assert(!strcmp(i18n_str("ru", "bot.random"), "Майами") && !strcmp(i18n_str("xx", "join"), "Join"));
    assert(i18n_str("en", "no such key") == NULL);
    int n = 0;
    for (; i18n_language(n, I18N_CODE); n++) assert(i18n_str(i18n_language(n, I18N_CODE), "join")[0]);
    assert(n == 25 && !strcmp(i18n_language(0, I18N_LABEL), "EN"));
}

int main(void) {
    test_i18n();
    test_lobby_asks();
    test_server_lists();
    test_qr();
    test_full_local_game_and_achievements();
    test_eight_player_match();
    printf("ok foolish_bridge_test: 2P and 8P kernel matches, achievements, profile I/O, Steam wire, lobby asks, server lists and QR verified\n");
    return 0;
}

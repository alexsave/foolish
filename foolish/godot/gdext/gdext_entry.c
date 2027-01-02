// gdext_entry.c - Pure C11 Godot 4 GDExtension exposing FoolishKernel.
#include "gdextension_interface.h"
#include "foolish_bridge.h"
#include "net_host.h"
#include "netclient.h"
#include "i18n_table.h"
#include "qr.h"
#include "server_lists.h"
#include "steam_app.h"
#include "steam_bridge.h"

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    uint8_t opaque[8];
} GdStringName;

typedef struct {
    uint8_t opaque[8];
} GdString;

typedef struct {
    uint8_t opaque[16];
} GdPackedInt32Array;

typedef struct {
    uint8_t opaque[16];
} GdPackedByteArray;

typedef struct {
    int dummy;
} FoolishKernelInstance;

static GDExtensionClassLibraryPtr g_lib = NULL;

static GDExtensionInterfaceStringNameNewWithUtf8Chars          g_sn_new = NULL;
static GDExtensionInterfaceStringNewWithUtf8Chars              g_str_new = NULL;
static GDExtensionInterfaceStringToUtf8Chars                   g_str_to_utf8 = NULL;
static GDExtensionInterfaceGetVariantFromTypeConstructor       g_var_from_type = NULL;
static GDExtensionInterfaceGetVariantToTypeConstructor         g_type_from_var = NULL;
static GDExtensionInterfaceVariantGetPtrConstructor            g_ptr_ctor = NULL;
static GDExtensionInterfaceVariantGetPtrDestructor             g_ptr_dtor = NULL;
static GDExtensionInterfaceVariantGetPtrBuiltinMethod          g_ptr_builtin = NULL;
static GDExtensionInterfacePackedInt32ArrayOperatorIndex       g_pi32_idx = NULL;
static GDExtensionInterfacePackedByteArrayOperatorIndex        g_pba_idx = NULL;
static GDExtensionInterfacePackedByteArrayOperatorIndexConst   g_pba_idx_c = NULL;
static GDExtensionInterfaceClassdbConstructObject2             g_construct_obj = NULL;
static GDExtensionInterfaceObjectSetInstance                   g_set_instance = NULL;
static GDExtensionInterfaceClassdbRegisterExtensionClass3      g_register_class = NULL;
static GDExtensionInterfaceClassdbUnregisterExtensionClass     g_unregister_class = NULL;
static GDExtensionInterfaceClassdbRegisterExtensionClassMethod g_register_method = NULL;

static GDExtensionVariantFromTypeConstructorFunc g_var_from_bool = NULL;
static GDExtensionVariantFromTypeConstructorFunc g_var_from_int = NULL;
static GDExtensionVariantFromTypeConstructorFunc g_var_from_str = NULL;
static GDExtensionVariantFromTypeConstructorFunc g_var_from_pi32 = NULL;
static GDExtensionVariantFromTypeConstructorFunc g_var_from_pba = NULL;

static GDExtensionTypeFromVariantConstructorFunc g_bool_from_var = NULL;
static GDExtensionTypeFromVariantConstructorFunc g_int_from_var = NULL;
static GDExtensionTypeFromVariantConstructorFunc g_str_from_var = NULL;
static GDExtensionTypeFromVariantConstructorFunc g_pba_from_var = NULL;

static GDExtensionPtrConstructor   g_pi32_ctor = NULL;
static GDExtensionPtrDestructor    g_pi32_dtor = NULL;
static GDExtensionPtrConstructor   g_pba_ctor = NULL;
static GDExtensionPtrDestructor    g_pba_dtor = NULL;
static GDExtensionPtrDestructor    g_str_dtor = NULL;
static GDExtensionPtrDestructor    g_sn_dtor = NULL;
static GDExtensionPtrBuiltInMethod g_pi32_resize = NULL;
static GDExtensionPtrBuiltInMethod g_pba_resize = NULL;
static GDExtensionPtrBuiltInMethod g_pba_size = NULL;

static GdStringName sn_make(const char *s) {
    GdStringName sn;
    memset(&sn, 0, sizeof sn);
    g_sn_new(&sn, s);
    return sn;
}

static void sn_free(GdStringName *sn) {
    if (g_sn_dtor) g_sn_dtor(sn);
}

static int64_t arg_i64(const GDExtensionConstVariantPtr *args, int idx) {
    int64_t v = 0;
    g_int_from_var(&v, (GDExtensionVariantPtr)args[idx]);
    return v;
}

static bool arg_bool(const GDExtensionConstVariantPtr *args, int idx) {
    GDExtensionBool v = 0;
    g_bool_from_var(&v, (GDExtensionVariantPtr)args[idx]);
    return v != 0;
}

static void arg_str(const GDExtensionConstVariantPtr *args, int idx, char *out, int cap) {
    out[0] = 0;
    GdString s;
    memset(&s, 0, sizeof s);
    g_str_from_var(&s, (GDExtensionVariantPtr)args[idx]);
    GDExtensionInt len = g_str_to_utf8(&s, out, cap - 1);
    if (len < 0) len = 0;
    if (len >= cap) len = cap - 1;
    out[len] = 0;
    if (g_str_dtor) g_str_dtor(&s);
}

static void ret_bool(GDExtensionVariantPtr r_ret, bool v) {
    GDExtensionBool b = v ? 1 : 0;
    g_var_from_bool(r_ret, &b);
}

static void ret_i64(GDExtensionVariantPtr r_ret, int64_t v) {
    g_var_from_int(r_ret, &v);
}

static void ret_str(GDExtensionVariantPtr r_ret, const char *cstr) {
    GdString s;
    memset(&s, 0, sizeof s);
    g_str_new(&s, cstr ? cstr : "");
    g_var_from_str(r_ret, &s);
    if (g_str_dtor) g_str_dtor(&s);
}

// ---- Instance lifecycle ----------------------------------------------------

static GDExtensionObjectPtr kernel_create(void *userdata) {
    (void)userdata;
    GdStringName parent = sn_make("Object");
    GdStringName self   = sn_make("FoolishKernel");
    GDExtensionObjectPtr obj = g_construct_obj(&parent);
    FoolishKernelInstance *inst = (FoolishKernelInstance *)calloc(1, sizeof *inst);
    g_set_instance(obj, &self, inst);
    sn_free(&parent);
    sn_free(&self);
    return obj;
}

static void kernel_free(void *userdata, GDExtensionClassInstancePtr inst) {
    (void)userdata;
    free(inst);
}

// ---- Bound methods ---------------------------------------------------------

static void m_new_local_game(void *ud, GDExtensionClassInstancePtr inst,
                             const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                             GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 3) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    int num_players = (int)arg_i64(args, 0);
    char bot_key[64];
    arg_str(args, 1, bot_key, (int)sizeof bot_key);
    bool no_pass = arg_bool(args, 2);
    const char *bots[MAX_PLAYERS];
    for (int i = 0; i < MAX_PLAYERS; i++) bots[i] = bot_key;
    bool ok = fb_new_local_game(num_players, bots, no_pass);
    ret_bool(r_ret, ok);
}

static void m_step_bot(void *ud, GDExtensionClassInstancePtr inst,
                       const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                       GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    ret_bool(r_ret, fb_step_bot());
}

static void m_play_attack_card(void *ud, GDExtensionClassInstancePtr inst,
                               const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                               GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    Card c = { .suit = (int8_t)arg_i64(args, 0), .value = (int8_t)arg_i64(args, 1) };
    ret_bool(r_ret, fb_play_attack(&c, 1));
}

static void m_play_cover_card(void *ud, GDExtensionClassInstancePtr inst,
                              const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                              GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 4) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    Card atk = { .suit = (int8_t)arg_i64(args, 0), .value = (int8_t)arg_i64(args, 1) };
    Card cov = { .suit = (int8_t)arg_i64(args, 2), .value = (int8_t)arg_i64(args, 3) };
    ret_bool(r_ret, fb_play_cover(atk, cov));
}

static void m_play_pass_card(void *ud, GDExtensionClassInstancePtr inst,
                             const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                             GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    Card c = { .suit = (int8_t)arg_i64(args, 0), .value = (int8_t)arg_i64(args, 1) };
    ret_bool(r_ret, fb_play_pass(&c, 1));
}

static void m_play_take(void *ud, GDExtensionClassInstancePtr inst,
                        const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                        GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    ret_bool(r_ret, fb_play_take());
}

static void m_play_done(void *ud, GDExtensionClassInstancePtr inst,
                        const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                        GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    ret_bool(r_ret, fb_play_done());
}

static void m_take_unlocked(void *ud, GDExtensionClassInstancePtr inst,
                            const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                            GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    ret_i64(r_ret, (int64_t)fb_take_unlocked_achievements());
}

// achievement_text(id, field) -> the kernel's API name (0), title (1) or description (2)
// of an achievement, or "hidden" (3) when Steam keeps it secret; "" past the last one.
static void m_achievement_text(void *ud, GDExtensionClassInstancePtr inst,
                               const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                               GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    const AchDef *d = ach_def((AchId)arg_i64(args, 0));
    const int64_t field = arg_i64(args, 1);
    ret_str(r_ret, !d ? "" : field == 0 ? d->api_name : field == 1 ? d->title : field == 2 ? d->description : d->hidden ? "hidden" : "");
}

static void m_poll(void *ud, GDExtensionClassInstancePtr inst,
                   const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                   GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_ret; (void)r_err;
    fb_poll();
}

// steam_start() -> STEAM_* (steam_bridge.h). The game calls it, so that the editor and an
// export, which load this library too, do not show as the game in Steam.
static void m_steam_start(void *ud, GDExtensionClassInstancePtr inst,
                          const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                          GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    ret_i64(r_ret, fb_steam_start());
}

static void m_steam_persona(void *ud, GDExtensionClassInstancePtr inst,
                            const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                            GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    char buf[128];
    steam_bridge_persona_name(buf, sizeof buf);
    ret_str(r_ret, buf);
}

// steam_user() -> the player's Steam ID in decimal, or "" without Steam.
static void m_steam_user(void *ud, GDExtensionClassInstancePtr inst,
                         const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                         GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    char buf[24] = "";
    const uint64_t id = steam_bridge_user_id();
    if (id) snprintf(buf, sizeof buf, "%llu", (unsigned long long)id);
    ret_str(r_ret, buf);
}

static void m_steam_ticket_ask(void *ud, GDExtensionClassInstancePtr inst,
                               const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                               GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    ret_bool(r_ret, steam_bridge_ticket_ask(FOOLISH_STEAM_IDENTITY));
}

// steam_ticket() -> the ticket in hex, "" while Steam has not answered, "-" when there is none.
static void m_steam_ticket(void *ud, GDExtensionClassInstancePtr inst,
                           const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                           GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    char buf[STEAM_TICKET_HEX_MAX];
    ret_str(r_ret, steam_bridge_ticket_hex(buf, sizeof buf) < 0 ? "-" : buf);
}

static void m_save_profile(void *ud, GDExtensionClassInstancePtr inst,
                           const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                           GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char path[512];
    arg_str(args, 0, path, (int)sizeof path);
    ret_bool(r_ret, fb_save_profile(path));
}

static void m_load_profile(void *ud, GDExtensionClassInstancePtr inst,
                           const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                           GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char path[512];
    arg_str(args, 0, path, (int)sizeof path);
    ret_bool(r_ret, fb_load_profile(path));
}

// Returns a compact PackedInt32Array snapshot:
// [0..15] header: status, num_players, first_attacker, defender, trump_suit,
//                 trump_card_suit, trump_card_value, deck_count, discard_count,
//                 can_pass, can_take, can_done, fool_seat, is_stalemate,
//                 viewer_hand_len, battle_count
// [16..23] hand_counts[0..7]
// [24..]   viewer_hand (2 ints each: suit, value)
// [...]    battles (4 ints each: atk_suit, atk_val, def_suit, def_val)
// [...]    viewer_seat, good_mask, then the kernel's display rules (ViewRules):
//          first_attacker_badge, defender_badge, deck_pile, deck_badge, show_deck_pile,
//          show_deck_spot, show_flipped_card, show_trump_icon, can_set_rules, can_join, bot_to_move
// [...]    player_status[0..7], is_ai[0..7]
static void m_get_snapshot_ints(void *ud, GDExtensionClassInstancePtr inst,
                                const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                                GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst; (void)args; (void)argc; (void)r_err;
    FbSnapshot snap;
    fb_get_snapshot(&snap);

    int total = 24 + snap.viewer_hand_len * 2 + snap.battle_count * 4 + 13 + 2 * MAX_PLAYERS;
    GdPackedInt32Array arr;
    memset(&arr, 0, sizeof arr);
    g_pi32_ctor(&arr, NULL);

    int64_t new_size = (int64_t)total;
    const GDExtensionConstTypePtr rargs[1] = { &new_size };
    int64_t resize_ret = 0;
    g_pi32_resize(&arr, rargs, &resize_ret, 1);

    int32_t *p = g_pi32_idx(&arr, 0);
    int at = 0;
    p[at++] = snap.status;
    p[at++] = snap.num_players;
    p[at++] = snap.first_attacker;
    p[at++] = snap.defender;
    p[at++] = snap.trump_suit;
    p[at++] = snap.trump_card.suit;
    p[at++] = snap.trump_card.value;
    p[at++] = snap.deck_count;
    p[at++] = snap.discard_count;
    p[at++] = snap.viewer_can_pass ? 1 : 0;
    p[at++] = snap.viewer_can_take ? 1 : 0;
    p[at++] = snap.viewer_can_done ? 1 : 0;
    p[at++] = snap.fool_seat;
    p[at++] = snap.is_stalemate ? 1 : 0;
    p[at++] = snap.viewer_hand_len;
    p[at++] = snap.battle_count;
    for (int s = 0; s < MAX_PLAYERS; s++) p[at++] = snap.hand_counts[s];
    for (int i = 0; i < snap.viewer_hand_len; i++) {
        p[at++] = snap.viewer_hand[i].suit;
        p[at++] = snap.viewer_hand[i].value;
    }
    for (int i = 0; i < snap.battle_count; i++) {
        p[at++] = snap.battles[i].attack.suit;
        p[at++] = snap.battles[i].attack.value;
        p[at++] = snap.battles[i].defense.suit;
        p[at++] = snap.battles[i].defense.value;
    }
    p[at++] = snap.viewer_seat;
    p[at++] = (int32_t)snap.good_mask;
    p[at++] = snap.rules.first_attacker_badge;
    p[at++] = snap.rules.defender_badge;
    p[at++] = snap.rules.deck_pile;
    p[at++] = snap.rules.deck_badge;
    p[at++] = snap.rules.show_deck_pile;
    p[at++] = snap.rules.show_deck_spot;
    p[at++] = snap.rules.show_flipped_card;
    p[at++] = snap.rules.show_trump_icon;
    p[at++] = snap.rules.can_set_rules;
    p[at++] = snap.rules.can_join;
    p[at++] = snap.rules.bot_to_move;
    for (int s = 0; s < MAX_PLAYERS; s++) p[at++] = snap.player_status[s];
    for (int s = 0; s < MAX_PLAYERS; s++) p[at++] = snap.is_ai[s];

    g_var_from_pi32(r_ret, &arr);
    g_pi32_dtor(&arr);
}

static void ret_bytes(GDExtensionVariantPtr r_ret, const uint8_t *data, int len) {
    GdPackedByteArray arr;
    memset(&arr, 0, sizeof arr);
    g_pba_ctor(&arr, NULL);
    if (len > 0 && data) {
        int64_t new_size = (int64_t)len;
        const GDExtensionConstTypePtr rargs[1] = { &new_size };
        int64_t resize_ret = 0;
        g_pba_resize(&arr, rargs, &resize_ret, 1);
        uint8_t *p = g_pba_idx(&arr, 0);
        if (p) memcpy(p, data, (size_t)len);
    }
    g_var_from_pba(r_ret, &arr);
    g_pba_dtor(&arr);
}

static void m_encode_ask(void *ud, GDExtensionClassInstancePtr inst,
                         const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                         GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 4) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    int kind = (int)arg_i64(args, 0);
    char gid[64], bot_id[64];
    arg_str(args, 1, gid, (int)sizeof gid);
    arg_str(args, 2, bot_id, (int)sizeof bot_id);
    bool passing = arg_bool(args, 3);
    uint8_t buf[256];
    int n = fb_encode_ask(kind, gid, bot_id, passing, buf, (int)sizeof buf);
    ret_bytes(r_ret, buf, n > 0 ? n : 0);
}

static void m_encode_action(void *ud, GDExtensionClassInstancePtr inst,
                            const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                            GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 5) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    int move_type = (int)arg_i64(args, 0);
    Card c1 = { .suit = (int8_t)arg_i64(args, 1), .value = (int8_t)arg_i64(args, 2) };
    Card c2 = { .suit = (int8_t)arg_i64(args, 3), .value = (int8_t)arg_i64(args, 4) };
    uint8_t buf[256];
    int n = fb_encode_action(move_type, c1, c2, buf, (int)sizeof buf);
    ret_bytes(r_ret, buf, n > 0 ? n : 0);
}

static void m_server_seat_name(void *ud, GDExtensionClassInstancePtr inst,
                               const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                               GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char buf[128] = "";
    fb_server_seat_name((int)arg_i64(args, 0), buf, (int)sizeof buf);
    ret_str(r_ret, buf);
}

static void ret_ints(GDExtensionVariantPtr r_ret, const int32_t *v, int n) {
    GdPackedInt32Array arr;
    memset(&arr, 0, sizeof arr);
    g_pi32_ctor(&arr, NULL);
    if (n > 0) {
        int64_t sz = n;
        const GDExtensionConstTypePtr rargs[1] = { &sz };
        int64_t rret = 0;
        g_pi32_resize(&arr, rargs, &rret, 1);
        memcpy(g_pi32_idx(&arr, 0), v, (size_t)n * sizeof *v);
    }
    g_var_from_pi32(r_ret, &arr);
    g_pi32_dtor(&arr);
}

// Cards cross as a PackedByteArray of (suit, value) pairs.
static int arg_cards(const GDExtensionConstVariantPtr *args, int idx, Card *out, int cap) {
    GdPackedByteArray arr;
    memset(&arr, 0, sizeof arr);
    g_pba_from_var(&arr, (GDExtensionVariantPtr)args[idx]);
    int64_t len = 0;
    g_pba_size(&arr, NULL, &len, 0);
    int n = (int)(len / 2);
    if (n > cap) n = -1;
    if (n > 0) {
        const uint8_t *p = g_pba_idx_c(&arr, 0);
        for (int i = 0; i < n; i++) out[i] = (Card){ .suit = (int8_t)p[i * 2], .value = (int8_t)p[i * 2 + 1] };
    }
    g_pba_dtor(&arr);
    return n;
}

// hand_layout(count, width) -> [n, rows, height * 64, then x, y, w, h (each * 64) per slot].
// 1/64 px keeps the array one type.
static void m_hand_layout(void *ud, GDExtensionClassInstancePtr inst,
                          const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                          GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    HandLayout l;
    int32_t v[3 + 4 * HAND_LAYOUT_CAP];
    int at = 0;
    if (fb_hand_layout((int)arg_i64(args, 0), (double)arg_i64(args, 1), &l) == HAND_EOK) {
        v[at++] = l.n;
        v[at++] = l.rows.rows;
        v[at++] = (int32_t)(l.rows.height * 64.0);
        for (int i = 0; i < l.n; i++) {
            v[at++] = (int32_t)(l.slot[i].x * 64.0);
            v[at++] = (int32_t)(l.slot[i].y * 64.0);
            v[at++] = (int32_t)(l.slot[i].w * 64.0);
            v[at++] = (int32_t)(l.slot[i].h * 64.0);
        }
    }
    ret_ints(r_ret, v, at);
}

// play(cards, target) -> [pills, move_type, best_cover, n_coverable, coverable...]; empty for no board.
static void m_play(void *ud, GDExtensionClassInstancePtr inst,
                   const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                   GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    Card cards[MAX_MOVE_CARDS];
    int n = arg_cards(args, 0, cards, MAX_MOVE_CARDS);
    static ClientPlay p;
    int32_t v[5 + MAX_BATTLES + 4 * MAX_MOVE_CARDS];
    int at = 0;
    if (n >= 0 && fb_play(cards, n, (int)arg_i64(args, 1), &p)) {
        v[at++] = p.pills;
        v[at++] = p.move_type;
        v[at++] = p.best_cover;
        v[at++] = p.n_coverable;
        for (int i = 0; i < p.n_coverable; i++) v[at++] = p.coverable[i];
        const int laid = p.move_type >= 0 ? p.n_cards : 0;
        v[at++] = laid;
        for (int i = 0; i < laid; i++) {
            const Card c = p.cards[i], a = p.move_type == MOVE_COVER ? p.attack_cards[i] : CARD_NONE;
            v[at++] = c.suit;
            v[at++] = c.value;
            v[at++] = a.suit;
            v[at++] = a.value;
        }
    }
    ret_ints(r_ret, v, at);
}

// encode_play(gid, cards, target) -> the POST /v1/action body; empty for no legal move.
static void m_encode_play(void *ud, GDExtensionClassInstancePtr inst,
                          const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                          GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    Card cards[MAX_MOVE_CARDS];
    int n = arg_cards(args, 0, cards, MAX_MOVE_CARDS);
    uint8_t buf[512];
    int len = n > 0 ? fb_encode_play(cards, n, (int)arg_i64(args, 1), buf, (int)sizeof buf) : -1;
    ret_bytes(r_ret, buf, len > 0 ? len : 0);
}

// encode_lobby_ask(kind, gid, text, is_bot) -> the POST /v1/meta body; empty when refused.
static void m_encode_lobby_ask(void *ud, GDExtensionClassInstancePtr inst,
                               const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                               GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 4) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char gid[64], text[MAX_PLAYERS * (ROSTER_ID_MAX + 1) + 1];
    arg_str(args, 1, gid, (int)sizeof gid);
    arg_str(args, 2, text, (int)sizeof text);
    uint8_t buf[MAX_PLAYERS * (ROSTER_ID_MAX + 1) + ASK_BYTES_MAX];
    const int n = fb_encode_lobby_ask((int)arg_i64(args, 0), gid, text, arg_bool(args, 3), buf, (int)sizeof buf);
    ret_bytes(r_ret, buf, n > 0 ? n : 0);
}

// list_ints(kind, row) -> the row's numbers; empty for no row.
static void m_list_ints(void *ud, GDExtensionClassInstancePtr inst,
                        const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                        GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    int32_t v[64];
    const int n = fl_ints((int)arg_i64(args, 0), (int)arg_i64(args, 1), v, 64);
    ret_ints(r_ret, v, n > 0 ? n : 0);
}

// list_text(kind, row, field) -> the row's text; "" for none.
static void m_list_text(void *ud, GDExtensionClassInstancePtr inst,
                        const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                        GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 3) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char s[256];
    fl_text((int)arg_i64(args, 0), (int)arg_i64(args, 1), (int)arg_i64(args, 2), s, (int)sizeof s);
    ret_str(r_ret, s);
}

// bot_nickname(stored name) -> "<key> <instance>" for a city's account (say bot.<key>),
// else "=" and the name to show as it is.
static void m_bot_nickname(void *ud, GDExtensionClassInstancePtr inst,
                           const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                           GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char name[256], out[BOT_NICK_SHOW_MAX + 16];
    arg_str(args, 0, name, (int)sizeof name);
    BotNickname n;
    if (bot_nickname_read(name, (int)strlen(name), &n) == BOT_NICK_CITY)
        snprintf(out, sizeof out, "%.*s %d", n.key_len, n.key, n.instance);
    else
        snprintf(out, sizeof out, "=%.*s", n.show_len, n.show);
    ret_str(r_ret, out);
}

// cue_take(i) -> the file stem of a take.
static void m_cue_take(void *ud, GDExtensionClassInstancePtr inst,
                       const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                       GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    ret_str(r_ret, fb_cue_take((int)arg_i64(args, 0)));
}

// plan_at(ms) -> the ints of fb_plan_at, empty when there is no plan.
static void m_plan_at(void *ud, GDExtensionClassInstancePtr inst,
                      const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                      GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    int32_t out[FB_PLAN_AT_MAX];
    const int n = fb_plan_at((int)arg_i64(args, 0), out, FB_PLAN_AT_MAX);
    ret_ints(r_ret, out, n > 0 ? n : 0);
}

// roles_at(ms in the plan or -1, microseconds since the last call) -> the ints of fb_roles_at.
static void m_roles_at(void *ud, GDExtensionClassInstancePtr inst,
                       const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                       GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    int32_t out[FB_ROLES_AT_MAX];
    const int n = fb_roles_at((int)arg_i64(args, 0), (double)arg_i64(args, 1) / 1000.0, out, FB_ROLES_AT_MAX);
    ret_ints(r_ret, out, n > 0 ? n : 0);
}

// finish(1 for its sound) -> the ints of fb_finish.
static void m_finish(void *ud, GDExtensionClassInstancePtr inst,
                     const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                     GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    int32_t out[FB_FINISH_MAX];
    const int n = fb_finish(arg_i64(args, 0) != 0, out, FB_FINISH_MAX);
    ret_ints(r_ret, out, n > 0 ? n : 0);
}

// key(key, mods, selected cards) -> the ints of fb_key.
static void m_key(void *ud, GDExtensionClassInstancePtr inst,
                  const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                  GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 3) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    Card sel[MAX_MOVE_CARDS];
    int32_t out[FB_KEY_MAX];
    const int n_sel = arg_cards(args, 2, sel, MAX_MOVE_CARDS);
    const int n = n_sel < 0 ? -1 : fb_key((int)arg_i64(args, 0), (int)arg_i64(args, 1), sel, n_sel, out, FB_KEY_MAX);
    ret_ints(r_ret, out, n > 0 ? n : 0);
}

// hand_swap(two cards) -> true when they changed places; no cards: the server's order again.
static void m_hand_swap(void *ud, GDExtensionClassInstancePtr inst,
                        const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                        GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    Card c[2];
    const int n = arg_cards(args, 0, c, 2);
    if (n == 0) fb_hand_order_reset();
    ret_bool(r_ret, n == 2 && fb_hand_swap(c[0], c[1]));
}

// encode_hand_order(gid) -> the body that saves my hand's order.
static void m_encode_hand_order(void *ud, GDExtensionClassInstancePtr inst,
                                const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                                GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char gid[64];
    arg_str(args, 0, gid, (int)sizeof gid);
    uint8_t buf[ASK_BYTES_MAX];
    const int n = fb_encode_hand_order(gid, buf, (int)sizeof buf);
    ret_bytes(r_ret, buf, n > 0 ? n : 0);
}

// i18n_str(language code, key) -> the string, or the key itself when there is none.
static void m_i18n_str(void *ud, GDExtensionClassInstancePtr inst,
                       const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                       GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char code[16], key[96];
    arg_str(args, 0, code, (int)sizeof code);
    arg_str(args, 1, key, (int)sizeof key);
    const char *s = i18n_str(code, key);
    ret_str(r_ret, s ? s : key);
}

// i18n_language(i, field) -> I18N_* of language i, "" past the last one.
static void m_i18n_language(void *ud, GDExtensionClassInstancePtr inst,
                            const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                            GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 2) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    const char *s = i18n_language((int)arg_i64(args, 0), (int)arg_i64(args, 1));
    ret_str(r_ret, s ? s : "");
}

// qr(text) -> [side, then side * side modules, 1 black]; empty when the text does not fit.
static void m_qr(void *ud, GDExtensionClassInstancePtr inst,
                 const GDExtensionConstVariantPtr *args, GDExtensionInt argc,
                 GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) {
    (void)ud; (void)inst;
    if (argc < 1) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; }
    char text[256];
    arg_str(args, 0, text, (int)sizeof text);
    uint8_t m[QR_SIZE_MAX * QR_SIZE_MAX];
    int32_t v[1 + QR_SIZE_MAX * QR_SIZE_MAX];
    const int side = qr_encode(text, m);
    if (side > 0) {
        v[0] = side;
        for (int i = 0; i < side * side; i++) v[1 + i] = m[i];
    }
    ret_ints(r_ret, v, side > 0 ? 1 + side * side : 0);
}

// ---- the backend's client (net_host.h) --------------------------------------------------

#define NET_METHOD(name, need) \
    static void name(void *ud, GDExtensionClassInstancePtr inst, \
                     const GDExtensionConstVariantPtr *args, GDExtensionInt argc, \
                     GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err) { \
        (void)ud; (void)inst; \
        if (argc < (need)) { r_err->error = GDEXTENSION_CALL_ERROR_TOO_FEW_ARGUMENTS; return; } \
        name##_body(args, r_ret); \
    } \
    static void name(void *ud, GDExtensionClassInstancePtr inst, \
                     const GDExtensionConstVariantPtr *args, GDExtensionInt argc, \
                     GDExtensionVariantPtr r_ret, GDExtensionCallError *r_err)
#define NET_ARGS const GDExtensionConstVariantPtr *args, GDExtensionVariantPtr r_ret

// Bytes argument `idx`: *arr holds them until g_pba_dtor.
static const uint8_t *arg_bytes(const GDExtensionConstVariantPtr *args, int idx, GdPackedByteArray *arr, int *len) {
    memset(arr, 0, sizeof *arr);
    g_pba_from_var(arr, (GDExtensionVariantPtr)args[idx]);
    int64_t n = 0;
    g_pba_size(arr, NULL, &n, 0);
    *len = (int)n;
    return n > 0 ? g_pba_idx_c(arr, 0) : NULL;
}

// net_do(kind, gid, bytes, flag) -> the ticket, 0 when refused.
static void m_net_do_body(NET_ARGS) {
    char gid[64];
    arg_str(args, 1, gid, (int)sizeof gid);
    GdPackedByteArray arr;
    int len;
    const uint8_t *p = arg_bytes(args, 2, &arr, &len);
    const uint32_t t = nh_do((int)arg_i64(args, 0), gid, p, len, (int)arg_i64(args, 3));
    g_pba_dtor(&arr);
    ret_i64(r_ret, t);
}
NET_METHOD(m_net_do, 4);

// net_sign(kind, name, password) -> the ticket.
static void m_net_sign_body(NET_ARGS) {
    char name[256], password[256];
    arg_str(args, 1, name, (int)sizeof name);
    arg_str(args, 2, password, (int)sizeof password);
    ret_i64(r_ret, nh_sign((int)arg_i64(args, 0), name, password));
}
NET_METHOD(m_net_sign, 3);

// net_next() -> [id, 1 for a POST], or [] for no request.
static void m_net_next_body(NET_ARGS) {
    (void)args;
    int post = 0;
    const uint32_t id = nh_next(&post);
    const int32_t v[2] = { (int32_t)id, post };
    ret_ints(r_ret, v, id ? 2 : 0);
}
NET_METHOD(m_net_next, 0);

static void m_net_body_body(NET_ARGS) {
    (void)args;
    int n;
    const uint8_t *p = nh_body(&n);
    ret_bytes(r_ret, p, n);
}
NET_METHOD(m_net_body, 0);

static void m_net_text_body(NET_ARGS) {
    char s[2304];
    nh_text((int)arg_i64(args, 0), s, (int)sizeof s);
    ret_str(r_ret, s);
}
NET_METHOD(m_net_text, 1);

// net_answer(id, status, body) -> the ints of nh_answer.
static void m_net_answer_body(NET_ARGS) {
    GdPackedByteArray arr;
    int len;
    const uint8_t *p = arg_bytes(args, 2, &arr, &len);
    int32_t v[NH_ANSWER_INTS];
    const int n = nh_answer((uint32_t)arg_i64(args, 0), (int)arg_i64(args, 1), p, len, v, NH_ANSWER_INTS);
    g_pba_dtor(&arr);
    ret_ints(r_ret, v, n);
}
NET_METHOD(m_net_answer, 3);

static void m_net_done_body(NET_ARGS) {
    (void)args;
    int32_t v[NH_ANSWER_INTS];
    ret_ints(r_ret, v, nh_done(v, NH_ANSWER_INTS));
}
NET_METHOD(m_net_done, 0);

static void m_net_opened_body(NET_ARGS) { (void)args; (void)r_ret; nh_opened(); }
NET_METHOD(m_net_opened, 0);
static void m_net_reset_body(NET_ARGS) { (void)args; (void)r_ret; nh_reset(); }
NET_METHOD(m_net_reset, 0);
static void m_net_closed_body(NET_ARGS) { (void)args; ret_i64(r_ret, nh_closed()); }
NET_METHOD(m_net_closed, 0);

// net_in(message, is_text)
static void m_net_in_body(NET_ARGS) {
    (void)r_ret;
    GdPackedByteArray arr;
    int len;
    const uint8_t *p = arg_bytes(args, 0, &arr, &len);
    nh_in(p, len, arg_bool(args, 1));
    g_pba_dtor(&arr);
}
NET_METHOD(m_net_in, 2);

// net_out() -> the next message; empty for none; one byte, 0, to close the socket (no message
// of the stream is that short).
static void m_net_out_body(NET_ARGS) {
    (void)args;
    static const uint8_t CLOSE[1] = { 0 };
    const uint8_t *p = NULL;
    const int n = nh_out(&p);
    ret_bytes(r_ret, n < 0 ? CLOSE : p, n < 0 ? 1 : n);
}
NET_METHOD(m_net_out, 0);

static void m_net_hear_body(NET_ARGS) {
    char gid[64];
    arg_str(args, 1, gid, (int)sizeof gid);
    ret_i64(r_ret, nh_hear((int)arg_i64(args, 0), gid, arg_bool(args, 2)));
}
NET_METHOD(m_net_hear, 3);

static void m_net_event_body(NET_ARGS) {
    static int32_t v[16384];
    ret_ints(r_ret, v, nh_event((int)arg_i64(args, 0), v, (int)(sizeof v / sizeof v[0])));
}
NET_METHOD(m_net_event, 1);

// net_session(status, body) -> [why, code]
static void m_net_session_body(NET_ARGS) {
    GdPackedByteArray arr;
    int len;
    const uint8_t *p = arg_bytes(args, 1, &arr, &len);
    int32_t v[2];
    const int n = nh_session((int)arg_i64(args, 0), p, len, v);
    g_pba_dtor(&arr);
    ret_ints(r_ret, v, n);
}
NET_METHOD(m_net_session, 2);

// net_save() -> the session to keep on this computer, empty when signed out; net_load(bytes)
// signs in with it again.
static void m_net_save_body(NET_ARGS) {
    (void)args;
    uint8_t b[NC_SESSION_BLOB_MAX];
    const int n = nc_session_save(b, (int)sizeof b);
    ret_bytes(r_ret, b, n > 0 ? n : 0);
}
NET_METHOD(m_net_save, 0);
static void m_net_load_body(NET_ARGS) {
    GdPackedByteArray arr;
    int len;
    const uint8_t *p = arg_bytes(args, 0, &arr, &len);
    ret_bool(r_ret, nc_session_load(p, len) == NW_OK);
    g_pba_dtor(&arr);
}
NET_METHOD(m_net_load, 1);

static void m_net_bearer_body(NET_ARGS) {
    (void)args;
    char s[2304];
    nh_bearer(s, (int)sizeof s);
    ret_str(r_ret, s);
}
NET_METHOD(m_net_bearer, 0);

// encode_steam_oidc(ticket, name, link) -> the body of POST /v1/auth/oidc; empty when refused.
static void m_encode_steam_oidc_body(NET_ARGS) {
    static char ticket[8193];
    char name[256];
    static uint8_t out[8192 + 256];
    arg_str(args, 0, ticket, (int)sizeof ticket);
    arg_str(args, 1, name, (int)sizeof name);
    const int n = fb_encode_steam_oidc_request(ticket, FOOLISH_STEAM_IDENTITY, name, arg_bool(args, 2), out, (int)sizeof out);
    ret_bytes(r_ret, out, n > 0 ? n : 0);
}
NET_METHOD(m_encode_steam_oidc, 3);

static void bind_method(GdStringName *cls, const char *name, GDExtensionClassMethodCall fn,
                        GDExtensionVariantType ret_type, int argc, const GDExtensionVariantType *arg_types) {
    GdStringName mname = sn_make(name);
    GdStringName empty_sn = sn_make("");
    GdString empty_s;
    memset(&empty_s, 0, sizeof empty_s);
    g_str_new(&empty_s, "");

    GDExtensionPropertyInfo ret_info;
    memset(&ret_info, 0, sizeof ret_info);
    ret_info.type = ret_type;
    ret_info.name = &empty_sn;
    ret_info.class_name = &empty_sn;
    ret_info.hint_string = &empty_s;

    GDExtensionPropertyInfo ainfo[8];
    GDExtensionClassMethodArgumentMetadata ameta[8];
    for (int i = 0; i < argc && i < 8; i++) {
        memset(&ainfo[i], 0, sizeof ainfo[i]);
        ainfo[i].type = arg_types[i];
        ainfo[i].name = &empty_sn;
        ainfo[i].class_name = &empty_sn;
        ainfo[i].hint_string = &empty_s;
        ameta[i] = GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE;
    }

    GDExtensionClassMethodInfo mi;
    memset(&mi, 0, sizeof mi);
    mi.name = &mname;
    mi.call_func = fn;
    mi.method_flags = GDEXTENSION_METHOD_FLAGS_DEFAULT;
    mi.has_return_value = (ret_type != GDEXTENSION_VARIANT_TYPE_NIL) ? 1 : 0;
    mi.return_value_info = &ret_info;
    mi.return_value_metadata = GDEXTENSION_METHOD_ARGUMENT_METADATA_NONE;
    mi.argument_count = (uint32_t)argc;
    mi.arguments_info = argc > 0 ? ainfo : NULL;
    mi.arguments_metadata = argc > 0 ? ameta : NULL;

    g_register_method(g_lib, cls, &mi);

    sn_free(&mname);
    sn_free(&empty_sn);
    if (g_str_dtor) g_str_dtor(&empty_s);
}

static void foolish_gdext_initialize(void *userdata, GDExtensionInitializationLevel level) {
    (void)userdata;
    if (level != GDEXTENSION_INITIALIZATION_SCENE) return;

    fb_init();

    GdStringName cls    = sn_make("FoolishKernel");
    GdStringName parent = sn_make("Object");

    GDExtensionClassCreationInfo3 ci;
    memset(&ci, 0, sizeof ci);
    ci.is_exposed = 1;
    ci.create_instance_func = kernel_create;
    ci.free_instance_func   = kernel_free;
    g_register_class(g_lib, &cls, &parent, &ci);

    const GDExtensionVariantType t_new_game[4] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_STRING,
        GDEXTENSION_VARIANT_TYPE_BOOL, GDEXTENSION_VARIANT_TYPE_BOOL
    };
    const GDExtensionVariantType t_card[2] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT
    };
    const GDExtensionVariantType t_cover[4] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT,
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT
    };
    const GDExtensionVariantType t_str[1] = { GDEXTENSION_VARIANT_TYPE_STRING };

    bind_method(&cls, "new_local_game", m_new_local_game, GDEXTENSION_VARIANT_TYPE_BOOL, 3, t_new_game);
    bind_method(&cls, "step_bot", m_step_bot, GDEXTENSION_VARIANT_TYPE_BOOL, 0, NULL);
    bind_method(&cls, "play_attack_card", m_play_attack_card, GDEXTENSION_VARIANT_TYPE_BOOL, 2, t_card);
    bind_method(&cls, "play_cover_card", m_play_cover_card, GDEXTENSION_VARIANT_TYPE_BOOL, 4, t_cover);
    bind_method(&cls, "play_pass_card", m_play_pass_card, GDEXTENSION_VARIANT_TYPE_BOOL, 2, t_card);
    bind_method(&cls, "play_take", m_play_take, GDEXTENSION_VARIANT_TYPE_BOOL, 0, NULL);
    bind_method(&cls, "play_done", m_play_done, GDEXTENSION_VARIANT_TYPE_BOOL, 0, NULL);
    bind_method(&cls, "get_snapshot_ints", m_get_snapshot_ints, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 0, NULL);
    bind_method(&cls, "take_unlocked_achievements", m_take_unlocked, GDEXTENSION_VARIANT_TYPE_INT, 0, NULL);
    bind_method(&cls, "poll", m_poll, GDEXTENSION_VARIANT_TYPE_NIL, 0, NULL);
    bind_method(&cls, "steam_persona_name", m_steam_persona, GDEXTENSION_VARIANT_TYPE_STRING, 0, NULL);
    bind_method(&cls, "steam_start", m_steam_start, GDEXTENSION_VARIANT_TYPE_INT, 0, NULL);
    bind_method(&cls, "steam_user", m_steam_user, GDEXTENSION_VARIANT_TYPE_STRING, 0, NULL);
    bind_method(&cls, "steam_ticket_ask", m_steam_ticket_ask, GDEXTENSION_VARIANT_TYPE_BOOL, 0, NULL);
    bind_method(&cls, "steam_ticket", m_steam_ticket, GDEXTENSION_VARIANT_TYPE_STRING, 0, NULL);
    bind_method(&cls, "save_profile", m_save_profile, GDEXTENSION_VARIANT_TYPE_BOOL, 1, t_str);
    bind_method(&cls, "load_profile", m_load_profile, GDEXTENSION_VARIANT_TYPE_BOOL, 1, t_str);

    const GDExtensionVariantType t_ask[4] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_STRING,
        GDEXTENSION_VARIANT_TYPE_STRING, GDEXTENSION_VARIANT_TYPE_BOOL
    };
    const GDExtensionVariantType t_act[5] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT,
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT
    };
    const GDExtensionVariantType t_int[1] = { GDEXTENSION_VARIANT_TYPE_INT };
    bind_method(&cls, "encode_ask", m_encode_ask, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 4, t_ask);
    bind_method(&cls, "encode_action", m_encode_action, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 5, t_act);
    bind_method(&cls, "server_seat_name", m_server_seat_name, GDEXTENSION_VARIANT_TYPE_STRING, 1, t_int);

    const GDExtensionVariantType t_layout[2] = { GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT };
    const GDExtensionVariantType t_play[2] = { GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, GDEXTENSION_VARIANT_TYPE_INT };
    bind_method(&cls, "hand_layout", m_hand_layout, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 2, t_layout);
    bind_method(&cls, "play", m_play, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 2, t_play);
    bind_method(&cls, "encode_play", m_encode_play, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 2, t_play);

    const GDExtensionVariantType t_int3[3] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT
    };
    bind_method(&cls, "encode_lobby_ask", m_encode_lobby_ask, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 4, t_ask);
    bind_method(&cls, "list_ints", m_list_ints, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 2, t_layout);
    bind_method(&cls, "list_text", m_list_text, GDEXTENSION_VARIANT_TYPE_STRING, 3, t_int3);
    bind_method(&cls, "bot_nickname", m_bot_nickname, GDEXTENSION_VARIANT_TYPE_STRING, 1, t_str);
    const GDExtensionVariantType t_str2[2] = { GDEXTENSION_VARIANT_TYPE_STRING, GDEXTENSION_VARIANT_TYPE_STRING };
    bind_method(&cls, "achievement_text", m_achievement_text, GDEXTENSION_VARIANT_TYPE_STRING, 2, t_layout);
    bind_method(&cls, "cue_take", m_cue_take, GDEXTENSION_VARIANT_TYPE_STRING, 1, t_layout);
    const GDExtensionVariantType t_key[3] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY
    };
    bind_method(&cls, "roles_at", m_roles_at, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 2, t_layout);
    bind_method(&cls, "finish", m_finish, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 1, t_layout);
    bind_method(&cls, "key", m_key, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 3, t_key);
    bind_method(&cls, "hand_swap", m_hand_swap, GDEXTENSION_VARIANT_TYPE_BOOL, 1, t_play);
    bind_method(&cls, "encode_hand_order", m_encode_hand_order, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 1, t_str);
    bind_method(&cls, "plan_at", m_plan_at, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 1, t_layout);
    bind_method(&cls, "i18n_str", m_i18n_str, GDEXTENSION_VARIANT_TYPE_STRING, 2, t_str2);
    bind_method(&cls, "i18n_language", m_i18n_language, GDEXTENSION_VARIANT_TYPE_STRING, 2, t_layout);
    bind_method(&cls, "qr", m_qr, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 1, t_str);

    const GDExtensionVariantType t_net_do[4] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_STRING, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, GDEXTENSION_VARIANT_TYPE_INT
    };
    const GDExtensionVariantType t_net_sign[3] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_STRING, GDEXTENSION_VARIANT_TYPE_STRING
    };
    const GDExtensionVariantType t_net_answer[3] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY
    };
    const GDExtensionVariantType t_net_in[2] = {
        GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, GDEXTENSION_VARIANT_TYPE_BOOL
    };
    const GDExtensionVariantType t_net_hear[3] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_STRING, GDEXTENSION_VARIANT_TYPE_BOOL
    };
    const GDExtensionVariantType t_net_session[2] = {
        GDEXTENSION_VARIANT_TYPE_INT, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY
    };
    const GDExtensionVariantType t_encode_steam_oidc[3] = {
        GDEXTENSION_VARIANT_TYPE_STRING, GDEXTENSION_VARIANT_TYPE_STRING, GDEXTENSION_VARIANT_TYPE_BOOL
    };
    bind_method(&cls, "net_do", m_net_do, GDEXTENSION_VARIANT_TYPE_INT, 4, t_net_do);
    bind_method(&cls, "net_sign", m_net_sign, GDEXTENSION_VARIANT_TYPE_INT, 3, t_net_sign);
    bind_method(&cls, "net_next", m_net_next, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 0, NULL);
    bind_method(&cls, "net_body", m_net_body, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 0, NULL);
    bind_method(&cls, "net_text", m_net_text, GDEXTENSION_VARIANT_TYPE_STRING, 1, t_int);
    bind_method(&cls, "net_answer", m_net_answer, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 3, t_net_answer);
    bind_method(&cls, "net_done", m_net_done, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 0, NULL);
    bind_method(&cls, "net_opened", m_net_opened, GDEXTENSION_VARIANT_TYPE_NIL, 0, NULL);
    bind_method(&cls, "net_reset", m_net_reset, GDEXTENSION_VARIANT_TYPE_NIL, 0, NULL);
    bind_method(&cls, "net_closed", m_net_closed, GDEXTENSION_VARIANT_TYPE_INT, 0, NULL);
    bind_method(&cls, "net_in", m_net_in, GDEXTENSION_VARIANT_TYPE_NIL, 2, t_net_in);
    bind_method(&cls, "net_hear", m_net_hear, GDEXTENSION_VARIANT_TYPE_INT, 3, t_net_hear);
    bind_method(&cls, "net_event", m_net_event, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 1, t_int);
    bind_method(&cls, "net_session", m_net_session, GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 2, t_net_session);
    bind_method(&cls, "net_bearer", m_net_bearer, GDEXTENSION_VARIANT_TYPE_STRING, 0, NULL);
    const GDExtensionVariantType t_net_load[1] = { GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY };
    bind_method(&cls, "net_save", m_net_save, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 0, NULL);
    bind_method(&cls, "net_load", m_net_load, GDEXTENSION_VARIANT_TYPE_BOOL, 1, t_net_load);
    bind_method(&cls, "encode_steam_oidc", m_encode_steam_oidc, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 3, t_encode_steam_oidc);
    bind_method(&cls, "net_out", m_net_out, GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 0, NULL);

    sn_free(&cls);
    sn_free(&parent);
}

static void foolish_gdext_deinitialize(void *userdata, GDExtensionInitializationLevel level) {
    (void)userdata;
    if (level == GDEXTENSION_INITIALIZATION_SCENE) {
        if (g_unregister_class) {
            GdStringName cls = sn_make("FoolishKernel");
            g_unregister_class(g_lib, &cls);
            sn_free(&cls);
        }
        fb_shutdown();
    }
}

#if defined(_WIN32)
#define FOOLISH_EXPORT __declspec(dllexport)
#else
#define FOOLISH_EXPORT __attribute__((visibility("default")))
#endif

FOOLISH_EXPORT GDExtensionBool foolish_gdext_init(
    GDExtensionInterfaceGetProcAddress p_get_proc_address,
    GDExtensionClassLibraryPtr p_library,
    GDExtensionInitialization *r_initialization
) {
    if (!p_get_proc_address || !r_initialization) return 0;
    g_lib = p_library;

    g_sn_new          = (GDExtensionInterfaceStringNameNewWithUtf8Chars)(void *)p_get_proc_address("string_name_new_with_utf8_chars");
    g_str_new         = (GDExtensionInterfaceStringNewWithUtf8Chars)(void *)p_get_proc_address("string_new_with_utf8_chars");
    g_str_to_utf8     = (GDExtensionInterfaceStringToUtf8Chars)(void *)p_get_proc_address("string_to_utf8_chars");
    g_var_from_type   = (GDExtensionInterfaceGetVariantFromTypeConstructor)(void *)p_get_proc_address("get_variant_from_type_constructor");
    g_type_from_var   = (GDExtensionInterfaceGetVariantToTypeConstructor)(void *)p_get_proc_address("get_variant_to_type_constructor");
    g_ptr_ctor        = (GDExtensionInterfaceVariantGetPtrConstructor)(void *)p_get_proc_address("variant_get_ptr_constructor");
    g_ptr_dtor        = (GDExtensionInterfaceVariantGetPtrDestructor)(void *)p_get_proc_address("variant_get_ptr_destructor");
    g_ptr_builtin     = (GDExtensionInterfaceVariantGetPtrBuiltinMethod)(void *)p_get_proc_address("variant_get_ptr_builtin_method");
    g_pi32_idx        = (GDExtensionInterfacePackedInt32ArrayOperatorIndex)(void *)p_get_proc_address("packed_int32_array_operator_index");
    g_pba_idx         = (GDExtensionInterfacePackedByteArrayOperatorIndex)(void *)p_get_proc_address("packed_byte_array_operator_index");
    g_pba_idx_c       = (GDExtensionInterfacePackedByteArrayOperatorIndexConst)(void *)p_get_proc_address("packed_byte_array_operator_index_const");
    g_construct_obj   = (GDExtensionInterfaceClassdbConstructObject2)(void *)p_get_proc_address("classdb_construct_object2");
    g_set_instance    = (GDExtensionInterfaceObjectSetInstance)(void *)p_get_proc_address("object_set_instance");
    g_register_class   = (GDExtensionInterfaceClassdbRegisterExtensionClass3)(void *)p_get_proc_address("classdb_register_extension_class3");
    g_unregister_class = (GDExtensionInterfaceClassdbUnregisterExtensionClass)(void *)p_get_proc_address("classdb_unregister_extension_class");
    g_register_method  = (GDExtensionInterfaceClassdbRegisterExtensionClassMethod)(void *)p_get_proc_address("classdb_register_extension_class_method");

    g_var_from_bool = g_var_from_type(GDEXTENSION_VARIANT_TYPE_BOOL);
    g_var_from_int  = g_var_from_type(GDEXTENSION_VARIANT_TYPE_INT);
    g_var_from_str  = g_var_from_type(GDEXTENSION_VARIANT_TYPE_STRING);
    g_var_from_pi32 = g_var_from_type(GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY);
    g_var_from_pba  = g_var_from_type(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY);

    g_bool_from_var = g_type_from_var(GDEXTENSION_VARIANT_TYPE_BOOL);
    g_int_from_var  = g_type_from_var(GDEXTENSION_VARIANT_TYPE_INT);
    g_str_from_var  = g_type_from_var(GDEXTENSION_VARIANT_TYPE_STRING);
    g_pba_from_var  = g_type_from_var(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY);

    g_pi32_ctor = g_ptr_ctor(GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, 0);
    g_pi32_dtor = g_ptr_dtor(GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY);
    g_pba_ctor  = g_ptr_ctor(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, 0);
    g_pba_dtor  = g_ptr_dtor(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY);
    g_str_dtor  = g_ptr_dtor(GDEXTENSION_VARIANT_TYPE_STRING);
    g_sn_dtor   = g_ptr_dtor(GDEXTENSION_VARIANT_TYPE_STRING_NAME);

    GdStringName resize_sn = sn_make("resize");
    GdStringName size_sn   = sn_make("size");
    g_pi32_resize = g_ptr_builtin(GDEXTENSION_VARIANT_TYPE_PACKED_INT32_ARRAY, &resize_sn, 848867239);
    g_pba_resize  = g_ptr_builtin(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, &resize_sn, 848867239);
    g_pba_size    = g_ptr_builtin(GDEXTENSION_VARIANT_TYPE_PACKED_BYTE_ARRAY, &size_sn, 3173160232);
    sn_free(&resize_sn);
    sn_free(&size_sn);

    r_initialization->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    r_initialization->userdata = NULL;
    r_initialization->initialize = foolish_gdext_initialize;
    r_initialization->deinitialize = foolish_gdext_deinitialize;
    return 1;
}

// bh_json.h - the JSON reader of the adapters whose servers speak JSON on the
// wire (ad_express.c: M-6's Express server; ad_phoenix.c: M2's Supabase
// facade). JSON is never the harness's own format: the event files are bh_ev.h's.
// The minimum: a token array over the text, no copies, no escapes decoded (a
// string token is its raw text between the quotes).
#ifndef BH_JSON_H
#define BH_JSON_H

#include <ctype.h>
#include <stdlib.h>
#include <string.h>

// An adapter whose pushes are larger (the Supabase JSON eras carry a game state
// in every event) defines TOK_MAX before it includes this file.
#ifndef TOK_MAX
#define TOK_MAX 4096
#endif

typedef struct { char t; int s, e, nx; } Tok;   // t: o a s p; [s,e) the text; nx: the token after this subtree

static inline int jscan(const char *js, int len, int *pos, Tok *tk, int *nt, int cap) {
    while (*pos < len && isspace((unsigned char)js[*pos])) (*pos)++;
    if (*pos >= len || *nt >= cap) return -1;
    int me = (*nt)++;
    char c = js[*pos];
    tk[me].s = *pos;
    if (c == '{' || c == '[') {
        tk[me].t = c == '{' ? 'o' : 'a';
        (*pos)++;
        for (;;) {
            while (*pos < len && isspace((unsigned char)js[*pos])) (*pos)++;
            if (*pos >= len) return -1;
            if (js[*pos] == (c == '{' ? '}' : ']')) { (*pos)++; break; }
            if (js[*pos] == ',') { (*pos)++; continue; }
            if (c == '{') {
                if (js[*pos] != '"' || jscan(js, len, pos, tk, nt, cap) < 0) return -1;
                while (*pos < len && isspace((unsigned char)js[*pos])) (*pos)++;
                if (*pos >= len || js[*pos] != ':') return -1;
                (*pos)++;
            }
            if (jscan(js, len, pos, tk, nt, cap) < 0) return -1;
        }
    } else if (c == '"') {
        tk[me].t = 's';
        (*pos)++;
        tk[me].s = *pos;
        while (*pos < len && js[*pos] != '"') *pos += js[*pos] == '\\' ? 2 : 1;
        if (*pos >= len) return -1;
        tk[me].e = *pos;
        (*pos)++;
        tk[me].nx = *nt;
        return me;
    } else {
        tk[me].t = 'p';
        while (*pos < len && !strchr(",]} \t\r\n", js[*pos])) (*pos)++;
    }
    tk[me].e = *pos;
    tk[me].nx = *nt;
    return me;
}

static inline int jparse(const char *js, int len, Tok *tk) {
    int pos = 0, nt = 0;
    return jscan(js, len, &pos, tk, &nt, TOK_MAX) < 0 ? -1 : nt;
}

static inline int jkey(const char *js, const Tok *tk, int obj, const char *key) {
    if (obj < 0 || tk[obj].t != 'o') return -1;
    size_t kl = strlen(key);
    for (int i = obj + 1; i < tk[obj].nx;) {
        int v = i + 1;
        if ((size_t)(tk[i].e - tk[i].s) == kl && memcmp(js + tk[i].s, key, kl) == 0) return v;
        i = tk[v].nx;
    }
    return -1;
}
static inline int jat(const Tok *tk, int arr, int n) {
    if (arr < 0 || tk[arr].t != 'a') return -1;
    int i = arr + 1;
    for (; n > 0 && i < tk[arr].nx; n--) i = tk[i].nx;
    return i < tk[arr].nx ? i : -1;
}
static inline int jlen(const Tok *tk, int arr) {
    int n = 0;
    if (arr < 0 || tk[arr].t != 'a') return 0;
    for (int i = arr + 1; i < tk[arr].nx; i = tk[i].nx) n++;
    return n;
}
static inline long jnum(const char *js, const Tok *tk, int i, long dflt) {
    if (i < 0 || tk[i].t != 'p' || tk[i].e - tk[i].s > 20) return dflt;
    char b[24];
    memcpy(b, js + tk[i].s, (size_t)(tk[i].e - tk[i].s));
    b[tk[i].e - tk[i].s] = 0;
    char *end;
    long v = strtol(b, &end, 10);
    return *end ? dflt : v;
}
static inline int jnull(const char *js, const Tok *tk, int i) { return i < 0 || (tk[i].t == 'p' && js[tk[i].s] == 'n'); }
static inline int jstr(const char *js, const Tok *tk, int i, char *out, size_t cap) {
    if (i < 0 || tk[i].t != 's') return 0;
    size_t n = (size_t)(tk[i].e - tk[i].s);
    if (n >= cap) n = cap - 1;
    memcpy(out, js + tk[i].s, n);
    out[n] = 0;
    return 1;
}

#endif

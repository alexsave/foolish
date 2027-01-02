// net_host.h - the kernel's client of the backend (c/src/netclient.h) for Godot: requests,
// tokens, refreshes, retries and version rules are netclient.c's, as on the website. This
// file gives its answers to the board (foolish_bridge.h) and to the lists (server_lists.h),
// so that a script moves bytes between the client and its sockets, and reads none of them.
#ifndef FOOLISH_NET_HOST_H
#define FOOLISH_NET_HOST_H

#include <stdint.h>

#define NH_ANSWER_INTS 7

// Texts of nh_text.
enum { NH_TEXT_PATH = 0, NH_TEXT_AUTH, NH_TEXT_USER_ID, NH_TEXT_USERNAME, NH_TEXT_GID, NH_TEXT_STREAM_PATH };

// An intent (NC_DO_*) of the user: its ticket, or 0 when it is refused at once.
uint32_t nh_do(int kind, const char *gid, const uint8_t *bytes, int n, int flag);
// NC_DO_SIGN_UP or NC_DO_SIGN_IN.
uint32_t nh_sign(int kind, const char *name, const char *password);

// The next request to send. Returns its id, or 0 for none. *post: 1 for a POST. nh_text has
// its path and its Authorization value, nh_body its body, until the next call.
uint32_t nh_next(int *post);
const uint8_t *nh_body(int *n);

// The answer to request `id` (status 0: it never arrived). A board goes to the table and a
// list to its rows. Then nh_event reads what else it changed.
//   out: ticket, why (0: done), code (of a refused play: its TABLE_REJECT_* or ENGINE_REJECT_*),
//   HTTP status, TABLE_STATUS_* of a play, the rows of a list, 1 when the board on screen is new
// Returns the count, or 0 when no ticket finished. nh_text(NH_TEXT_GID) names its game.
int nh_answer(uint32_t id, int status, const uint8_t *body, int len, int32_t *out, int cap);
// A ticket that finished with no answer of its own, or that the socket answered: the same.
int nh_done(int32_t *out, int cap);

// The socket opened; it closed (returns the ms to wait before the next one); it brought a
// message (then nh_event).
void nh_opened(void);
int  nh_closed(void);
void nh_in(const uint8_t *frame, int len, int is_text);
// The next message to send: its length, 0 for none, -1 to close the socket.
int  nh_out(const uint8_t **p);
// Hears NW_SUB_* `what` of `gid` (on 1), or stops (on 0).
int  nh_hear(int what, const char *gid, int on);

// Event `i` of the last answer or message. A cast or a view of the game on screen is applied
// here, one time.
//   out: NC_EV_* kind, NW_SUB_* what, 1 when the game on screen has it, then for that game
//   the ints of fb_apply_cast
// Returns the count, or 0 past the last event. nh_text(NH_TEXT_GID) names its game.
int nh_event(int i, int32_t *out, int cap);

// Forgets the session here, for a sign-out that did not arrive.
void nh_reset(void);

// Text `which`, NUL-terminated: its length.
int nh_text(int which, char *out, int cap);

// The answer to a sign-in that this client does not send itself (fb_encode_steam_oidc_request):
// keeps its session. out: why (0: signed in), code. Returns 2.
int nh_session(int status, const uint8_t *body, int len, int32_t *out);
// The Authorization value of the session in `out`: its length, 0 when signed out.
int nh_bearer(char *out, int cap);

#endif

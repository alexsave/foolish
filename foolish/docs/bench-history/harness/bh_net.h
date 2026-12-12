// bh_net.h - the harness's own HTTP/1.1 and WebSocket opening, for every adapter.
//
// core/test/lib_client connects to loopback only and sends "Host: 127.0.0.1",
// so it cannot reach a server on another box or behind CloudFront (which picks
// the distribution by Host). This file connects by name, sends the real Host,
// keeps a connection alive, reads Content-Length and chunked bodies, and opens
// a WebSocket. It is the client's transport, not code under test.
#ifndef BH_NET_H
#define BH_NET_H

#include <stddef.h>

typedef struct {
    const char *host;     // a name or an address
    int port;
    const char *extra;    // more request header lines, each ending "\r\n" ("" for none)
} BnTarget;

// A connected TCP socket with TCP_NODELAY, or -1.
int bn_connect(const BnTarget *t);

// One request on FD (kept alive). Writes up to CAP body bytes to BODY, sets
// *BODY_LEN and *CLOSE (the server said Connection: close). Returns the HTTP
// status, or -1 when the connection failed (the caller reconnects).
int bn_request(int fd, const BnTarget *t, const char *method, const char *path, const char *headers,
               const void *body, size_t body_len, int timeout_ms, unsigned char *out, size_t cap,
               size_t *out_len, int *close_after);

// A WebSocket on PATH: the socket after a 101 with the right accept, or -1.
// Bytes the server sent behind the 101 are left in the socket.
int bn_ws_open(const BnTarget *t, const char *path);

#endif

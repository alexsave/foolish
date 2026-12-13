// bh_net.h - the harness's own HTTP/1.1 and WebSocket transport, plain or TLS,
// for every adapter.
//
// core/test/lib_client connects to loopback only and sends "Host: 127.0.0.1",
// so it cannot reach a server on another box or behind CloudFront (which picks
// the distribution by Host). This file connects by name, sends the real Host,
// keeps a connection alive, reads Content-Length and chunked bodies, and opens
// a WebSocket. It is the client's transport, not code under test.
//
// TLS keeps c_base's rules (core/src/net/https.c's ctx_build and conn_open):
// TLS 1.2 or newer, the peer's certificate verified, its name checked, SNI set,
// and the same CA bundle search. https.c itself is a pooled request/response
// client that keeps its connections inside it, so it cannot carry the WebSocket.
//
// Every connection set up reports an H record (bh_note_conn): the TCP time and
// the TLS handshake time, so a handshake inside a run's window shows apart.
#ifndef BH_NET_H
#define BH_NET_H

#include <stddef.h>
#include <sys/types.h>

typedef struct {
    const char *host;     // a name or an address
    int port;
    int tls;              // 1: TLS
    const char *ca_file;  // the PEM bundle for TLS; NULL: the default search
    const char *extra;    // more request header lines, each ending "\r\n" ("" for none)
    int seat;             // for the H records
} BnTarget;

typedef struct BnConn BnConn;

// A connected socket (TLS done when t->tls), or NULL.
BnConn *bn_open(const BnTarget *t);
void bn_close(BnConn *c);
int bn_fd(const BnConn *c);
// Bytes TLS has decrypted and holds: poll() on the socket does not see them.
int bn_pending(const BnConn *c);
// 0, or -1.
int bn_write(BnConn *c, const void *p, size_t n);
// One read: > 0 bytes, 0 the peer closed, -1 an error (errno set; EAGAIN or EINTR: try again).
ssize_t bn_read(BnConn *c, void *p, size_t cap);

// One request on C (kept alive). Writes up to CAP body bytes to OUT, sets
// *OUT_LEN and *CLOSE_AFTER (the server said Connection: close). Returns the
// HTTP status, or -1 when the connection failed (the caller reconnects).
int bn_request(BnConn *c, const BnTarget *t, const char *method, const char *path, const char *headers,
               const void *body, size_t body_len, int timeout_ms, unsigned char *out, size_t cap,
               size_t *out_len, int *close_after);

// A WebSocket on PATH: the connection after a 101 with the right accept, or NULL.
// PROTO: the subprotocol to offer (Sec-WebSocket-Protocol), and the 101 must
// name it; NULL offers none. Bytes the server sent behind the 101 stay in the
// connection.
BnConn *bn_ws_open(const BnTarget *t, const char *path, const char *proto);

// The stream's own target, for a server whose stream lives on another host
// (the Lambda eras, reached direct: API Gateway at M2, IoT Core at M3). From the
// environment: BH_STREAM_HOST (default: the HTTP host) and BH_STREAM_PATH (a
// path with its query, default: the adapter's own). The port, TLS and headers
// are the HTTP target's. Returns BH_STREAM_PATH, or NULL when it is not set.
const char *bn_stream_target(const BnTarget *http, BnTarget *out);

#endif

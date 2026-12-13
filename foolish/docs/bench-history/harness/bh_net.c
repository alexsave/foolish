// bh_net.c - see bh_net.h.
#include "bh_net.h"
#include "bh.h"

#include <errno.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <openssl/err.h>
#include <openssl/ssl.h>
#include <openssl/x509.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>

#define HEAD_MAX 16384

struct BnConn {
    int fd;
    SSL *ssl;
};

// ---- TLS: https.c's rules ----
static SSL_CTX *g_ctx;   // one a process (one seat a process)

static int file_exists(const char *p) {
    struct stat st;
    return stat(p, &st) == 0 && S_ISREG(st.st_mode);
}

static SSL_CTX *ctx_get(const char *ca) {
    if (g_ctx) return g_ctx;
    SSL_CTX *ctx = SSL_CTX_new(TLS_client_method());
    if (!ctx) return NULL;
    SSL_CTX_set_min_proto_version(ctx, TLS1_2_VERSION);
    SSL_CTX_set_verify(ctx, SSL_VERIFY_PEER, NULL);
#ifdef SSL_OP_IGNORE_UNEXPECTED_EOF
    SSL_CTX_set_options(ctx, SSL_OP_IGNORE_UNEXPECTED_EOF);
#endif
    static const char *const KNOWN[] = {
        "/etc/pki/tls/certs/ca-bundle.crt",     // Fedora, RHEL, Amazon Linux
        "/etc/ssl/certs/ca-certificates.crt",   // Debian, Ubuntu, Alpine
        "/etc/ssl/cert.pem",                    // Alpine, macOS's system copy (lagging)
    };
    int ok = 0;
    if (ca && *ca) ok = SSL_CTX_load_verify_locations(ctx, ca, NULL);
    else {
        // OpenSSL's own bundle first, then the fixed list (the static Alpine
        // build's configured file is absent on Amazon Linux), then the defaults.
        const char *own = getenv(X509_get_default_cert_file_env());
        if (!own || !*own) own = X509_get_default_cert_file();
        if (own && *own && file_exists(own)) ok = SSL_CTX_load_verify_locations(ctx, own, NULL);
        for (size_t i = 0; i < sizeof KNOWN / sizeof KNOWN[0] && !ok; i++)
            if (file_exists(KNOWN[i])) ok = SSL_CTX_load_verify_locations(ctx, KNOWN[i], NULL);
        if (!ok) ok = SSL_CTX_set_default_verify_paths(ctx);
    }
    if (!ok) { SSL_CTX_free(ctx); ERR_clear_error(); return NULL; }
    g_ctx = ctx;
    return ctx;
}

static int tcp_connect(const BnTarget *t) {
    char port[16];
    snprintf(port, sizeof port, "%d", t->port);
    struct addrinfo hints, *res = NULL;
    memset(&hints, 0, sizeof hints);
    hints.ai_family = AF_UNSPEC;
    hints.ai_socktype = SOCK_STREAM;
    if (getaddrinfo(t->host ? t->host : "127.0.0.1", port, &hints, &res) != 0) return -1;
    int fd = -1;
    for (struct addrinfo *a = res; a; a = a->ai_next) {
        fd = socket(a->ai_family, a->ai_socktype, a->ai_protocol);
        if (fd < 0) continue;
        if (connect(fd, a->ai_addr, a->ai_addrlen) == 0) break;
        close(fd);
        fd = -1;
    }
    freeaddrinfo(res);
    if (fd < 0) return -1;
    int one = 1;
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one);
#ifdef SO_NOSIGPIPE
    setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &one, sizeof one);
#endif
    return fd;
}

BnConn *bn_open(const BnTarget *t) {
    int64_t t0 = bh_now_us();
    int fd = tcp_connect(t);
    if (fd < 0) return NULL;
    int64_t t1 = bh_now_us();
    BnConn *c = calloc(1, sizeof *c);
    if (!c) { close(fd); return NULL; }
    c->fd = fd;
    if (t->tls) {
        const char *host = t->host ? t->host : "localhost";
        SSL_CTX *ctx = ctx_get(t->ca_file);
        c->ssl = ctx ? SSL_new(ctx) : NULL;
        // The certificate must name the host: no name, no connection (https.c's rule).
        if (!c->ssl || SSL_set_fd(c->ssl, fd) != 1 || SSL_set_tlsext_host_name(c->ssl, host) != 1 ||
            SSL_set1_host(c->ssl, host) != 1 || SSL_connect(c->ssl) != 1) {
            long vr = c->ssl ? SSL_get_verify_result(c->ssl) : 0;
            bh_note_err(t->seat, "tls", (int)vr);
            ERR_clear_error();
            bn_close(c);
            return NULL;
        }
    }
    bh_note_conn(t->seat, t0, t1, bh_now_us(), t->tls);
    return c;
}

void bn_close(BnConn *c) {
    if (!c) return;
    if (c->ssl) SSL_free(c->ssl);   // no close_notify: the peer may be gone
    if (c->fd >= 0) close(c->fd);
    free(c);
}

int bn_fd(const BnConn *c) { return c->fd; }

int bn_pending(const BnConn *c) { return c->ssl ? SSL_pending(c->ssl) : 0; }

int bn_write(BnConn *c, const void *p, size_t n) {
    const unsigned char *b = p;
    while (n) {
        if (c->ssl) {
            int w = SSL_write(c->ssl, b, n > (1u << 30) ? 1 << 30 : (int)n);
            if (w <= 0) {
                int e = SSL_get_error(c->ssl, w);
                if (e == SSL_ERROR_WANT_WRITE || e == SSL_ERROR_WANT_READ) continue;
                ERR_clear_error();
                return -1;
            }
            b += w;
            n -= (size_t)w;
        } else {
            ssize_t w = send(c->fd, b, n, 0);
            if (w < 0) { if (errno == EINTR) continue; return -1; }
            b += w;
            n -= (size_t)w;
        }
    }
    return 0;
}

ssize_t bn_read(BnConn *c, void *p, size_t cap) {
    if (!c->ssl) return recv(c->fd, p, cap, 0);
    errno = 0;
    int r = SSL_read(c->ssl, p, cap > (1u << 30) ? 1 << 30 : (int)cap);
    if (r > 0) return r;
    int e = SSL_get_error(c->ssl, r);
    ERR_clear_error();
    if (e == SSL_ERROR_ZERO_RETURN) return 0;
    if (e == SSL_ERROR_WANT_READ || e == SSL_ERROR_WANT_WRITE) { errno = EAGAIN; return -1; }
    if (e == SSL_ERROR_SYSCALL && errno == 0) return 0;   // closed without close_notify
    if (errno == 0) errno = EIO;
    return -1;
}

// Waits for bytes (decrypted ones count) up to timeout_ms, then reads once.
static ssize_t read_wait(BnConn *c, void *p, size_t cap, int timeout_ms) {
    for (;;) {
        if (!bn_pending(c)) {
            struct pollfd pf = { c->fd, POLLIN, 0 };
            int r = poll(&pf, 1, timeout_ms);
            if (r < 0 && errno == EINTR) continue;
            if (r <= 0) return -1;
        }
        ssize_t n = bn_read(c, p, cap);
        if (n < 0 && (errno == EINTR || errno == EAGAIN)) continue;
        return n;
    }
}

// The bytes of one response, read as they come.
typedef struct { unsigned char *p; size_t len, cap, off; } Buf;

static int fill(BnConn *c, Buf *b, int timeout_ms) {
    if (b->len == b->cap) {
        size_t nc = b->cap ? b->cap * 2 : 65536;
        unsigned char *np = realloc(b->p, nc);
        if (!np) return -1;
        b->p = np;
        b->cap = nc;
    }
    ssize_t n = read_wait(c, b->p + b->len, b->cap - b->len, timeout_ms);
    if (n <= 0) return -1;
    b->len += (size_t)n;
    return 0;
}

static const char *find_crlf2(const Buf *b) {
    for (size_t i = 3; i < b->len; i++)
        if (b->p[i - 3] == '\r' && b->p[i - 2] == '\n' && b->p[i - 1] == '\r' && b->p[i] == '\n') return (const char *)b->p + i + 1;
    return NULL;
}

// The value of header NAME in HEAD (lower or upper case), copied to OUT; NULL for none.
static const char *header(const char *head, size_t head_len, const char *name, char *out, size_t cap) {
    size_t nl = strlen(name);
    for (const char *l = head; l < head + head_len;) {
        const char *e = memchr(l, '\n', (size_t)(head + head_len - l));
        if (!e) break;
        if ((size_t)(e - l) > nl && strncasecmp(l, name, nl) == 0 && l[nl] == ':') {
            const char *v = l + nl + 1;
            while (*v == ' ') v++;
            size_t n = (size_t)(e - v);
            if (n && v[n - 1] == '\r') n--;
            if (n >= cap) n = cap - 1;
            memcpy(out, v, n);
            out[n] = 0;
            return out;
        }
        l = e + 1;
    }
    return NULL;
}

// The Host header: the port only when it is not the scheme's own.
static void host_hdr(const BnTarget *t, char *out, size_t cap) {
    const char *h = t->host ? t->host : "127.0.0.1";
    if (t->port == (t->tls ? 443 : 80)) snprintf(out, cap, "%s", h);
    else snprintf(out, cap, "%s:%d", h, t->port);
}

int bn_request(BnConn *c, const BnTarget *t, const char *method, const char *path, const char *headers,
               const void *body, size_t body_len, int timeout_ms, unsigned char *out, size_t cap,
               size_t *out_len, int *close_after) {
    *out_len = 0;
    *close_after = 0;
    char head[HEAD_MAX], host[300];
    host_hdr(t, host, sizeof host);
    int hn = snprintf(head, sizeof head, "%s %s HTTP/1.1\r\nHost: %s\r\n%s%sContent-Length: %zu\r\n\r\n",
                      method, path, host, t->extra ? t->extra : "", headers ? headers : "", body_len);
    if (hn <= 0 || (size_t)hn >= sizeof head) return -1;
    if (bn_write(c, head, (size_t)hn) || (body_len && bn_write(c, body, body_len))) return -1;
    Buf b = { 0 };
    const char *he;
    while (!(he = find_crlf2(&b)))
        if (fill(c, &b, timeout_ms)) { free(b.p); return -1; }
    size_t head_len = (size_t)(he - (const char *)b.p);
    int status = 0;
    if (sscanf((const char *)b.p, "HTTP/1.%*d %d", &status) != 1) { free(b.p); return -1; }
    char v[64];
    if (header((const char *)b.p, head_len, "connection", v, sizeof v) && strcasecmp(v, "close") == 0) *close_after = 1;
    int chunked = header((const char *)b.p, head_len, "transfer-encoding", v, sizeof v) && strcasecmp(v, "chunked") == 0;
    size_t want = header((const char *)b.p, head_len, "content-length", v, sizeof v) ? strtoul(v, NULL, 10) : 0;
    if (strcmp(method, "HEAD") == 0 || status == 101 || status == 204 || status == 304) { want = 0; chunked = 0; }
    b.off = head_len;
    if (!chunked) {
        while (b.len - b.off < want)
            if (fill(c, &b, timeout_ms)) { free(b.p); return -1; }
        size_t n = want < cap ? want : 0;   // a body larger than CAP is dropped whole, never cut
        memcpy(out, b.p + b.off, n);
        *out_len = n;
        free(b.p);
        return status;
    }
    // Chunked: size line, data, CRLF, until the 0 chunk and its trailer.
    size_t got = 0;
    int over = 0;
    for (;;) {
        const unsigned char *nl;
        while (!(nl = memchr(b.p + b.off, '\n', b.len - b.off)))
            if (fill(c, &b, timeout_ms)) { free(b.p); return -1; }
        size_t sz = strtoul((const char *)b.p + b.off, NULL, 16);
        b.off = (size_t)(nl - b.p) + 1;
        if (sz == 0) {   // the trailer: lines up to an empty one
            for (;;) {
                while (!(nl = memchr(b.p + b.off, '\n', b.len - b.off)))
                    if (fill(c, &b, timeout_ms)) { free(b.p); return -1; }
                size_t ll = (size_t)(nl - (b.p + b.off));
                b.off = (size_t)(nl - b.p) + 1;
                if (ll == 0 || (ll == 1 && b.p[b.off - 2] == '\r')) break;
            }
            break;
        }
        while (b.len - b.off < sz + 2)
            if (fill(c, &b, timeout_ms)) { free(b.p); return -1; }
        if (got + sz <= cap) memcpy(out + got, b.p + b.off, sz);
        else over = 1;
        got += sz;
        b.off += sz + 2;
    }
    *out_len = over ? 0 : got;
    free(b.p);
    return status;
}

BnConn *bn_ws_open(const BnTarget *t, const char *path, const char *proto) {
    BnConn *c = bn_open(t);
    if (!c) return NULL;
    char req[HEAD_MAX], host[300], offer[96] = "";
    host_hdr(t, host, sizeof host);
    if (proto) snprintf(offer, sizeof offer, "Sec-WebSocket-Protocol: %s\r\n", proto);
    int n = snprintf(req, sizeof req,
                     "GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                     "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n%s%s\r\n",
                     path, host, offer, t->extra ? t->extra : "");
    if (n <= 0 || (size_t)n >= sizeof req || bn_write(c, req, (size_t)n)) { bn_close(c); return NULL; }
    // Byte by byte up to the blank line, so a frame right behind the 101 stays in the connection.
    char head[HEAD_MAX];
    size_t hl = 0;
    while (hl < 4 || memcmp(head + hl - 4, "\r\n\r\n", 4) != 0) {
        if (hl + 1 >= sizeof head || read_wait(c, head + hl, 1, 10000) != 1) { bn_close(c); return NULL; }
        hl++;
    }
    head[hl] = 0;
    int status = 0;
    char accept[64];
    if (sscanf(head, "HTTP/1.1 %d", &status) != 1 || status != 101 ||
        !header(head, hl, "sec-websocket-accept", accept, sizeof accept) ||
        strcmp(accept, "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=") != 0) {
        bn_close(c);
        return NULL;
    }
    // RFC 6455 4.1: a client that offered a subprotocol fails a 101 that does not name it.
    char named[96];
    if (proto && (!header(head, hl, "sec-websocket-protocol", named, sizeof named) || strcmp(named, proto) != 0)) {
        bn_close(c);
        return NULL;
    }
    return c;
}

const char *bn_stream_target(const BnTarget *http, BnTarget *out) {
    *out = *http;
    const char *h = getenv("BH_STREAM_HOST");
    if (h && *h) out->host = h;
    const char *p = getenv("BH_STREAM_PATH");
    return p && *p == '/' ? p : NULL;
}

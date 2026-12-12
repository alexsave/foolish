// bh_net.c - see bh_net.h.
#include "bh_net.h"

#include <errno.h>
#include <netdb.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/socket.h>
#include <unistd.h>

#define HEAD_MAX 16384

int bn_connect(const BnTarget *t) {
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

static int write_all(int fd, const void *p, size_t n) {
    const unsigned char *b = p;
    while (n) {
        ssize_t w = send(fd, b, n, 0);
        if (w < 0) { if (errno == EINTR) continue; return -1; }
        b += w;
        n -= (size_t)w;
    }
    return 0;
}

// The bytes of one response, read as they come.
typedef struct { unsigned char *p; size_t len, cap, off; } Buf;

static int fill(int fd, Buf *b, int timeout_ms) {
    if (b->len == b->cap) {
        size_t nc = b->cap ? b->cap * 2 : 65536;
        unsigned char *np = realloc(b->p, nc);
        if (!np) return -1;
        b->p = np;
        b->cap = nc;
    }
    struct pollfd p = { fd, POLLIN, 0 };
    int r = poll(&p, 1, timeout_ms);
    if (r <= 0) return -1;
    ssize_t n = recv(fd, b->p + b->len, b->cap - b->len, 0);
    if (n < 0 && errno == EINTR) return 0;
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

int bn_request(int fd, const BnTarget *t, const char *method, const char *path, const char *headers,
               const void *body, size_t body_len, int timeout_ms, unsigned char *out, size_t cap,
               size_t *out_len, int *close_after) {
    *out_len = 0;
    *close_after = 0;
    char head[HEAD_MAX];
    int hn = snprintf(head, sizeof head, "%s %s HTTP/1.1\r\nHost: %s:%d\r\n%s%sContent-Length: %zu\r\n\r\n",
                      method, path, t->host ? t->host : "127.0.0.1", t->port, t->extra ? t->extra : "",
                      headers ? headers : "", body_len);
    if (hn <= 0 || (size_t)hn >= sizeof head) return -1;
    if (write_all(fd, head, (size_t)hn) || (body_len && write_all(fd, body, body_len))) return -1;
    Buf b = { 0 };
    const char *he;
    while (!(he = find_crlf2(&b)))
        if (fill(fd, &b, timeout_ms)) { free(b.p); return -1; }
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
            if (fill(fd, &b, timeout_ms)) { free(b.p); return -1; }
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
            if (fill(fd, &b, timeout_ms)) { free(b.p); return -1; }
        size_t sz = strtoul((const char *)b.p + b.off, NULL, 16);
        b.off = (size_t)(nl - b.p) + 1;
        if (sz == 0) {   // the trailer: lines up to an empty one
            for (;;) {
                while (!(nl = memchr(b.p + b.off, '\n', b.len - b.off)))
                    if (fill(fd, &b, timeout_ms)) { free(b.p); return -1; }
                size_t ll = (size_t)(nl - (b.p + b.off));
                b.off = (size_t)(nl - b.p) + 1;
                if (ll == 0 || (ll == 1 && b.p[b.off - 2] == '\r')) break;
            }
            break;
        }
        while (b.len - b.off < sz + 2)
            if (fill(fd, &b, timeout_ms)) { free(b.p); return -1; }
        if (got + sz <= cap) memcpy(out + got, b.p + b.off, sz);
        else over = 1;
        got += sz;
        b.off += sz + 2;
    }
    *out_len = over ? 0 : got;
    free(b.p);
    return status;
}

int bn_ws_open(const BnTarget *t, const char *path) {
    int fd = bn_connect(t);
    if (fd < 0) return -1;
    char req[HEAD_MAX];
    int n = snprintf(req, sizeof req,
                     "GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                     "Sec-WebSocket-Version: 13\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n%s\r\n",
                     path, t->host ? t->host : "127.0.0.1", t->port, t->extra ? t->extra : "");
    if (n <= 0 || (size_t)n >= sizeof req || write_all(fd, req, (size_t)n)) { close(fd); return -1; }
    // Byte by byte up to the blank line, so a frame right behind the 101 stays in the socket.
    char head[HEAD_MAX];
    size_t hl = 0;
    while (hl < 4 || memcmp(head + hl - 4, "\r\n\r\n", 4) != 0) {
        struct pollfd p = { fd, POLLIN, 0 };
        if (hl + 1 >= sizeof head || poll(&p, 1, 10000) <= 0 || recv(fd, head + hl, 1, 0) != 1) { close(fd); return -1; }
        hl++;
    }
    head[hl] = 0;
    int status = 0;
    char accept[64];
    if (sscanf(head, "HTTP/1.1 %d", &status) != 1 || status != 101 ||
        !header(head, hl, "sec-websocket-accept", accept, sizeof accept) ||
        strcmp(accept, "s3pPLMBiTxaQ9kYGzzhZRbK+xOo=") != 0) {
        close(fd);
        return -1;
    }
    return fd;
}

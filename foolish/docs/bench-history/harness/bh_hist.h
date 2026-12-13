// bh_hist.h - the history file of the eras whose wire has no move counter
// (ad_express.c: M-6; ad_sbjson.c: M-5 and M-4). A move's version is the place
// of the state it made in the game's HISTORY, a file DIR/<gid> of 17-byte lines
// "<fp>\n" (fp: 16 hex digits of the adapter's fingerprint of the public view).
// Both seats of a game share the file:
//   - a mover (MOVER 1) takes FP among the last BH_HIST_MOVER_LINES lines: a
//     state that comes back is a line of its own, and the line of the mover's
//     own state may be there already (a seat's push appended it) or have a
//     later state behind it (the mover's append came late);
//   - a push (MOVER 0) takes the latest line of FP;
//   - an FP that is not found is appended (flock), and its number is the line count.
// Returns the line number (from 1), or 0 after an error (noted as http_io).
#ifndef BH_HIST_H
#define BH_HIST_H

#include "bh.h"

#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>

#define BH_HIST_LINE 17
#define BH_HIST_READ (BH_HIST_LINE * 4096)
#define BH_HIST_MOVER_LINES 2

static inline uint32_t bh_hist_mark(const char *dir, const char *gid, int seat, uint64_t fp, int mover) {
    char path[640], want[24];
    snprintf(path, sizeof path, "%s/%s", dir, gid);
    snprintf(want, sizeof want, "%016llx\n", (unsigned long long)fp);
    int fd = open(path, O_RDWR | O_CREAT | O_APPEND, 0644);
    if (fd < 0) { bh_note_err(seat, "http_io", errno); return 0; }
    flock(fd, LOCK_EX);
    struct stat st;
    uint32_t n = 0, idx = 0;
    if (fstat(fd, &st) == 0) {
        n = (uint32_t)(st.st_size / BH_HIST_LINE);
        uint32_t rd = n > BH_HIST_READ / BH_HIST_LINE ? BH_HIST_READ / BH_HIST_LINE : n;
        char *buf = malloc(BH_HIST_READ);
        if (buf && rd && pread(fd, buf, (size_t)rd * BH_HIST_LINE, (off_t)(n - rd) * BH_HIST_LINE) == (ssize_t)rd * BH_HIST_LINE) {
            uint32_t from = mover && rd > BH_HIST_MOVER_LINES ? rd - BH_HIST_MOVER_LINES : 0;
            for (uint32_t i = rd; i > from; i--)
                if (memcmp(buf + (size_t)(i - 1) * BH_HIST_LINE, want, BH_HIST_LINE) == 0) { idx = n - rd + i; break; }
        }
        free(buf);
    }
    if (!idx) {
        if (write(fd, want, BH_HIST_LINE) == BH_HIST_LINE) idx = n + 1;
        else bh_note_err(seat, "http_io", errno);
    }
    flock(fd, LOCK_UN);
    close(fd);
    return idx;
}

#endif

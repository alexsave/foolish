// bh_cpu.c - bh-cpu PID OUT: samples the CPU time of process PID every 0.2 s
// until it ends, appending to OUT. No fork and no exec a sample: it reads the
// files itself. bh-summary --cpu-linux / --cpu-mac read the lines.
//
// Linux (from /proc; the line format of memtest/nano-2026-11/grav/pkg2/cpu.sh):
//   K <clock ticks a second>
//   S <epoch> <aggregate /proc/stat cpu jiffies: user nice system idle iowait irq softirq steal>
//   P <epoch> <process utime stime, clock ticks (/proc/PID/stat fields 14 and 15)>
//   T <epoch> <tid> <utime> <stime> <last cpu (field 39)> <comm, spaces as _>   (every /proc/PID/task/TID/stat)
//   W <epoch> <tid> <run_ns> <runq_wait_ns> <timeslices>                      (every /proc/PID/task/TID/schedstat)
// macOS (RIG-ONLY: the process total, no threads):
//   P <epoch> <cpu_s, user + system>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#ifdef __APPLE__
#include <libproc.h>
#include <mach/mach_time.h>
#endif

static double epoch_s(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return (double)ts.tv_sec + ts.tv_nsec / 1e9;
}

static void nap(void) {
    struct timespec ts = { 0, 200000000 };
    while (nanosleep(&ts, &ts) != 0 && errno == EINTR) {}
}

#ifdef __linux__
// The whole of a small /proc file into buf; its length, or -1.
static int slurp(const char *path, char *buf, size_t cap) {
    int fd = open(path, O_RDONLY);
    if (fd < 0) return -1;
    ssize_t n = read(fd, buf, cap - 1);
    close(fd);
    if (n < 0) return -1;
    buf[n] = 0;
    return (int)n;
}

// The fields after "(comm) " of a stat line: f[0] is field 3 (state).
static int stat_fields(char *line, char **comm, char **f, int max) {
    char *o = strchr(line, '('), *c = strrchr(line, ')');
    if (!o || !c) return 0;
    *c = 0;
    *comm = o + 1;
    for (char *p = *comm; *p; p++)
        if (*p == ' ') *p = '_';
    int n = 0;
    for (char *p = strtok(c + 2, " \n"); p && n < max; p = strtok(NULL, " \n")) f[n++] = p;
    return n;
}

int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: bh-cpu PID OUT\n"); return 2; }
    int pid = atoi(argv[1]);
    FILE *out = fopen(argv[2], "w");
    if (!out) { perror(argv[2]); return 1; }
    fprintf(out, "K %ld\n", sysconf(_SC_CLK_TCK));
    char path[320], buf[4096], *f[64], *comm;
    while (kill(pid, 0) == 0 || errno == EPERM) {
        double t = epoch_s();
        if (slurp("/proc/stat", buf, sizeof buf) > 0) {
            unsigned long long v[8] = { 0 };
            if (sscanf(buf, "cpu %llu %llu %llu %llu %llu %llu %llu %llu", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6], &v[7]) == 8)
                fprintf(out, "S %.6f %llu %llu %llu %llu %llu %llu %llu %llu\n", t, v[0], v[1], v[2], v[3], v[4], v[5], v[6], v[7]);
        }
        snprintf(path, sizeof path, "/proc/%d/stat", pid);
        if (slurp(path, buf, sizeof buf) <= 0 || stat_fields(buf, &comm, f, 64) <= 12) break;
        if (f[0][0] == 'Z' || f[0][0] == 'X') break;   // it has ended; nobody has reaped it yet
        fprintf(out, "P %.6f %s %s\n", t, f[11], f[12]);
        snprintf(path, sizeof path, "/proc/%d/task", pid);
        DIR *d = opendir(path);
        if (!d) break;
        for (struct dirent *e; (e = readdir(d));) {
            if (e->d_name[0] < '0' || e->d_name[0] > '9') continue;
            snprintf(path, sizeof path, "/proc/%d/task/%s/stat", pid, e->d_name);
            if (slurp(path, buf, sizeof buf) > 0 && stat_fields(buf, &comm, f, 64) > 36)
                fprintf(out, "T %.6f %s %s %s %s %s\n", t, e->d_name, f[11], f[12], f[36], comm);
            snprintf(path, sizeof path, "/proc/%d/task/%s/schedstat", pid, e->d_name);
            unsigned long long run, wait, slices;
            if (slurp(path, buf, sizeof buf) > 0 && sscanf(buf, "%llu %llu %llu", &run, &wait, &slices) == 3)
                fprintf(out, "W %.6f %s %llu %llu %llu\n", t, e->d_name, run, wait, slices);
        }
        closedir(d);
        fflush(out);
        nap();
    }
    fclose(out);
    return 0;
}
#elif defined(__APPLE__)
int main(int argc, char **argv) {
    if (argc != 3) { fprintf(stderr, "usage: bh-cpu PID OUT\n"); return 2; }
    int pid = atoi(argv[1]);
    FILE *out = fopen(argv[2], "w");
    if (!out) { perror(argv[2]); return 1; }
    mach_timebase_info_data_t tb;
    mach_timebase_info(&tb);
    for (;;) {
        double t = epoch_s();
        struct rusage_info_v2 ri;
        if (proc_pid_rusage(pid, RUSAGE_INFO_V2, (rusage_info_t *)&ri) != 0) break;
        double ns = (double)(ri.ri_user_time + ri.ri_system_time) * tb.numer / tb.denom;
        fprintf(out, "P %.6f %.3f\n", t, ns / 1e9);
        fflush(out);
        nap();
    }
    fclose(out);
    return 0;
}
#endif

/* Keeps blocks of 256 MB or more in a file when they do not fit in memory: the part played by the swap file of the study (cloud/vm_scans.sh), which these machines do not allow.
   It touches no calculation; it only decides where the blocks live. LIMITE_GB: how much of them stays in memory. */
#include <errno.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
extern void *__libc_malloc(size_t); extern void *__libc_memalign(size_t, size_t); extern void __libc_free(void *); extern void *__libc_realloc(void *, size_t);
#define GRANDE (256UL << 20)
#define N 4096
static struct { void *p; size_t n; int archivo; } T[N]; static size_t en_ram; static pthread_mutex_t M = PTHREAD_MUTEX_INITIALIZER;
static size_t limite(void) { static size_t v; if (!v) { const char *e = getenv("LIMITE_GB"); v = (size_t)(e ? atoi(e) : 22) << 30; } return v; }
static void *grande(size_t n) {
    n = (n + 4095) & ~4095UL; int libre = -1, archivo; void *p = MAP_FAILED; pthread_mutex_lock(&M);
    for (int i = 0; i < N; i++) if (!T[i].p) { libre = i; break; }
    archivo = en_ram + n > limite();
    if (libre >= 0) {
        if (archivo) { char f[] = "/memoria/bloque_XXXXXX"; int d = mkstemp(f); if (d >= 0) { unlink(f); if (!ftruncate(d, n)) p = mmap(0, n, PROT_READ | PROT_WRITE, MAP_SHARED, d, 0); close(d); } }
        else p = mmap(0, n, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (p != MAP_FAILED) { T[libre].p = p; T[libre].n = n; T[libre].archivo = archivo; if (!archivo) en_ram += n; }
    }
    pthread_mutex_unlock(&M); return p == MAP_FAILED ? NULL : p;
}
static size_t tamano(void *p) { size_t n = 0; if (!((uintptr_t)p & 4095)) { pthread_mutex_lock(&M); for (int i = 0; i < N; i++) if (T[i].p == p) { n = T[i].n; break; } pthread_mutex_unlock(&M); } return n; }
void free(void *p) {
    if (p && !((uintptr_t)p & 4095)) {
        size_t n = 0; pthread_mutex_lock(&M);
        for (int i = 0; i < N; i++) if (T[i].p == p) { n = T[i].n; if (!T[i].archivo) en_ram -= n; T[i].p = NULL; break; }
        pthread_mutex_unlock(&M); if (n) { munmap(p, n); return; }
    }
    __libc_free(p);
}
void *malloc(size_t n) { if (n >= GRANDE) { void *p = grande(n); if (p) return p; } return __libc_malloc(n); }
int posix_memalign(void **r, size_t a, size_t n) { void *p = n >= GRANDE && a <= 4096 ? grande(n) : NULL; if (!p) p = __libc_memalign(a, n); if (!p) return ENOMEM; *r = p; return 0; }
void *memalign(size_t a, size_t n) { void *p = NULL; return posix_memalign(&p, a, n) ? NULL : p; }
void *aligned_alloc(size_t a, size_t n) { return memalign(a, n); }
void *realloc(void *p, size_t n) {
    size_t v = p ? tamano(p) : 0; if (!v && n < GRANDE) return __libc_realloc(p, n);
    if (!v) return __libc_realloc(p, n);
    void *q = malloc(n); if (!q) return NULL; memcpy(q, p, v < n ? v : n); free(p); return q;
}

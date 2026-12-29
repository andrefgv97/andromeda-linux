/* Programas que hacen de otros, para ver quién cae primero cuando se acaba la memoria (ver fusible.py).

     modelo MB puerto       un llama-server con el modelo en la gráfica: memoria que el núcleo no le apunta a nadie
     estudio MB archivo     un estudio de audio: cada 10 ms lee sus muestras; anota cuántas veces llegó tarde
     crece MB/s MB activo%  un navegador que no deja de abrir pestañas
     vigia archivo          cada 100 ms, cuánta memoria queda y cuánto llevan detenidos los programas

   Es una medición de una sola vez: no forma parte de Andromeda. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/dma-heap.h>
#include <netinet/in.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

#define MB (1UL << 20)
static double ahora(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + t.tv_nsec / 1e9; }
static uint64_t semilla = 88172645463325252ULL;
static uint64_t azar(void) { semilla ^= semilla << 13; semilla ^= semilla >> 7; semilla ^= semilla << 17; return semilla; }

/* Una página que se comprime más o menos a la mitad, como las de un programa cualquiera. */
static void llena(unsigned char *p, size_t n) {
    for (size_t i = 0; i < n; i += 4096) {
        uint64_t *q = (uint64_t *)(p + i);
        for (int k = 0; k < 240; k++) q[k] = azar();
        for (int k = 240; k < 512; k++) q[k] = i;
    }
}

static int modelo(long mb, int puerto) {
    prctl(PR_SET_NAME, "llama-server");
    int monton = open("/dev/dma_heap/system", O_RDWR | O_CLOEXEC);
    long puesto = 0;
    const char *como = "dma_heap";
    for (; monton >= 0 && puesto < mb; puesto += 128) {
        struct dma_heap_allocation_data d = {.len = 128 * MB, .fd_flags = O_RDWR | O_CLOEXEC};
        if (ioctl(monton, DMA_HEAP_IOCTL_ALLOC, &d) < 0) { fprintf(stderr, "dma_heap: %s a los %ld MB\n", strerror(errno), puesto); break; }
    }
    if (!puesto) {
        como = "mlock";
        for (; puesto < mb; puesto += 128) {
            unsigned char *p = mmap(NULL, 128 * MB, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (p == MAP_FAILED) break;
            llena(p, 128 * MB);
            if (mlock(p, 128 * MB) < 0) como = "anónima";
        }
    }
    fprintf(stderr, "modelo listo: %ld MB por %s, pid %d\n", puesto, como, getpid());
    int s = socket(AF_INET, SOCK_STREAM, 0), uno = 1;
    setsockopt(s, SOL_SOCKET, SO_REUSEADDR, &uno, sizeof uno);
    struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(puerto), .sin_addr.s_addr = htonl(INADDR_LOOPBACK)};
    if (bind(s, (void *)&a, sizeof a) < 0 || listen(s, 8) < 0) { perror("puerto"); return 1; }
    for (;;) {
        int c = accept(s, NULL, NULL);
        if (c < 0) continue;
        char pedido[2048];
        ssize_t n = read(c, pedido, sizeof pedido - 1);
        const char *cuerpo = "{\"error\":\"no\"}", *estado = "404 Not Found";
        if (n > 0 && (pedido[n] = 0, strstr(pedido, "GET /models") || strstr(pedido, "GET /v1/models"))) { cuerpo = "{\"data\":[{\"id\":\"prueba-30b\"}]}"; estado = "200 OK"; }
        dprintf(c, "HTTP/1.1 %s\r\nContent-Type: application/json\r\nContent-Length: %zu\r\nConnection: close\r\n\r\n%s", estado, strlen(cuerpo), cuerpo);
        close(c);
    }
}

static int estudio(long mb, const char *archivo) {
    prctl(PR_SET_NAME, "ardour-prueba");
    unsigned char *p = mmap(NULL, mb * MB, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    llena(p, mb * MB);
    struct sched_param prioridad = {.sched_priority = 20};
    int rt = sched_setscheduler(0, SCHED_FIFO, &prioridad) == 0;
    FILE *f = fopen(archivo, "w");
    fprintf(f, "# tiempo real: %s\n", rt ? "sí" : "no");
    double sigue = ahora(), segundo = sigue + 1, peor = 0;
    volatile unsigned suma = 0;
    long tarde = 0;
    for (;;) {
        sigue += 0.01;
        struct timespec t = {(time_t)sigue, (long)((sigue - (time_t)sigue) * 1e9)};
        clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &t, NULL);
        for (int k = 0; k < 48; k++) suma += p[(azar() % (mb * 256)) * 4096];
        double retraso = ahora() - sigue;
        if (retraso > peor) peor = retraso;
        if (retraso > 0.01) { tarde++; sigue = ahora(); }
        if (ahora() > segundo) {
            fprintf(f, "%.2f %ld %.4f\n", ahora(), tarde, peor);
            fflush(f);
            segundo = ahora() + 1; tarde = 0; peor = 0;
        }
    }
    return 0;
}

static int crece(long por_segundo, long tope, int activo) {
    prctl(PR_SET_NAME, "navegador-prueb");
    size_t trozo = 4 * MB, n = 0, cuantos = tope / 4;
    unsigned char **p = calloc(cuantos + 1, sizeof *p);
    double t0 = ahora();
    volatile unsigned suma = 0;
    for (;;) {
        while (n < cuantos && n * 4.0 < (ahora() - t0) * por_segundo) {
            p[n] = mmap(NULL, trozo, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
            if (p[n] == MAP_FAILED) { fprintf(stderr, "sin más: %zu MB\n", n * 4); break; }
            llena(p[n], trozo);
            n++;
        }
        /* Lo que está usando ahora mismo: lo más nuevo. */
        size_t usa = n * activo / 100 + 1;
        if (usa > n) usa = n;
        for (int k = 0; k < 400 && n; k++) suma += p[n - 1 - azar() % usa][(azar() % 1024) * 4096];
        usleep(10000);
    }
    return 0;
}

static int vigia(const char *archivo) {
    struct sched_param prioridad = {.sched_priority = 5};
    sched_setscheduler(0, SCHED_FIFO, &prioridad);
    int f = open(archivo, O_WRONLY | O_CREAT | O_TRUNC, 0644), m = open("/proc/meminfo", O_RDONLY), s = open("/proc/pressure/memory", O_RDONLY);
    mlockall(MCL_CURRENT | MCL_FUTURE);
    static char b[8192];
    for (;;) {
        long libre = 0, cambio = 0, todo = 0, anon = 0;
        unsigned long some = 0, full = 0;
        double t = ahora();
        ssize_t n = pread(m, b, sizeof b - 1, 0);
        if (n > 0) {
            b[n] = 0;
            char *x;
            if ((x = strstr(b, "MemAvailable:"))) libre = atol(x + 13);
            if ((x = strstr(b, "SwapTotal:"))) todo = atol(x + 10);
            if ((x = strstr(b, "SwapFree:"))) cambio = todo - atol(x + 9);
            if ((x = strstr(b, "AnonPages:"))) anon = atol(x + 10);
        }
        n = pread(s, b, sizeof b - 1, 0);
        if (n > 0) {
            b[n] = 0;
            char *x = strstr(b, "total=");
            if (x) { some = strtoul(x + 6, NULL, 10); x = strstr(x + 6, "total="); if (x) full = strtoul(x + 6, NULL, 10); }
        }
        int largo = snprintf(b, sizeof b, "%.2f %ld %ld %ld %lu %lu\n", t, libre / 1024, cambio / 1024, anon / 1024, some / 1000, full / 1000);
        if (write(f, b, largo) < 0) return 1;
        usleep(100000);
    }
}

int main(int n, char **a) {
    if (n >= 4 && !strcmp(a[1], "modelo")) return modelo(atol(a[2]), atoi(a[3]));
    if (n >= 4 && !strcmp(a[1], "estudio")) return estudio(atol(a[2]), a[3]);
    if (n >= 5 && !strcmp(a[1], "crece")) return crece(atol(a[2]), atol(a[3]), atoi(a[4]));
    if (n >= 3 && !strcmp(a[1], "vigia")) return vigia(a[2]);
    return 2;
}

#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <time.h>
#include <inttypes.h>
#include <errno.h>

#ifndef OUTPUT_HOP
#error OUTPUT_HOP must be set per rate
#endif

void *stream_create(const char *, const char *);
void stream_destroy(void *);
void stream_reset(void *);
int stream_push(void *, const int16_t *, int16_t *);
int stream_flush(void *, int16_t *);
int stream_decode_clip(void *, const int16_t *, size_t, int16_t *);

enum { INPUT_HOP = 40, CLIPS = 20, REPEATS = 5, MAX_CORES = 4 };
static const int64_t window_ns = 30000000000LL;
typedef struct {
    char name[80];
    size_t samples, hops;
    int16_t *pcm;
} Clip;
typedef struct {
    void *stream;
    size_t index;
    uint64_t hops, samples;
    int failed;
} Worker;

static Clip clips[CLIPS];
static pthread_barrier_t start_gate;
static int64_t deadline;

static void fail(const char *message)
{
    fprintf(stderr, "%s\n", message);
    exit(1);
}

static int64_t now(void)
{
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts))
        fail("CLOCK_MONOTONIC unavailable");
    return ts.tv_sec * INT64_C(1000000000) + ts.tv_nsec;
}

static void wait_until(int64_t time)
{
    struct timespec ts = { time / 1000000000, time % 1000000000 };
    int rc;
    do {
        rc = clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL);
    } while (rc == EINTR);
    if (rc)
        fail("clock_nanosleep failed");
}

static void load_cohort(const char *root)
{
    char path[4096];
    snprintf(path, sizeof(path), "%s/cohort.tsv", root);
    FILE *roster = fopen(path, "r");
    if (!roster)
        fail("cannot open cohort.tsv");
    for (size_t i = 0; i < CLIPS; ++i) {
        Clip *clip = &clips[i];
        size_t padded;
        if (fscanf(roster, "%79[a-zA-Z0-9_] %zu %zu\n", clip->name, &clip->samples, &padded) != 3 ||
            !padded || padded > 1000000 || padded % INPUT_HOP || clip->samples > padded ||
            padded - clip->samples >= INPUT_HOP)
            fail("invalid cohort row");
        clip->hops = padded / INPUT_HOP;
        snprintf(path, sizeof(path), "%s/pcm/%s.pcm", root, clip->name);
        clip->pcm = malloc(padded * sizeof(*clip->pcm));
        FILE *input = fopen(path, "rb");
        if (!input || !clip->pcm || fread(clip->pcm, sizeof(*clip->pcm), padded, input) != padded ||
            fgetc(input) != EOF || ferror(input) || fclose(input))
            fail("cannot read exact padded clip");
    }
    if (fgetc(roster) != EOF || ferror(roster) || fclose(roster))
        fail("expected exactly 20 clips");
}

static void parity(void *stream, const char *output_dir)
{
    for (size_t i = 0; i < CLIPS; ++i) {
        const Clip *clip = &clips[i];
        size_t length = clip->hops * OUTPUT_HOP;
        int16_t *output = malloc(length * sizeof(*output));
        if (!output || stream_decode_clip(stream, clip->pcm, clip->hops, output))
            fail("PCM decode failed");
        char path[4096];
        snprintf(path, sizeof(path), "%s/%s.pcm", output_dir, clip->name);
        FILE *file = fopen(path, "wb");
        if (!file || fwrite(output, sizeof(*output), length, file) != length || fclose(file))
            fail("cannot write PCM");
        free(output);
    }
}

static void count_hop(Worker *worker, const Clip *clip, size_t index)
{
    size_t remaining = clip->samples - index * INPUT_HOP;
    worker->samples += remaining < INPUT_HOP ? remaining : INPUT_HOP;
    ++worker->hops;
}

static void *load(void *opaque)
{
    Worker *worker = opaque;
    int16_t out[OUTPUT_HOP];
    pthread_barrier_wait(&start_gate);
    for (size_t index = worker->index; now() < deadline; index = (index + 1) % CLIPS) {
        const Clip *clip = &clips[index];
        stream_reset(worker->stream);
        for (size_t hop = 0; hop < clip->hops; ++hop) {
            int rc = stream_push(worker->stream, clip->pcm + hop * INPUT_HOP, out);
            if (rc != (hop > 0)) {
                worker->failed = 1;
                return NULL;
            }
            if (now() >= deadline)
                return NULL;
            if (hop)
                count_hop(worker, clip, hop - 1);
        }
        if (stream_flush(worker->stream, out) != 1) {
            worker->failed = 1;
            return NULL;
        }
        if (now() < deadline)
            count_hop(worker, clip, clip->hops - 1);
    }
    return NULL;
}

static void measure(Worker *workers, size_t cores)
{
    int16_t output[OUTPUT_HOP];
    for (size_t i = 0; i < cores; ++i) {
        stream_reset(workers[i].stream);
        if (stream_push(workers[i].stream, clips[i].pcm, output) ||
            stream_flush(workers[i].stream, output) != 1)
            fail("warm-up failed");
    }
    puts("repeat,phase,start_mono_ns,end_mono_ns,hops,unpadded_input_samples");
    for (int rep = 1; rep <= REPEATS; ++rep) {
        int64_t begin = now(), end = begin + window_ns;
        wait_until(end);
        printf("%d,idle,%" PRId64 ",%" PRId64 ",0,0\n", rep, begin, end);
        fflush(stdout);

        pthread_t threads[MAX_CORES];
        if (pthread_barrier_init(&start_gate, NULL, cores + 1))
            fail("cannot initialize worker barrier");
        for (size_t i = 0; i < cores; ++i) {
            workers[i].hops = workers[i].samples = 0;
            if (pthread_create(&threads[i], NULL, load, &workers[i]))
                fail("cannot start worker");
        }
        begin = now();
        deadline = begin + window_ns;
        pthread_barrier_wait(&start_gate);

        uint64_t hops = 0, samples = 0;
        for (size_t i = 0; i < cores; ++i) {
            if (pthread_join(threads[i], NULL) || workers[i].failed)
                fail("worker decode failed");
            hops += workers[i].hops;
            samples += workers[i].samples;
        }
        pthread_barrier_destroy(&start_gate);
        if (!hops || now() > deadline + 100000000LL)
            fail("load window missed its deadline");
        printf("%d,load,%" PRId64 ",%" PRId64 ",%" PRIu64 ",%" PRIu64 "\n",
               rep, begin, deadline, hops, samples);
        fflush(stdout);
    }
}

int main(int argc, char **argv)
{
    uint16_t endian = 1;
    if (*(const unsigned char *)&endian != 1)
        fail("little-endian PCM host required");
    if (argc != 6)
        fail("usage: arm KIT DESCRIPTOR ROM parity OUTDIR | arm KIT DESCRIPTOR ROM measure CORES");
    int checking = !strcmp(argv[4], "parity");
    size_t cores = 1;
    if (!checking) {
        if (strcmp(argv[4], "measure") || (strcmp(argv[5], "1") && strcmp(argv[5], "4")))
            fail("invalid mode or core count");
        cores = (size_t)atoi(argv[5]);
    }
    load_cohort(argv[1]);
    Worker workers[MAX_CORES] = {0};
    for (size_t i = 0; i < cores; ++i) {
        workers[i].index = i * (CLIPS / cores);
        workers[i].stream = stream_create(argv[2], argv[3]);
        if (!workers[i].stream)
            fail("cannot load model images");
    }
    if (checking)
        parity(workers[0].stream, argv[5]);
    else
        measure(workers, cores);
    for (size_t i = 0; i < cores; ++i)
        stream_destroy(workers[i].stream);
    for (size_t i = 0; i < CLIPS; ++i)
        free(clips[i].pcm);
}

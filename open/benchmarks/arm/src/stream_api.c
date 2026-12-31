/* Compiled after the corresponding C99 front end in a generated translation unit. */
#include "stream.h"

enum { LOW_HOP = 40, PCM_HISTORY = 4 * LOW_HOP, SPECTRA = 3 };

typedef struct {
    StreamGraph graph;
    int16_t input[PCM_HISTORY];
    int64_t positions[PCM_HISTORY];
    int32_t real[SPECTRA][NBIN];
    int32_t imag[SPECTRA][NBIN];
    int64_t tail[STREAM_TAIL];
    int64_t size;
    int64_t frame;
    int flushed;
} Decoder;

void *stream_create(const char *desc, const char *rom)
{
    Decoder *decoder = calloc(1, sizeof(*decoder));
    if (!decoder)
        return NULL;
    if (stream_graph_load(&decoder->graph, desc, rom)) {
        free(decoder->graph.descriptor);
        free(decoder->graph.rom);
        free(decoder);
        return NULL;
    }
    return decoder;
}

void stream_reset(void *handle)
{
    Decoder *decoder = handle;
    memset(decoder->graph.pooled, 0, sizeof(decoder->graph.pooled));
    memset(decoder->positions, 0, sizeof(decoder->positions));
    memset(decoder->tail, 0, sizeof(decoder->tail));
    decoder->size = 0;
    decoder->frame = 0;
    decoder->flushed = 0;
}

void stream_destroy(void *handle)
{
    Decoder *decoder = handle;
    free(decoder->graph.descriptor);
    free(decoder->graph.rom);
    free(decoder);
}

static int decode_frame(Decoder *decoder, int16_t *output)
{
    int slots = decoder->frame < SPECTRA - 1 ? (int)decoder->frame + 1 : SPECTRA;
    if (decoder->frame >= SPECTRA) {
        memmove(decoder->real, decoder->real + 1, (SPECTRA - 1) * sizeof(decoder->real[0]));
        memmove(decoder->imag, decoder->imag + 1, (SPECTRA - 1) * sizeof(decoder->imag[0]));
    }
    for (int i = 0; i < NFFT; ++i) {
        int64_t at = decoder->frame * STREAM_HOP - (STREAM_HOP + STREAM_HISTORY) + i;
        int32_t up = 0;
        if (i < STREAM_WINDOW && at >= 0 && at < decoder->size * STREAM_RATIO) {
            int64_t src = at + 6 * STREAM_RATIO;
            int phase = src % STREAM_RATIO;
            int64_t idx = src / STREAM_RATIO;
            int64_t sum = 0;
            for (int tap = 0; tap < 12; ++tap) {
                int64_t x = idx - tap;
                if (x < 0 || x >= decoder->size)
                    continue;
                int ring = x % PCM_HISTORY;
                if (decoder->positions[ring] != x + 1)
                    return -2;
                sum += (int64_t)decoder->input[ring] * STREAM_SRC[phase][tap];
            }
            v5_bound48(sum);
            up = (int32_t)v5_sat16(v5_rne(sum, 32768)) * 256;
        }
        f_r[i] = i < STREAM_WINDOW
            ? v5_sat24(v5_rne((int64_t)up * STREAM_ANALYSIS[i], 32768))
            : 0;
        f_i[i] = 0;
    }
    FFT(0);
    f_i[0] = 0;
    f_i[NBIN - 1] = 0;
    memcpy(decoder->real[slots - 1], f_r, sizeof(decoder->real[0]));
    memcpy(decoder->imag[slots - 1], f_i, sizeof(decoder->imag[0]));
    int32_t features[SPECTRA][9 * NBIN];
    NFR = slots;
    fillFeatures(&decoder->real[0][0], &decoder->imag[0][0], &features[0][0], NULL);
    int32_t *logits = NULL;
    if (stream_graph(features[slots - 1], &decoder->graph, &logits))
        return -3;
    cutoff = NBIN - 1;
    int32_t pr[NBIN], pi[NBIN], yr[NBIN], yi[NBIN];
    NFR = 1;
    synthHead(logits, decoder->real[slots - 1], decoder->imag[slots - 1],
              pr, pi, yr, yi, output, NULL, NULL, 0, decoder->tail);
    free(logits);
    return decoder->frame++ > 0;
}

int stream_push(void *handle, const int16_t *hop, int16_t *out)
{
    Decoder *decoder = handle;
    if (decoder->flushed)
        return -1;
    for (int i = 0; i < LOW_HOP; ++i) {
        int ring = decoder->size % PCM_HISTORY;
        decoder->input[ring] = hop[i];
        decoder->positions[ring] = ++decoder->size;
    }
    return decode_frame(decoder, out);
}

int stream_flush(void *handle, int16_t *out)
{
    Decoder *decoder = handle;
    if (decoder->flushed)
        return -1;
    decoder->flushed = 1;
    return decoder->size ? decode_frame(decoder, out) : 0;
}


int stream_decode_clip(void *handle, const int16_t *input, size_t hops, int16_t *output)
{
    if (!hops)
        return -1;
    stream_reset(handle);
    for (size_t at = 0; at < hops; ++at) {
        size_t index = at ? at - 1 : 0;
        int rc = stream_push(handle, input + at * LOW_HOP, output + index * STREAM_HOP);
        if (rc != (at > 0))
            return -2;
    }
    if (stream_flush(handle, output + (hops - 1) * STREAM_HOP) != 1)
        return -3;
    return 0;
}

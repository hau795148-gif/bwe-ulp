#ifndef STREAM_H
#define STREAM_H
#include <stddef.h>
#include <stdint.h>

enum { POOL_WIDTH = 32 * 9, TEMP_HISTORY = 4 };

typedef struct {
    unsigned char *descriptor;
    unsigned char *rom;
    size_t descriptor_size;
    size_t rom_size;
    int32_t pooled[TEMP_HISTORY][POOL_WIDTH];
} StreamGraph;

int stream_graph_load(StreamGraph *graph, const char *desc, const char *rom);
int stream_graph(const int32_t *features, StreamGraph *graph, int32_t **logits);
#endif

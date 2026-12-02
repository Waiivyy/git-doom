#ifndef HEADLESS_GIF_H
#define HEADLESS_GIF_H

#include <stddef.h>

typedef struct
{
    const unsigned char *pixels;   // width * height palette indices
    const unsigned char *palette;  // 256 RGB triplets
    int tics;                      // how long the frame stays up (35 per second)
} gif_frame_t;

// Encode an animated, looping GIF into a malloc'd buffer. Identical
// consecutive frames are merged and only the changed rectangle of each
// frame is stored. Returns the size in bytes, or 0 on failure.
size_t gif_encode(const gif_frame_t *frames, int count, int width, int height,
                  int scale, unsigned char **out);

#endif

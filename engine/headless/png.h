#ifndef HEADLESS_PNG_H
#define HEADLESS_PNG_H

// Write an 8-bit indexed image, upscaled by an integer factor with
// nearest-neighbour sampling. palette is 256 RGB triplets.
int png_write_indexed(const char *path, const unsigned char *pixels,
                      int width, int height, int scale,
                      const unsigned char *palette);

#endif

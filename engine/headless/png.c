// Minimal indexed-colour PNG writer (8-bit palette, zlib compressed).

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <zlib.h>

#include "png.h"

static void put_u32(unsigned char *p, unsigned long v)
{
    p[0] = (v >> 24) & 0xff;
    p[1] = (v >> 16) & 0xff;
    p[2] = (v >> 8) & 0xff;
    p[3] = v & 0xff;
}

static int write_chunk(FILE *f, const char *type, const unsigned char *data,
                       unsigned long len)
{
    unsigned char hdr[8];
    unsigned char crcbuf[4];
    unsigned long crc;

    put_u32(hdr, len);
    memcpy(hdr + 4, type, 4);
    crc = crc32(0L, (const Bytef *) type, 4);
    if (len > 0)
        crc = crc32(crc, data, len);
    put_u32(crcbuf, crc);

    if (fwrite(hdr, 1, 8, f) != 8)
        return -1;
    if (len > 0 && fwrite(data, 1, len, f) != len)
        return -1;
    if (fwrite(crcbuf, 1, 4, f) != 4)
        return -1;
    return 0;
}

int png_write_indexed(const char *path, const unsigned char *pixels,
                      int width, int height, int scale,
                      const unsigned char *palette)
{
    static const unsigned char sig[8] = {137, 80, 78, 71, 13, 10, 26, 10};
    int out_w = width * scale;
    int out_h = height * scale;
    size_t row_len = (size_t) out_w + 1;
    size_t raw_len = row_len * out_h;
    unsigned char *raw;
    unsigned char *packed;
    uLongf packed_len;
    unsigned char ihdr[13];
    FILE *f;
    int x, y, ret = -1;

    raw = malloc(raw_len);
    packed_len = compressBound(raw_len);
    packed = malloc(packed_len);
    if (raw == NULL || packed == NULL)
        goto done;

    for (y = 0; y < out_h; y++)
    {
        const unsigned char *src = pixels + (size_t) (y / scale) * width;
        unsigned char *dst = raw + (size_t) y * row_len;

        dst[0] = 0; // filter: none
        for (x = 0; x < out_w; x++)
            dst[1 + x] = src[x / scale];
    }

    if (compress2(packed, &packed_len, raw, raw_len, 9) != Z_OK)
        goto done;

    put_u32(ihdr, out_w);
    put_u32(ihdr + 4, out_h);
    ihdr[8] = 8;   // bit depth
    ihdr[9] = 3;   // colour type: indexed
    ihdr[10] = 0;
    ihdr[11] = 0;
    ihdr[12] = 0;

    f = fopen(path, "wb");
    if (f == NULL)
        goto done;

    if (fwrite(sig, 1, 8, f) == 8
     && write_chunk(f, "IHDR", ihdr, 13) == 0
     && write_chunk(f, "PLTE", palette, 768) == 0
     && write_chunk(f, "IDAT", packed, packed_len) == 0
     && write_chunk(f, "IEND", NULL, 0) == 0)
    {
        ret = 0;
    }

    if (fclose(f) != 0)
        ret = -1;

done:
    free(raw);
    free(packed);
    return ret;
}

// Small GIF89a encoder for palettised Doom frames.
//
// Doom already renders into a 256-colour palette, so frames go straight
// into LZW without any quantisation. Palette flashes (damage, pickups)
// get a local colour table and a full-frame redraw.

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include "gif.h"

#define TICRATE 35

typedef struct
{
    unsigned char *data;
    size_t len;
    size_t cap;
    int failed;
} buf_t;

static void buf_put(buf_t *b, const void *src, size_t n)
{
    if (b->failed)
        return;
    if (b->len + n > b->cap)
    {
        size_t cap = b->cap ? b->cap : 65536;
        unsigned char *p;

        while (cap < b->len + n)
            cap *= 2;
        p = realloc(b->data, cap);
        if (p == NULL)
        {
            b->failed = 1;
            return;
        }
        b->data = p;
        b->cap = cap;
    }
    memcpy(b->data + b->len, src, n);
    b->len += n;
}

static void buf_byte(buf_t *b, int v)
{
    unsigned char c = (unsigned char) v;
    buf_put(b, &c, 1);
}

static void buf_u16(buf_t *b, int v)
{
    buf_byte(b, v & 0xff);
    buf_byte(b, (v >> 8) & 0xff);
}

// LZW bit packing into 255-byte sub-blocks.

typedef struct
{
    buf_t *out;
    unsigned char block[255];
    int block_len;
    uint32_t bits;
    int nbits;
} bitwriter_t;

static void bw_flush_block(bitwriter_t *bw)
{
    if (bw->block_len > 0)
    {
        buf_byte(bw->out, bw->block_len);
        buf_put(bw->out, bw->block, bw->block_len);
        bw->block_len = 0;
    }
}

static void bw_byte(bitwriter_t *bw, int v)
{
    bw->block[bw->block_len++] = (unsigned char) v;
    if (bw->block_len == 255)
        bw_flush_block(bw);
}

static void bw_code(bitwriter_t *bw, int code, int size)
{
    bw->bits |= (uint32_t) code << bw->nbits;
    bw->nbits += size;
    while (bw->nbits >= 8)
    {
        bw_byte(bw, bw->bits & 0xff);
        bw->bits >>= 8;
        bw->nbits -= 8;
    }
}

static void bw_finish(bitwriter_t *bw)
{
    if (bw->nbits > 0)
        bw_byte(bw, bw->bits & 0xff);
    bw->bits = 0;
    bw->nbits = 0;
    bw_flush_block(bw);
    buf_byte(bw->out, 0);
}

#define HASH_BITS 13
#define HASH_SIZE (1 << HASH_BITS)
#define EMPTY_KEY 0xffffffffu

static uint32_t hash_keys[HASH_SIZE];
static uint16_t hash_codes[HASH_SIZE];

static unsigned hash_slot(uint32_t key)
{
    return (key * 2654435761u) >> (32 - HASH_BITS);
}

// Encode the rectangle (x0, y0, w, h) of src, upscaled by scale.
static void lzw_rect(buf_t *out, const unsigned char *src, int src_w,
                     int x0, int y0, int w, int h, int scale)
{
    const int clear = 256;
    const int eoi = 257;
    bitwriter_t bw;
    int code_size = 9;
    int max_code = eoi;
    int out_w = w * scale;
    int out_h = h * scale;
    long total = (long) out_w * out_h;
    long i;
    int cur;

    memset(&bw, 0, sizeof(bw));
    bw.out = out;

    buf_byte(out, 8);   // LZW minimum code size
    memset(hash_keys, 0xff, sizeof(hash_keys));
    bw_code(&bw, clear, code_size);

    cur = src[y0 * src_w + x0];

    for (i = 1; i < total; i++)
    {
        int ox = (int) (i % out_w);
        int oy = (int) (i / out_w);
        int c = src[(y0 + oy / scale) * src_w + x0 + ox / scale];
        uint32_t key = ((uint32_t) cur << 8) | (uint32_t) c;
        unsigned slot = hash_slot(key);

        while (hash_keys[slot] != EMPTY_KEY && hash_keys[slot] != key)
            slot = (slot + 1) & (HASH_SIZE - 1);

        if (hash_keys[slot] == key)
        {
            cur = hash_codes[slot];
            continue;
        }

        bw_code(&bw, cur, code_size);

        ++max_code;
        hash_keys[slot] = key;
        hash_codes[slot] = (uint16_t) max_code;

        if (max_code >= (1 << code_size))
            code_size++;

        if (max_code == 4095)
        {
            bw_code(&bw, clear, code_size);
            memset(hash_keys, 0xff, sizeof(hash_keys));
            code_size = 9;
            max_code = eoi;
        }

        cur = c;
    }

    bw_code(&bw, cur, code_size);
    bw_code(&bw, eoi, code_size);
    bw_finish(&bw);
}

static int same_frame(const gif_frame_t *a, const gif_frame_t *b, size_t npix)
{
    return memcmp(a->palette, b->palette, 768) == 0
        && memcmp(a->pixels, b->pixels, npix) == 0;
}

static int centis(long tics)
{
    return (int) ((tics * 100 + TICRATE / 2) / TICRATE);
}

size_t gif_encode(const gif_frame_t *frames, int count, int width, int height,
                  int scale, unsigned char **out)
{
    static const unsigned char loop_ext[] = {
        0x21, 0xff, 0x0b,
        'N', 'E', 'T', 'S', 'C', 'A', 'P', 'E', '2', '.', '0',
        0x03, 0x01, 0x00, 0x00, 0x00
    };
    size_t npix = (size_t) width * height;
    const unsigned char *global_pal;
    const gif_frame_t *prev = NULL;
    buf_t b;
    long elapsed = 0;
    int i;

    *out = NULL;
    if (count <= 0)
        return 0;

    memset(&b, 0, sizeof(b));
    global_pal = frames[0].palette;

    buf_put(&b, "GIF89a", 6);
    buf_u16(&b, width * scale);
    buf_u16(&b, height * scale);
    buf_byte(&b, 0xf7);   // global table, 8 bits per channel, 256 entries
    buf_byte(&b, 0);
    buf_byte(&b, 0);
    buf_put(&b, global_pal, 768);
    buf_put(&b, loop_ext, sizeof(loop_ext));

    i = 0;
    while (i < count)
    {
        const gif_frame_t *f = &frames[i];
        long tics = f->tics;
        int x0 = 0, y0 = 0, x1 = width - 1, y1 = height - 1;
        int local_pal;
        int delay;
        int j;

        // Fold identical follow-up frames into this one's delay.
        for (j = i + 1; j < count && same_frame(f, &frames[j], npix); j++)
            tics += frames[j].tics;

        if (prev != NULL && memcmp(prev->palette, f->palette, 768) == 0)
        {
            int x, y;

            x0 = width;
            y0 = height;
            x1 = -1;
            y1 = -1;
            for (y = 0; y < height; y++)
            {
                const unsigned char *pa = prev->pixels + (size_t) y * width;
                const unsigned char *pb = f->pixels + (size_t) y * width;

                if (memcmp(pa, pb, width) == 0)
                    continue;
                if (y < y0) y0 = y;
                y1 = y;
                for (x = 0; x < width; x++)
                {
                    if (pa[x] != pb[x])
                    {
                        if (x < x0) x0 = x;
                        if (x > x1) x1 = x;
                    }
                }
            }
        }

        delay = centis(elapsed + tics) - centis(elapsed);
        if (delay < 2)
            delay = 2;
        elapsed += tics;

        local_pal = memcmp(f->palette, global_pal, 768) != 0;

        // Graphic control: keep the previous frame underneath.
        buf_byte(&b, 0x21);
        buf_byte(&b, 0xf9);
        buf_byte(&b, 4);
        buf_byte(&b, 1 << 2);
        buf_u16(&b, delay);
        buf_byte(&b, 0);
        buf_byte(&b, 0);

        buf_byte(&b, 0x2c);
        buf_u16(&b, x0 * scale);
        buf_u16(&b, y0 * scale);
        buf_u16(&b, (x1 - x0 + 1) * scale);
        buf_u16(&b, (y1 - y0 + 1) * scale);
        buf_byte(&b, local_pal ? 0x87 : 0);
        if (local_pal)
            buf_put(&b, f->palette, 768);

        lzw_rect(&b, f->pixels, width, x0, y0, x1 - x0 + 1, y1 - y0 + 1,
                 scale);

        prev = f;
        i = j;
    }

    buf_byte(&b, 0x3b);

    if (b.failed)
    {
        free(b.data);
        return 0;
    }
    *out = b.data;
    return b.len;
}

/* English text at run time, one copy behind each of the two overlays that need it (compiled twice by tools/subs.py):
 *   HIRO  subtitles for the talk before a fight; the scroll of the story intro
 *   ENDI  subtitles for the talk after a fight, CONTINUE and GAME OVER, report-card lines; the ruins scrolls, victory subtitles
 * data.h (generated) has the font, the text tables and the overlay's addresses. How it works: docs/re/subs.md. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef short s16;
typedef unsigned int u32;
typedef struct { s16 x, y, w, h; } RECT;

#define ROWS 14                     /* rows of a glyph */
#define PITCH 13                    /* rows from line to line */
#define STRIDE 160                  /* canvas: 320 x 256 pixels, 4 bits each: 0 clear, 1 letter, 2 outline */
#define SW 16                       /* a movie frame comes in strips 16 pixels wide */
#define MH 224
#define STRIPS 19
#define ICON 24
#define FIRST 7                     /* first movie frame with text; the ones before it show the bare background */

struct line { u8 bank, group, line, pad; u16 frames, pad2; const char *text; };
struct box { s16 x, y, w; u8 lines, up; };          /* up = 1: a short text sits at the bottom of the box */
struct row { s16 y, x; const char *text; };         /* scroll: one line of text, y from the top of the scroll */
struct face { s16 y; u8 x2, icon; };                /* scroll: a speaker's icon, x / 2 */
/* either a scroll (rows, faces, speed = pixels a frame x 256) or a subtitle from one frame to another */
struct movie { const char *name; const struct row *rows; const struct face *faces; const char *sub; s16 nrows, nfaces, speed, from, to; };

#include "data.h"

/* the game's library, in the EXE */
#define LoadImage   ((void (*)(RECT *, void *))0x80037484)
#define DrawSync    ((int (*)(int))0x8003725C)
#define DrawOTag    ((void (*)(u32 *))0x800377C0)
#define GsDrawOt    ((void (*)(void *))0x80035FDC)
#define SsSepPlay   ((void (*)(s16, s16, char, s16))0x8001F20C)
#define StGetNext   ((int (*)(u32 **, u32 **))0x80025BA8)
#define DecDCTin    ((void (*)(u32 *, int))0x8003A484)
#define VSync       ((int (*)(int))0x8002194C)
#define GPUSTAT    (*(volatile u32 *)0x1F801814)
#define HALF(a)     (*(volatile s16 *)(a))

/* The overlay file is loaded anew each time, so what has a start value goes into it (.data); .bss is never cleared. */
#define DATA __attribute__((section(".data")))
static DATA u16 left = 0, dirty = 0, home = 0;
static DATA const struct movie *movie = 0;
static DATA u16 fetched = 0, shown = 0;
static u8 canvas[256 * STRIDE] __attribute__((aligned(4)));
static u8 plate[STRIPS][SW * 3 * MH] __attribute__((aligned(4)));
static u8 strip[2][SW * 3 * MH] __attribute__((aligned(4)));
static int at, plates, pos, fed, cleared, nface;
static struct { s16 y; const u8 *px; int x; } face[8];

static void clear(int row, int n)
{
    for (; n > 0; n--, row++) {
        u32 *p = (u32 *)(canvas + (row & 255) * STRIDE), *e = p + STRIDE / 4;
        while (p < e) *p++ = 0;
    }
}

/* n characters at x, y with a one-pixel outline, which never covers a letter */
static void text(int x, int y, const char *s, int n)
{
    for (; n > 0; n--, s++) {
        const u16 *g = font[(u8)*s - 32];
        int r;
        for (r = -1; r <= ROWS; r++) {
            u32 a = r > 0 ? g[r - 1] : 0, m = r >= 0 && r < ROWS ? g[r] : 0, b = r < ROWS - 1 ? g[r + 1] : 0;
            u32 fat = a | m | b, bit;
            int px = x - 2;                             /* glyph and outline each start a pixel to the left */
            u8 *row = canvas + ((y + r) & 255) * STRIDE;
            fat = fat << 1 | fat | fat >> 1;            /* glyph bits are 16..1, so the outline is 17..0 */
            for (bit = 1 << 17; bit; bit >>= 1, px++)
                if (fat & bit && px >= 0 && px < 320) {
                    u8 *p = row + (px >> 1);
                    int sh = (px & 1) << 2;
                    if (m & bit) *p = (*p & ~(15 << sh)) | 1 << sh;
                    else if (!(*p >> sh & 15)) *p |= 2 << sh;
                }
        }
        x += width[(u8)*s - 32];
    }
}

/* How many characters of s fit in w pixels, broken at a space, or a word earlier if that word starts a sentence or is "I" or "a";
 * *px = their width. wrap() in tools/subs.py does the same (tests/test_subs.py runs both, so this one is not static). */
int fit(const char *s, int w, int *px)
{
    int n = 0, x = 0, best = 0, bestx = 0, prev = 0, prevx = 0;
    for (; s[n] && s[n] != '\n'; n++) {
        if (s[n] == ' ') prev = best, prevx = bestx, best = n, bestx = x;
        x += width[(u8)s[n] - 32];
        if (x > w && best) {
            if (prev && (s[prev - 1] == '.' || s[prev - 1] == '!' || s[prev - 1] == '?' || best - prev == 2)) best = prev, bestx = prevx;
            *px = bestx;
            return best;
        }
    }
    *px = x;
    return n;
}

static int count(const char *s, int w)
{
    int lines = 0, px;
    for (; *s; lines++) {
        s += fit(s, w, &px);
        if (*s) s++;
    }
    return lines;
}

/* The narrowest width that needs no more lines than w: lines of about the same length, no lone word in the last one.
 * narrow() in tools/subs.py does the same (tested like fit). */
int narrow(const char *s, int w)
{
    int lines = count(s, w);
    while (w > 8 && count(s, w - 4) == lines) w -= 4;
    return w;
}

/* A text into the canvas from row 0, wrapped and centred in the box; returns its lines */
static int block(const char *s, const struct box *b)
{
    int lines = 0, w = narrow(s, b->w);
    clear(0, b->lines * PITCH + 4);
    while (*s && lines < b->lines) {
        int px, n = fit(s, w, &px);
        text(2 + (b->w - px) / 2, 1 + lines * PITCH, s, n);
        s += n;
        if (*s) s++;
        lines++;
    }
    return lines;
}

/* ---- voice subtitles */

static u32 prim[2][6];
static int top;

void voice(s16 id, s16 seq, char mode, s16 count)
{
    const struct line *l;
    for (l = lines; l->text; l++)
        if (l->line == seq && l->bank == HALF(BANK) && l->group == HALF(GROUP)) {
            const struct box *b;
            int n, y, h, w;
            home = HALF(STATE) & 0x7FFF;
            b = &boxes[BOX(home, l)];
            n = block(l->text, b);
            y = b->y + (b->up ? (b->lines - n) * PITCH : 0) - 1;
            h = n * PITCH + 3;
            w = b->w + 4;
            top = y;
            prim[0][2] = prim[1][2] = 0x65000000;
            prim[0][4] = prim[1][4] = (TEXY & 255) << 8 | (CLUTY << 6 | TEXX >> 4) << 16;
            prim[0][3] = b->x - 2;
            prim[1][3] = b->x - 2 + 256;
            prim[0][5] = (w > 256 ? 256 : w) | h << 16;
            prim[1][5] = (w > 256 ? w - 256 : 0) | h << 16;
            left = l->frames;
            dirty = h;
        }
    SsSepPlay(id, seq, mode, count);
}

/* Once a frame, after the game's own picture. The time only runs while the picture is drawn, so a line that starts in
 * a fade (Tuxedo Mask before CONTINUE) is still there when the screen comes up. */
void draw(void *ot)
{
    static DATA u16 clut[16] = { 0, 0xFFFF, 0x8000 };
    static DATA int last = 0;
    int now = VSync(-1), gone = now - last, y;
    GsDrawOt(ot);
    last = now;
    if (!left) return;
    if (gone > 4) gone = 4;             /* a pause in drawing */
    left = left > gone ? left - gone : 0;
    if ((HALF(STATE) & 0x7FFF) != home) { left = 0; return; }
    /* libgs adds the buffer's offset to each packet, not to the drawing environment: 0 or 240 lines */
    y = top + HALF(0x80058CD8 + 2 * HALF(0x8005E390));
    prim[0][3] = (prim[0][3] & 0xFFFF) | y << 16;
    prim[1][3] = (prim[1][3] & 0xFFFF) | y << 16;
    if (dirty) {
        static RECT r;
        u32 mode = 0xE1000000 | (GPUSTAT & 0x600) | (TEXY >> 8 & 1) << 4;
        r.x = TEXX; r.y = CLUTY; r.w = 16; r.h = 1;
        LoadImage(&r, clut);
        DrawSync(0);
        r.y = TEXY; r.w = STRIDE / 2; r.h = dirty;
        LoadImage(&r, canvas);
        DrawSync(0);
        prim[0][0] = 5 << 24 | ((u32)prim[1] & 0xFFFFFF);
        prim[0][1] = mode | TEXX >> 6;
        prim[1][0] = 5 << 24 | 0xFFFFFF;
        prim[1][1] = mode | ((TEXX >> 6) + 1);
        dirty = 0;
    }
    DrawOTag(prim[0]);
}

/* ---- movies: 24-bit frames, decoded strip by strip into RAM and sent to VRAM from there */

/* strNext's StGetNext: notes the number of the frame it got */
int mv_next(u32 **addr, u32 **head)
{
    int r = StGetNext(addr, head);
    if (!r) fetched = (*head)[2];
    return r;
}

/* The scroll moves with the movie's frame number, so it keeps time with the music even if a frame is dropped. */
static void scroll(void)
{
    int k;
    pos = shown > FIRST ? (shown - FIRST) * movie->speed >> 8 : 0;
    for (; cleared < pos + 24; cleared++) clear(cleared, 1);
    for (; fed < movie->nrows && movie->rows[fed].y < pos + 8; fed++) {
        const struct row *r = &movie->rows[fed];
        int n = 0;
        while (r->text[n]) n++;
        text(r->x, r->y, r->text, n);
    }
    for (nface = k = 0; k < movie->nfaces; k++) {
        const struct face *f = &movie->faces[k];
        int y = f->y + MH - pos;
        if (y > -ICON && y < MH && nface < 8) {
            face[nface].y = y;
            face[nface].x = f->x2 * 2;
            face[nface++].px = icons[f->icon];
        }
    }
}

/* before a frame goes to the decoder; no strip is on its way then */
void mv_in(u32 *buf, int mode)
{
    shown = fetched;
    at = 0;
    if (movie && movie->rows) scroll();
    DecDCTin(buf, mode);
}

/* one canvas row over 16 pixels */
static void over(u8 *d, const u32 *c)
{
    int k;
    for (k = 0; k < 2; k++, d += 24) {
        u32 v = c[k];
        u8 *p = d;
        for (; v; v >>= 4, p += 3)
            if (v & 15) p[0] = p[1] = p[2] = v & 1 ? 255 : 0;
    }
}

/* the decoder's callback: a strip is ready (interrupt) */
void mv_strip(RECT *r, u32 *buf)
{
    int i = at++, y, k;
    if (movie && i < STRIPS && r->h == MH) {
        if (!movie->rows) {
            if (shown >= movie->from && shown < movie->to)
                for (y = 0; y < boxes[MOVIE].lines * PITCH + 2; y++)
                    over((u8 *)buf + (boxes[MOVIE].y + y) * SW * 3, (u32 *)(canvas + y * STRIDE + i * 8));
        } else if (shown < FIRST) {
            u32 *d = (u32 *)plate[i], *e = d + SW * 3 * MH / 4, *s = buf;
            while (d < e) *d++ = *s++;
            plates |= 1 << i;
        } else if (plates == (1 << STRIPS) - 1) {
            u32 *d = (u32 *)strip[i & 1], *s = (u32 *)plate[i], *e = s + SW * 3 * MH / 4;
            for (; s < e; s += 4, d += 4) {
                u32 a = s[0], b = s[1], c = s[2], f = s[3];
                d[0] = a; d[1] = b; d[2] = c; d[3] = f;
            }
            for (y = pos < MH ? MH - pos : 0; y < MH; y++)
                over(strip[i & 1] + y * SW * 3, (u32 *)(canvas + ((y - MH + pos) & 255) * STRIDE + i * 8));
            for (k = 0; k < nface; k++) {
                int x0 = face[k].x - i * SW, a = x0 < 0 ? 0 : x0, b = x0 + ICON > SW ? SW : x0 + ICON, x;
                for (y = face[k].y < 0 ? 0 : face[k].y; a < b && y < MH && y < face[k].y + ICON; y++) {
                    u8 *q = strip[i & 1] + (y * SW + a) * 3;
                    const u8 *p = face[k].px + ((y - face[k].y) * ICON + a - x0) * 3;
                    for (x = (b - a) * 3; x; x--) *q++ = *p++;
                }
            }
            buf = (u32 *)strip[i & 1];
        }
    }
    LoadImage(r, buf);
}

void mv_play(const char *name)
{
    const struct movie *m;
    for (m = movies; m->name; m++)
        if (m->name == name) movie = m;
    fetched = shown = plates = fed = 0;
    cleared = 256;
    clear(0, 256);
    if (movie && movie->sub) block(movie->sub, &boxes[MOVIE]);
    MOVIE_MAIN(name);
    movie = 0;
}

#ifdef ENDI
/* A report-card line, instead of draw_line(string, x, y): 256x16 pixels of 16 bits for the texture at x, y.
 * All 16 rows, the last one empty: the card shows them all, and after a fight VRAM is full of the fight's graphics. */
void card_line(const char *s, int x, int y)
{
    static u16 px[256 * 16];
    static RECT r;
    int n = 0, i;
    while (s[n]) n++;
    clear(0, 16);
    text(1, 0, s, n);
    for (i = 0; i < 256 * 16; i++) {
        int c = canvas[(i >> 8) * STRIDE + ((i & 255) >> 1)] >> ((i & 1) << 2) & 15;
        px[i] = c == 1 ? 0xFFFF : c ? 0x8000 : 0;
    }
    r.x = x; r.y = y; r.w = 256; r.h = 16;
    LoadImage(&r, px);
    DrawSync(0);
}
#endif

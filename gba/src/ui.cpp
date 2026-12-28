#include "ui.h"
#include "bn_sprite_tiles_ptr.h"
#include "bn_sprite_tiles_item.h"
#include "bn_sprite_palette_ptr.h"
#include "bn_sprite_shape_size.h"
#include "bn_tile.h"
#include "bn_span.h"
#include "bn_optional.h"

namespace ui
{
namespace
{
// Columns of the 5 x 7 cockpit typeface, low bit at the top.
// clang-format off
constexpr unsigned char letters[][5] = {
    {},{95},{3,0,3},{20,127,20,127,20},{36,42,127,42,18},{35,19,8,100,98},{54,73,85,34,80},{3},
    {62,65},{65,62},{20,8,62,8,20},{8,8,62,8,8},{128,96},{8,8,8,8},{96,96},{96,16,8,4,3},
    {62,81,73,69,62},{0,66,127,64},{98,81,73,73,70},{34,65,73,73,54},{24,20,18,127,16},
    {39,69,69,69,57},{62,73,73,73,50},{1,113,9,5,3},{54,73,73,73,54},{38,73,73,73,62},
    {54,54},{128,102},{8,20,34,65},{20,20,20,20,20},{65,34,20,8},{2,1,89,9,6},{62,65,93,85,94},
    {126,9,9,9,126},{127,73,73,73,54},{62,65,65,65,34},{127,65,65,65,62},{127,73,73,73,65},
    {127,9,9,9,1},{62,65,73,73,122},{127,8,8,8,127},{65,127,65},{32,64,64,64,63},
    {127,8,20,34,65},{127,64,64,64,64},{127,2,12,2,127},{127,4,8,16,127},{62,65,65,65,62},
    {127,9,9,9,6},{62,65,81,33,94},{127,9,25,41,70},{38,73,73,73,50},{1,1,127,1,1},
    {63,64,64,64,63},{31,32,64,32,31},{63,64,56,64,63},{99,20,8,20,99},{3,4,120,4,3},{97,81,73,69,67},
    {127,65,65},{3,4,8,16,96},{65,65,127},{4,2,1,2,4},{64,64,64,64,64},{1,2},
    {32,84,84,120},{127,68,68,56},{56,68,68,68},{56,68,68,127},{56,84,84,88},{8,126,9,1},
    {24,164,164,124},{127,4,4,120},{125},{128,128,125},{127,16,40,68},{63,64},{124,4,120,4,120},
    {124,4,4,120},{56,68,68,56},{252,36,36,24},{24,36,36,252},{124,8,4,4},{72,84,84,36},
    {4,63,68,64},{60,64,64,124},{28,32,64,32,28},{60,64,48,64,60},{68,40,16,40,68},
    {28,160,160,124},{100,84,76,68},{8,54,65},{127},{65,54,8},{6,9,9,6}  // DOS degree sign in the unused tilde slot
};
// clang-format on
static_assert(sizeof(letters) == 95 * 5);
constexpr int advance(int c)
{
    if(c == 32)
        return 4;
    if(c >= '0' && c <= '9')
        return 6;
    int n = 5;
    while(n > 1 && !letters[c - 32][n - 1])
        --n;
    return n + 1;
}

// Keep the room, DOS picture and its palette untouched. Each 32 x 16
// rectangle that actually contains UI becomes one foreground OBJ.
struct Block
{
    bn::tile tiles[8];
};
BN_DATA_EWRAM_BSS Block pixels[80];
BN_DATA_EWRAM_BSS Block strip[8];
unsigned char rows[10];
unsigned char slot[80];
bool editing, reusing;

inline uint32_t& word(int x, int y)
{
    return pixels[(y >> 4) * 8 + (x >> 5)].tiles[((y & 8) >> 1) + ((x & 31) >> 3)].data[y & 7];
}

// Each bit mask writes up to eight adjacent 4 bpp pixels at once.
BN_CODE_IWRAM void stripe(int x, int y, int w, int h, unsigned pattern)
{
    for(int base = x & ~7; base < x + w; base += 8)
    {
        unsigned mask = 0xffffffffu;
        if(base < x)
            mask <<= 4 * (x - base);
        if(base + 8 > x + w)
            mask &= 0xffffffffu >> (4 * (base + 8 - x - w));
        int bit = 1 << (base >> 5);
        for(int j = y; j < y + h;)
        {
            rows[j >> 4] |= bit;
            auto dst = &word(base, j);
            int count = 8 - (j & 7);
            if(y + h - j < count)
                count = y + h - j;
            j += count;
            while(count--)
            {
                *dst = (*dst & ~mask) | (pattern & mask);
                ++dst;
            }
        }
    }
}

struct Glyph
{
    unsigned line[8] = {};
    int step = 0;
};
struct Typeface
{
    Glyph glyph[95];
    constexpr explicit Typeface(bool bold)
    {
        for(int i = 0; i < 95; ++i)
        {
            glyph[i].step = advance(32 + i) + bold;
            for(int x = 0; x < 5; ++x)
                for(int y = 0; y < 8; ++y)
                    if(letters[i][x] & (1 << y))
                        glyph[i].line[y] |= (bold ? 0x11u : 1u) << (x * 4);
        }
    }
};
constexpr Typeface type[] = {Typeface(false), Typeface(true)};

// Long paragraphs use the same glyphs in Butano's packed 32 x 8
// text sprites. This saves OBJ tiles alongside dense reef vegetation.
struct BodyTiles
{
    bn::tile tiles[94] = {};
    int8_t widths[95] = {4};
    constexpr BodyTiles()
    {
        for(int i = 1; i < 95; ++i)
        {
            widths[i] = int8_t(type[0].glyph[i].step);
            for(int y = 0; y < 8; ++y)
                tiles[i - 1].data[y] = type[0].glyph[i].line[y] * white;
        }
    }
};
constexpr BodyTiles body;
constexpr bn::sprite_item
    text_item(bn::sprite_shape_size(8, 8),
              bn::sprite_tiles_item(body.tiles, bn::bpp_mode::BPP_4, bn::compression_type::NONE, 94), palette);

BN_CODE_IWRAM void glyph(int x, int y, const Glyph& g, int color)
{
    int shift = (x & 7) * 4;
    bool second = (x & 7) + g.step > 9;
    for(int j = 0; j < 8; ++j)
    {
        unsigned pixels_on = g.line[j];
        if(!pixels_on)
            continue;
        auto& left = word(x, y + j);
        rows[(y + j) >> 4] |= 1 << (x >> 5);
        unsigned bits = pixels_on << shift;
        left = (left & ~(bits * 15)) | bits * color;
        if(second)
        {
            int nx = (x & ~7) + 8;
            rows[(y + j) >> 4] |= 1 << (nx >> 5);
            auto& right = word(nx, y + j);
            bits = pixels_on >> (32 - shift);
            right = (right & ~(bits * 15)) | bits * color;
        }
    }
}
}

constinit const bn::sprite_font body_font(text_item, bn::utf8_characters_map_ref(), body.widths);

void begin(bool reuse)
{
    reusing = reuse;
    __builtin_memset(rows, 0, sizeof(rows));
    __builtin_memset(pixels, 0, sizeof(pixels));
    if(!reuse)
        __builtin_memset(slot, 255, sizeof(slot));
    editing = false;
}

// A full tank and 21 shots are the common case at a launch. Keep the
// painted strip in work RAM so loading a busy room can share this frame.
void save_strip()
{
    __builtin_memcpy(strip, pixels + 72, sizeof(strip));
}

void begin_strip()
{
    __builtin_memcpy(pixels + 72, strip, sizeof(strip));
    __builtin_memset(rows, 0, sizeof(rows));
    rows[9] = 255;
    reusing = false;
    editing = false;
}

// In-place edits only touch the sprites covering the changed fields.
void begin_edit()
{
    __builtin_memset(rows, 0, sizeof(rows));
    editing = true;
    reusing = false;
}

void finish(Labels& labels, bool transient)
{
    if(reusing)
    {
        // Compact the old list in place. A retained block still refers to
        // exactly the same canvas address and needs just a VBlank reload.
        unsigned char keep[80];
        __builtin_memset(keep, 255, sizeof(keep));
        for(int i = 0; i < 80; ++i)
            if(slot[i] != 255)
            {
                if(rows[i / 8] & (1 << (i % 8)))
                    keep[slot[i]] = i;
                else
                    slot[i] = 255;
            }
        int used = 0;
        for(int i = 0; i < labels.size(); ++i)
            if(keep[i] != 255)
            {
                labels[i].swap(labels[used]);
                slot[keep[i]] = used++;
            }
        while(labels.size() > used)
            labels.pop_back();
    }
    auto pal = palette.create_palette();
    for(int row = 0; row < 10; ++row)
        for(int col = 0; col < 8; ++col)
        {
            if(!(rows[row] & (1 << col)))
                continue;
            if(editing || (reusing && slot[row * 8 + col] != 255))
            {
                BN_ASSERT(slot[row * 8 + col] < labels.size());
                auto tiles = labels[slot[row * 8 + col]].tiles();
                tiles.reload_tiles_ref();
                continue;
            }
            slot[row * 8 + col] = labels.size();
            // Reuse the same tile references when the cursor moves. Their
            // previous graphics remain visible until the VBlank transfer.
            bn::sprite_tiles_item item(pixels[row * 8 + col].tiles, bn::bpp_mode::BPP_4);
            auto tiles = transient ? bn::sprite_tiles_ptr::allocate(8, bn::bpp_mode::BPP_4)
                                   : bn::sprite_tiles_ptr::create(item);
            if(transient)
                __builtin_memcpy(tiles.vram()->data(), pixels[row * 8 + col].tiles, sizeof(Block));
            else
                tiles.reload_tiles_ref();
            auto spr = bn::sprite_ptr::create(32 * col - 104, 16 * row - 72, bn::sprite_shape_size(32, 16),
                                              bn::move(tiles), pal);
            spr.set_bg_priority(0);
            spr.set_z_order(-5);
            labels.push_back(bn::move(spr));
        }
}

void box(int x, int y, int w, int h, int c)
{
    BN_ASSERT(x >= 0 && y >= 0 && x + w <= 240 && y + h <= 160);
    stripe(x, y, w, h, c * 0x11111111u);
}

void frame(int x, int y, int w, int h, int light, int dark, int fill)
{
    box(x, y, w, 1, light);
    box(x, y + 1, 1, h - 2, light);
    box(x + 1, y + 1, w - 2, h - 2, fill);
    box(x + w - 1, y, 1, h, dark);
    box(x, y + h - 1, w - 1, 1, dark);
}

void arrow(int x, int y, int dir, int color)
{
    for(int i = 0; i < 4; ++i)
        if(dir == 0 || dir == 1)
            box(x + (dir == 1 ? i - 2 : 2 - i), y + i - 3, 1, 7 - 2 * i, color);
        else
            box(x + i - 3, y + (dir == 3 ? i - 2 : 2 - i), 7 - 2 * i, 1, color);
}

int width(bn::string_view str, int zoom, bool bold)
{
    int w = 0;
    for(unsigned char c : str)
        w += type[bold].glyph[c - 32].step;
    return w ? (w - 1) * zoom : 0;
}

void print(int x, int y, bn::string_view str, int color, int zoom, bool bold)
{
    for(unsigned char c : str)
    {
        BN_ASSERT(c >= 32 && c < 127);
        const Glyph& g = type[bold].glyph[c - 32];
        BN_ASSERT(x >= 0 && y >= 0 && x + g.step * zoom - zoom <= 240 && y + 8 * zoom <= 160);
        if(zoom == 1)
            glyph(x, y, g, color);
        else
            for(int i = 0; i < 5; ++i)
            {
                unsigned bits = letters[c - 32][i];
                for(int j = y; bits; bits >>= 1, j += zoom)
                    if(bits & 1)
                        box(x + i * zoom, j, zoom * (1 + bold), zoom, color);
            }
        x += g.step * zoom;
    }
}

void center(int x, int y, bn::string_view str, int color, int zoom, bool bold)
{
    print(x - width(str, zoom, bold) / 2, y, str, color, zoom, bold);
}

int wrap(int x, int y, int w, bn::string_view str, int color)
{
    while(!str.empty())
    {
        int n = 0, space = 0, used = -1;
        while(n < str.size() && used + advance(str[n]) <= w)
        {
            if(str[n] == ' ')
                space = n;
            used += advance(str[n++]);
        }
        BN_ASSERT(n > 0);
        if(n < str.size() && str[n] != ' ' && space)
            n = space;
        auto line = str.substr(0, n);
        print(x, y, line, color);
        y += 10;
        while(n < str.size() && str[n] == ' ')
            ++n;
        str = str.substr(n);
    }
    return y;
}

void cap(int x, int y, bn::string_view key, int color)
{
    int w = width(key) + 6;
    box(x + 1, y, w - 2, 11, color);
    box(x, y + 1, w, 9, color);
    box(x + 1, y + 10, w - 2, 1, edge);
    print(x + 3, y + 2, key, ink);
}

void action(int x, int y, bn::string_view key, bn::string_view label, int color)
{
    cap(x, y, key, color);
    print(x + width(key) + 10, y + 2, label, white);
}

// The same four cells show the price of a missed answer and a hull hit.
void oxygen_gauge(int x, int y, int remaining)
{
    int bar = remaining <= 1 ? coral : remaining == 2 ? gold : green;
    print(x, y + 1, "O", ice, 1, true);
    print(x + 8, y + 2, "2", ice);
    for(int i = 0; i < 4; ++i)
    {
        int left = x + 17 + 6 * i;
        box(left, y, 5, 9, i < remaining ? bar : blue);
        box(left, y, 5, 1, i < remaining ? white : edge);
    }
}

void heading(bn::string_view text)
{
    center(120, 12, text, cyan, 1, true);
}
}

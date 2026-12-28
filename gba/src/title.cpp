#include "ui.h"
#include "bn_sprite_palette_ptr.h"

namespace ui
{
namespace
{
// Original italic lettering for the handheld title. Each row of a
// letter is a 16-bit mask, starting at its left edge.
struct Letter
{
    int advance;
    uint16_t rows[16];
};

constexpr Letter advance[] = {
    {17, {0x03c0, 0x07e0, 0x07e0, 0x0ff0, 0x0ff0, 0x1e78, 0x1e78, 0x3c3c,
          0x3c3c, 0x7ffe, 0x7ffe, 0x7ffe, 0xf00f, 0xf00f, 0xf00f, 0xf00f}},
    {15, {0x003c, 0x003c, 0x003c, 0x003c, 0x1fbc, 0x7ffc, 0xfffc, 0xf07c,
          0xf03c, 0xf03c, 0xf03c, 0xf03c, 0xf07c, 0xfffc, 0x7ffc, 0x1fbc}},
    {15, {0, 0, 0, 0, 0xf03c, 0xf03c, 0xf03c, 0x7878,
          0x7878, 0x7878, 0x3cf0, 0x3cf0, 0x3cf0, 0x1fe0, 0x1fe0, 0x0fc0}},
    {15, {0, 0, 0, 0, 0x3fe0, 0x7ff8, 0x7ffc, 0x003c,
          0x3ffc, 0x7ffc, 0xf03c, 0xf03c, 0xf07c, 0xfffc, 0x7ffc, 0x3fbc}},
    {15, {0, 0, 0, 0, 0xf7e0, 0xfff8, 0xfffc, 0xf83c,
          0xf03c, 0xf03c, 0xf03c, 0xf03c, 0xf03c, 0xf03c, 0xf03c, 0xf03c}},
    {14, {0, 0, 0, 0, 0x1ff0, 0x7ff8, 0xfff8, 0xf000,
          0xf000, 0xf000, 0xf000, 0xf000, 0xf000, 0xfff8, 0x7ff8, 0x1ff0}},
    {14, {0, 0, 0, 0, 0x1fe0, 0x7ff8, 0xfffc, 0xf03c,
          0xfffc, 0xfffc, 0xf000, 0xf000, 0xf000, 0xfff8, 0x7ff8, 0x1ff0}},
};

// The title uses its own palette so the gold bevel never changes the
// instrument colors or the 8-bit ocean background.
constexpr bn::color title_colors[16] = {
    {}, {0, 0, 4}, {1, 3, 11}, {13, 4, 3}, {24, 8, 1}, {31, 13, 1}, {31, 17, 1}, {31, 22, 1},
    {31, 26, 2}, {31, 29, 9}, {31, 31, 21}, {31, 31, 30}, {0, 0, 0}, {9, 26, 31}, {31, 31, 31}, {31, 27, 6}};
constexpr bn::sprite_palette_item title_palette(title_colors, bn::bpp_mode::BPP_4);

struct Wordmark
{
    static constexpr int width = 142, height = 32;
    uint8_t pixel[height][width] = {};

    constexpr void paint(int x, int y, uint8_t color)
    {
        // Keep the face above its edge and a two-pixel cast shadow.
        for(int dy = -1; dy <= 3; ++dy)
            for(int dx = -1; dx <= 1; ++dx)
            {
                auto& p = pixel[y+dy][x+dx];
                if(p < 3)
                    p = dy > 1 ? 1 : 2;
            }
        pixel[y][x] = color;
    }

    constexpr Wordmark()
    {
        constexpr uint8_t shades[16] = {11,10,9,9,9,9,8,8,7,6,5,6,6,7,8,9};
        int left = 24;
        for(const Letter& letter : advance)
        {
            for(int y = 0; y < 16; ++y)
                for(int x = 0; x < 16; ++x)
                    if(letter.rows[y] & (0x8000 >> x))
                    {
                        int u = left + x + (15-y)/3;
                        auto color = shades[y];
                        if(!y || !(letter.rows[y-1] & (0x8000 >> x)))
                            color = 11;
                        else if(y == 15 || !(letter.rows[y+1] & (0x8000 >> x)))
                            color = 5;
                        paint(u, 8 + y - u/21, color);
                    }
            left += letter.advance;
        }
        for(int x = 3; x < 132; ++x)
        {
            int top = 26 - x/21;
            paint(x, top, 9);
            if(x > 27 && x < 121)
                paint(x, top+1, 6);
        }
    }
};
constexpr Wordmark wordmark;
}

void title(Labels& labels)
{
    begin();
    for(int y = 0; y < Wordmark::height; ++y)
        for(int x = 0; x < Wordmark::width; )
        {
            int start = x;
            int color = wordmark.pixel[y][x++];
            while(x < Wordmark::width && wordmark.pixel[y][x] == color)
                ++x;
            if(color)
                box(92+start, 99+y, x-start, 1, color);
        }
    center(121, 143, "PRESS START", black, 1, true);
    center(120, 142, "PRESS START", white, 1, true);
    finish(labels);
    auto pal = title_palette.create_palette();
    for(auto& sprite : labels)
        sprite.set_palette(pal);
}
}

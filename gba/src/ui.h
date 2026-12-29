#ifndef REEF_UI_H
#define REEF_UI_H

#include "bn_sprite_ptr.h"
#include "bn_sprite_font.h"
#include "bn_sprite_palette_item.h"
#include "bn_string_view.h"
#include "bn_vector.h"

namespace ui
{
using Labels = bn::vector<bn::sprite_ptr, 80>;
enum Color
{
    clear,
    ink,
    navy,
    marine,
    blue,
    edge,
    cyan,
    ice,
    violet,
    rim,
    lilac,
    coral,
    black,
    green,
    white,
    gold
};
inline constexpr bn::color colors[16] = {
    {0, 0, 0},  {0, 1, 3},    {0, 2, 9},    {1, 5, 13},  {2, 8, 18}, {4, 15, 23},  {10, 30, 31}, {18, 24, 28},
    {22, 10, 31}, {14, 17, 19}, {27, 20, 31}, {31, 12, 9}, {0, 0, 0},  {11, 30, 16}, {31, 31, 31}, {31, 26, 6}};
inline constexpr bn::sprite_palette_item palette(colors, bn::bpp_mode::BPP_4);

extern const bn::sprite_font body_font;
// The UI screens and dive HUD share one transient canvas.
// Edits must stay within blocks drawn by the most recent full pass.
// Keep matching canvas sprites only when the preceding labels all belong to this canvas.
void begin(bool reuse = false);
void save_strip();
void begin_strip();
void begin_edit();
void finish(Labels& labels, bool transient = false);
void box(int x, int y, int w, int h, int color);
void frame(int x, int y, int w, int h, int light, int dark, int fill);
void arrow(int x, int y, int dir, int color);
// A steady gold triangle marks pages waiting for acknowledgment.
inline void continue_marker(int x = 214, int y = 132)
{
    box(x - 2, y - 4, 1, 9, gold);
    arrow(x + 1, y, 1, gold);
}
int width(bn::string_view str, int zoom = 1, bool bold = false);
void print(int x, int y, bn::string_view str, int color, int zoom = 1, bool bold = false);
void center(int x, int y, bn::string_view str, int color, int zoom = 1, bool bold = false);
int wrap(int x, int y, int w, bn::string_view str, int color);
void cap(int x, int y, bn::string_view key, int color = ice);
void action(int x, int y, bn::string_view key, bn::string_view label, int color = ice);
void heading(bn::string_view title);
void oxygen_gauge(int x, int y, int remaining);
void title(Labels& labels);
}
#endif

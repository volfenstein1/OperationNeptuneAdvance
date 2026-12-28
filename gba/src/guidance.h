#ifndef REEF_GUIDANCE_H
#define REEF_GUIDANCE_H

#include "../generated/explanations.h"
#include "ui.h"

namespace reef::guides
{
// All wrapping is checked against the cockpit font at build time. The
// tightest page has four lines of explanation and four equations.
inline void draw(int page, bool hint)
{
    const auto* data = pages + page;
    int intro = *data >> 4, count = *data++ & 15;
    bool columns = hint && count-intro == 4;
    for(int i = intro; columns && i < count; ++i)
        columns = ui::width(lines[data[i]], 1, true) <= 96;
    int rows = columns ? count-2 : count;
    int step = rows <= 5 ? 12 : rows == 6 ? 11 : rows == 7 ? 10 : 9;
    int y = rows < 6 ? 54 : 50;
    for(int i = 0; i < intro; ++i)
    {
        ui::print(17, y, lines[data[i]], ui::white);
        y += step;
    }
    if(rows <= 6)
        y += 5;
    for(int i = intro; i < count; ++i)
    {
        auto line = lines[data[i]];
        bool last = i == count-1;
        if(columns)
        {
            ui::center((i-intro)%2 ? 172 : 68, y, line, ui::gold, 1, true);
            if((i-intro)%2)
                y += step;
        }
        else
        {
            ui::center(120, y, line, hint || last ? ui::gold : ui::ice, 1,
                       (hint || last) && ui::width(line, 1, true) <= 206);
            y += step;
        }
    }
}
}

#endif

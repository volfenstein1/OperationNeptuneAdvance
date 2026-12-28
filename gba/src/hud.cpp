#include "hud.h"
#include "progress.h"
#include "bn_string.h"

namespace reef
{
namespace
{
using namespace ui;
constexpr int top = 144;

void tank(int x)
{
    box(x + 2, top + 2, 3, 1, ice);
    box(x + 3, top + 3, 1, 1, ice);
    box(x + 1, top + 4, 5, 10, edge);
    box(x, top + 5, 7, 8, edge);
    box(x + 1, top + 5, 4, 8, cyan);
    box(x + 1, top + 5, 1, 7, white);
    box(x + 1, top + 8, 5, 2, marine);
}

void parcel(int x)
{
    frame(x, top + 4, 11, 9, gold, gold, ink);
    box(x + 1, top + 5, 9, 2, gold);
    box(x + 4, top + 5, 3, 2, ice);
    box(x + 5, top + 5, 1, 3, ink);
    box(x + 2, top + 10, 3, 1, gold);
}

void pointer(int x, int dir)
{
    if(dir < 0)
    {
        // Target is in this room.
        for(int i : {-5, 3})
            for(int j : {-5, 3})
            {
                box(x + i, top + 8 + (j < 0 ? -5 : 5), 3, 1, gold);
                box(x + (i < 0 ? -5 : 5), top + 8 + j, 1, 3, gold);
            }
        box(x - 1, top + 7, 3, 3, gold);
        return;
    }
    if(dir < 2)
        box(dir == west ? x - 1 : x - 5, top + 7, 7, 3, cyan);
    else
        box(x - 1, dir == north ? top + 7 : top + 3, 3, 7, cyan);
    for(int j = 0; j < 5; ++j)
    {
        int offset = dir == west || dir == north ? j - 5 : 5 - j;
        if(dir < 2)
            box(x + offset, top + 8 - j, 1, 1 + 2 * j, cyan);
        else
            box(x - j, top + 8 + offset, 1 + 2 * j, 1, cyan);
    }
}

void location(const Mission& m, bool alert)
{
    if(alert)
    {
        cap(4, top + 3, "B", gold);
        print(20, top + 5, "MSG", gold, 1, true);
        return;
    }
    const char sector[] = {"SFLWHX"[m.sector() / 3], m.finale() ? char(0) : char('1' + m.sector() % 3), 0};
    box(4, top + 3, 18, 11, cyan);
    center(13, top + 5, sector, ink, 1, true);
    bn::string<4> room = "R";
    if(m.number() + 1 < 10)
        room += "0";
    room += bn::to_string<2>(m.number() + 1);
    center(36, top + 5, room, white, 1, true);
}

void air_supply(const Mission& m)
{
    oxygen_gauge(55, top + 4, m.oxygen);
    tank(101);
    print(111, top + 5, bn::to_string<1>(m.reserves), white, 1, true);
}

void ammunition(const Mission& m)
{
    if(m.finale() && !expert)
    {
        center(149, top + 5, m.recorded ? "X SAFE" : "FIND X", m.recorded ? green : gold, 1, true);
        return;
    }
    print(128, top + 5, "INK", lilac, 1, true);
    for(int n = 0; n < 21; ++n)
        box(150 + 2 * (n / 3), top + 11 - 3 * (n % 3), 1, 2, n < m.ink ? violet : blue);
    center(173, top + 5, bn::to_string<2>(m.ink), m.ink <= 3 ? coral : white, 1, true);
}

void route(const Mission& m)
{
    int dir = m.heading();
    if(m.finale())
    {
        if(expert && m.room == final_room())
            center(211, top + 5, "BEAM", cyan, 1, true);
        else
        {
            center(201, top + 5, m.recorded ? "OUT" : dir < 0 ? "HERE" : "GO", gold, 1, true);
            pointer(230, dir);
        }
        return;
    }
    if(m.full())
    {
        center(202, top + 5, "DOCK", green, 1, true);
        pointer(231, dir);
        return;
    }
    int count = m.current().count;
    bn::string<6> progress = bn::to_string<2>(__builtin_popcount(unsigned(m.collected)));
    progress += "/";
    progress += bn::to_string<2>(count);
    parcel(187);
    center(212, top + 5, progress, white);
    pointer(232, dir);
}
} // namespace

void Hud::prepare()
{
    ui::begin();
    box(0, top, 240, 16, navy);
    box(0, top, 240, 1, edge);
    box(0, top + 1, 240, 1, blue);
    box(0, top + 15, 240, 1, ui::ink);
    for(int x : {50, 122, 183})
    {
        box(x, top + 3, 1, 11, edge);
        box(x + 1, top + 3, 1, 11, ui::ink);
    }
    Mission launch;
    air_supply(launch);
    ammunition(launch);
    ui::save_strip();
}

bool Hud::paint(const Mission& dive, bool alert, bool fresh)
{
    bool moved = fresh || room != dive.room;
    bool position_changed = moved || message != alert;
    bool air_changed =
        fresh ? dive.oxygen != 4 || dive.reserves != 2 : oxygen != dive.oxygen || reserves != dive.reserves;
    bool objective_changed = dive.finale() && recovered != dive.recorded;
    bool shots_changed = fresh ? dive.ink != 21 || (dive.finale() && !expert) : ink != dive.ink || objective_changed;
    bool route_changed = moved || cargo != dive.collected || objective_changed;
    if(!position_changed && !air_changed && !shots_changed && !route_changed)
        return false;

    if(fresh)
        ui::begin_strip();
    else
        ui::begin_edit();
    if(position_changed)
    {
        if(!fresh)
            box(0, top + 2, 50, 13, navy);
        location(dive, alert);
    }
    if(air_changed)
    {
        box(52, top + 2, 70, 13, navy);
        air_supply(dive);
    }
    if(shots_changed)
    {
        box(124, top + 2, 59, 13, navy);
        ammunition(dive);
    }
    if(route_changed)
    {
        if(!fresh)
            box(185, top + 2, 55, 13, navy);
        route(dive);
    }
    room = dive.room;
    oxygen = dive.oxygen;
    reserves = dive.reserves;
    ink = dive.ink;
    cargo = dive.collected;
    message = alert;
    recovered = dive.recorded;
    return true;
}
} // namespace reef

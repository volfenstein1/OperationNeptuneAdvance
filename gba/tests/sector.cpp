// Link the same exported map bytes as the cartridge. Sweep legal one-pixel
// positions separately from the timed mGBA test so narrow openings are visible.
#include "progress.h"
#include "patrol.h"
#include <cassert>
#include <cstring>
#include <queue>

using namespace reef;
static int room_count(int level) { return level == deliveries ? (expert ? 11 : 5) : rooms; }
static bool seen[total_rooms][height][width];

void sweep(int level)
{
    int items = 0;
    bool dock = false;
    bool crossed[total_rooms][4] = {};
    std::queue<Sub> queue;
    Sub start;
    start.spawn(level, false);
    queue.push(start);
    while(!queue.empty())
    {
        Sub sub = queue.front();
        queue.pop();
        if(seen[sub.room][sub.y][sub.x])
            continue;
        seen[sub.room][sub.y][sub.x] = true;
        dock |= sub.at_station();
        for(int i = 0; i < layout(level).count; ++i)
            if(sub.touches(item(level, i)))
                items |= 1 << i;
        for(auto dir : {west, east, north, south})
        {
            Sub next = sub;
            next.x += (dir == east) - (dir == west);
            next.y += (dir == south) - (dir == north);
            if(!clear_hull(sub.room, next.x, next.y))
                continue;
            if(next.x < 0 || next.y < 0 || next.x >= width || next.y >= height)
            {
                next.room = neighbor(sub.room, dir);
                assert(next.room >= 0 && next.room < total_rooms && next.sector() == level);
                assert(neighbor(next.room, Direction(dir ^ 1)) == sub.room);
                crossed[sub.room][dir] = true;
                next.x = (next.x+width)%width;
                next.y = (next.y+height)%height;
                assert(clear_hull(next.room, next.x, next.y));
            }
            queue.push(next);
        }
    }
    int count = 0;
    for(int r = level*rooms; r < level*rooms+room_count(level); ++r)
        for(auto dir : {west, east, north, south})
        {
            assert(crossed[r][dir] == (neighbor(r, dir) >= 0));
            count += crossed[r][dir];
        }
    start.spawn(level, true);
    assert(seen[start.room][start.y][start.x]);
    int expected = start.finale() ? 8 : level == 5 ? 26 : level >= 13 ? 24 : 22;
    constexpr int expert_exits[] = {24, 28, 22, 24, 22, 22, 22, 24, 24, 22, 26, 22, 24, 22, 24, 20};
    if(expert)
        expected = expert_exits[level];
    assert(count == expected && items == layout(level).mask() && dock == !start.finale());
    if(start.finale())
        assert(expert ? seen[final_room()][0][158] : seen[final_room()][112][130]);
}

void ink_slots()
{
    Sub sub;
    Ink ink;
    assert(ink.step(sub, 6, true, 0) == 30);
    assert(!ink.shots[0].active() && !ink.shots[1].active());
    // Bow-on fire reserves a slot until all three splash frames have drawn.
    assert(ink.step(sub, 4, true, 2) == 24 && ink.shots[0].image() == 1);
    assert(ink.step(sub, 4, true, 1) == 24 && ink.shots[1].image() == 1);
    assert(ink.step(sub, 4, true, 0) == -1 && ink.shots[0].image() == 3);
    assert(ink.step(sub, 4, true, 2) == -1 && !ink.shots[0].active());
    assert(ink.step(sub, 6, true, 2) == 24 && ink.shots[0].flying());
    assert(!ink.shots[1].active());
}

// Independently interrupt each initially visible, running patrol with
// both of its DOS handlers. Final mission contact takes over the scene.
void reactions()
{
    int tested = 0, clouds = 0;
    for(int mode : {0, 1})
    {
        expert = mode;
        for(int level = 0; level < sectors; ++level)
        {
            Patrols initial;
            initial.load(level);
            auto program = programs_bin + 3000*sector_index(level);
            for(int i = 0; i < initial.count(); ++i)
            {
                if(initial.actors[i].paused || initial.actors[i].hidden)
                    continue;
                for(int offset : {11, 13})
                {
                    Patrols p = initial;
                    Actor& actor = p.actors[i];
                    auto address = program + 1 + 34*i + offset;
                    actor.react(address[0] + 256*address[1]);
                    Sub sub;
                    sub.room = actor.room;
                    bool cloud = false;
                    for(int t = 0; t < 200 && actor.interrupted; ++t)
                    {
                        p.advance(sub);
                        assert(p.valid);
                        cloud |= actor.frame >= 32 && actor.frame <= 34;
                        assert(actor.shape()[0] < 34 && actor.shape()[2]);
                    }
                    assert(bool(actor.interrupted) == (level == deliveries && !i && offset == 11));
                    ++tested;
                    clouds += cloud;
                }
            }
        }
    }
    assert(tested == 978 && clouds == 378);
    expert = false;
}

void programs(int level)
{
    Patrols p;
    p.load(level);
    const int counts[] = {21, 13, 21, 15, 17, 11, 29, 27, 25, 21, 23, 16, 18, 16, 28, 14};
    const int expert_counts[] = {17, 22, 18, 16, 21, 15, 27, 26, 25, 22, 18, 21, 23, 18, 18, 18};
    assert(p.count() == (expert ? expert_counts : counts)[level]);
    for(int r = 0; r < room_count(level); ++r)
    {
        Sub sub;
        sub.room = level*rooms + r;
        for(int t = 0; t < 1500; ++t)
        {
            sub.x = t%width;
            sub.y = t%height;
            p.advance(sub);
            assert(p.valid);
            for(int i = 0; i < p.count(); ++i)
            {
                const auto& a = p.actors[i];
                assert(a.x >= -64 && a.x < 384 && a.y >= -64 && a.y < 224);
                assert(a.shape()[2] && a.shape()[0] < 34);
                assert(a.room >= level*rooms && a.room < level*rooms+room_count(level));
                if(expert || level >= 6)
                    continue;
                int initial = programs_bin[3000*level+1+34*i+7];
                if(level >= 3 && initial >= 35)
                    initial += 10;
                if(level == 3 && i == 0)
                    assert(a.frame == 0 || (a.frame >= 17 && a.frame <= 21));
                else
                    assert(a.shape()[0] == shapes_bin[initial*12]);
            }
        }
    }
}

void headings(int level)
{
    Mission run;
    run.spawn(level, false);
    for(int i = run.finale() ? -2 : -1; i < run.current().count; ++i)
    {
        run.collected = run.current().mask();
        run.recorded = i == -2;
        int target = level*rooms+(run.finale() ? (expert ? 10 : run.recorded ? 2 : 4) : rooms-1);
        if(i >= 0)
        {
            run.collected ^= 1 << i;
            target = run.pickup_at(i).room;
        }
        for(int start = 0; start < room_count(level); ++start)
        {
            run.room = level*rooms+start;
            for(int step = 0; step < rooms && run.room != target; ++step)
            {
                int dir = run.heading();
                assert(dir >= 0 && dir < 4);
                run.room = neighbor(run.room, Direction(dir));
                assert(run.room >= 0 && run.sector() == level);
            }
            assert(run.room == target && run.heading() == -1);
        }
    }
}

void progress()
{
    Mission run;
    assert(!run.restore({0xffffffff, 0xffffffff, 0xffffffff}));
    if(expert)
        assert(!run.restore({0x4F4E6001, 0, 0}));
    else
    {
        assert(run.restore({0x4F4E6001, 0, 0}));
        assert(run.docked && run.full() && run.sector() == 0);
        run.launch();
        assert(run.sector() == 1 && !run.collected && run.log_count() == 1);
        // Completed three-sector SRAM from the preceding cartridge.
        constexpr unsigned docked3 = 0xA80270FF, supplies = 0x1150E;
        assert(run.restore({docked3, supplies, ~(docked3 ^ supplies)}));
        assert(run.sector() == 2 && run.docked && run.full() && !run.last());
        run.launch();
        assert(run.sector() == 3 && run.dive == 3 && !run.collected && !run.docked);
    }
    run = {};
    run.spawn(deliveries, false);
    run.recorded = true;
    Mission escape;
    assert(escape.restore(run.encode()) && escape.room == (expert ? deliveries*rooms : final_room()));
    assert(escape.log_count() == 15 && clear_hull(escape.room, escape.x, escape.y));
    escape.oxygen = 0;
    escape.launch();
    assert(!escape.recorded && escape.oxygen == 4 && escape.reserves == 2 && !escape.number());
    escape.docked = escape.recorded = true;
    assert(run.restore(escape.encode()) && run.docked && run.finale());
    run.launch();
    assert(run.sector() == 0 && run.log_count() == 0 && !run.docked);
    for(int level = 0; level < deliveries; ++level)
    {
        run = {};
        run.spawn(level, false);
        run.passed = true;
        run.ink = 16;
        run.oxygen = 1;
        assert(!run.halfway());
        for(int i = 0; i < run.current().count; ++i)
            if(run.pickup_at(i).room%rooms < 6)
                run.collected |= 1 << i;
        assert(run.halfway());
        auto good = run.encode();
        Mission loaded;
        assert(loaded.restore(good));
        assert(loaded.number() == 6 && loaded.sector() == level);
        assert(loaded.ink == 16 && loaded.oxygen == 1 && loaded.collected == run.collected);
        good.data ^= 1;
        assert(!loaded.restore(good));
        for(int n = 2; n; --n)
        {
            loaded.oxygen = 0;
            loaded.launch();
            assert(loaded.reserves == n-1 && loaded.oxygen == 4);
            assert(loaded.number() == 6 && loaded.collected == run.collected);
        }
        loaded.oxygen = 0;
        loaded.launch();
        assert(!loaded.collected && !loaded.passed && loaded.number() == 0);
        assert(loaded.sector() == level && loaded.reserves == 2 && loaded.ink == 21);
        loaded.take_tank();
        assert(loaded.reserves == 3);
        loaded.oxygen = 2;
        loaded.take_tank();
        assert(loaded.reserves == 3 && loaded.oxygen == 4);
    }
}

void campaign()
{
    int moving_rooms = 0;
    for(int r = 0; r <= final_room(); ++r)
    {
        bool moving = false;
        for(int cell = 0; cell < rows*columns; ++cell)
            moving |= (room_grid_bin[room_index(r)*rows*columns + cell] & 128) != 0;
        moving_rooms += moving;
    }
    assert(moving_rooms == (expert ? 22 : 0));
    for(int level = 0; level < sectors; ++level)
    {
        sweep(level);
        programs(level);
        headings(level);
    }
    progress();
}

int main()
{
    ink_slots();
    reactions();
    Sub sub;
    sub.room = 11;
    sub.x = 188;
    sub.y = 82;
    assert(sub.at_station());
    for(int frame : {1, 0, 1, 3})
    {
        sub.steer(-1, 0);
        assert(sub.sprite_frame(0) == frame && !sub.at_station());
    }
    for(int i = 0; i < 4; ++i)
        sub.steer(1, 0);
    sub.y = 114;
    assert(sub.at_station());
    ++sub.y;
    assert(!sub.at_station());

    campaign();
    expert = true;
    // A one-pixel step into a wall cancels thrust even though the
    // resulting x would round back to the same even coordinate.
    Sub coast;
    coast.room = 182;
    coast.x = 244;
    coast.y = 40;
    coast.horizontal.throttle = 19;
    coast.move(-1, 0);
    assert(coast.x == 244 && !coast.horizontal.throttle);
    std::memset(seen, 0, sizeof(seen));
    campaign();
}

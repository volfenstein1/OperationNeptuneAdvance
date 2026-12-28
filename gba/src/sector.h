#ifndef REEF_SECTOR_H
#define REEF_SECTOR_H

#include "room_grid_bin.h"
#include "links_bin.h"
#include "sectors_bin.h"
#include "salvage_bin.h"
#include "swim_motion.h"

namespace reef
{
constexpr int width = 304, height = 144, rooms = 12, deliveries = 15, sectors = deliveries+1, voyager_rooms = rooms*deliveries+5, total_rooms = rooms*deliveries+11, cell_size = 8;
// The campaign is selected before constructing the encounter. DOS room
// numbers stay local to that campaign, including all actor and pickup IDs.
inline bool expert = false;
inline int room_index(int room) { return room + (expert ? voyager_rooms : 0); }
inline int sector_index(int sector) { return sector + (expert ? sectors : 0); }
inline int final_room() { return expert ? total_rooms-1 : voyager_rooms-1; }
constexpr int columns = width / cell_size, rows = height / cell_size;
constexpr int hull_w = 18, hull_h = 8;
struct Sector
{
    uint8_t first, count;
    uint16_t x, y;
    int mask() const { return (1 << count)-1; }
};
static_assert(sizeof(Sector) == 6 && sectors_bin_size == 2*sectors*sizeof(Sector));

inline Sector layout(int sector)
{
    Sector result;
    __builtin_memcpy(&result, sectors_bin + sector_index(sector)*sizeof(Sector), sizeof(Sector));
    return result;
}
enum Direction { west, east, north, south };
static_assert(room_grid_bin_size == (total_rooms+voyager_rooms) * rows * columns && links_bin_size == rooms*sectors*8);

struct Item
{
    uint16_t x;
    uint8_t y, room;
};
static_assert(salvage_bin_size == 275 * sizeof(Item));
inline Item item(int sector, int index)
{
    Item result;
    __builtin_memcpy(&result, salvage_bin + sizeof(Item)*((expert ? 142 : 0)+layout(sector).first+index), sizeof(Item));
    return result;
}

inline int neighbor(int room, Direction dir)
{
    return int(links_bin[sector_index(room/rooms)*(4*rooms) + dir*rooms + room%rooms])-1;
}

inline bool solid(int room, int col, int row, bool hull_sweep = false)
{
    // Let the hull straddle a seam only when both sides of it are open.
    if(col < 0 || col >= columns)
    {
        room = neighbor(room, col < 0 ? west : east);
        col += col < 0 ? columns : -columns;
    }
    else if(row < 0 || row >= rows)
    {
        room = neighbor(room, row < 0 ? north : south);
        row += row < 0 ? rows : -rows;
    }
    if(room < 0 || row < 0 || row >= rows)
        return true;
    int cell = room_grid_bin[(room_index(room)*rows + row)*columns + col];
    if(hull_sweep && expert && room == final_room() && row == 0 && cell == 64)
        return false;
    return cell & 64;
}

inline bool clear_hull(int room, int x, int y)
{
    // Bias before division so negative positions round down at the left/top seam.
    for(int col = (x-hull_w+width)/8-columns; col <= (x+hull_w)/8; ++col)
        for(int row = (y-hull_h+height)/8-rows; row <= (y+hull_h-1)/8; ++row)
            if(solid(room, col, row, true))
                return false;
    return true;
}

struct Sub
{
    int x = 64, y = 98, room = 0;
    Axis horizontal, vertical;
    int pose = 6;

    // ON.EXE 0xc585. Release keeps the previous thrust direction until
    // drag brings that axis to rest. States 3..5 turn through the bow view.
    void steer(int dx, int dy)
    {
        static constexpr uint8_t left[]  = {0,1,2,2,3,4,5,5,5};
        static constexpr uint8_t right[] = {3,3,3,4,5,6,6,7,8};
        static constexpr uint8_t down[]  = {0,2,0,3,4,5,8,6,8};
        static constexpr uint8_t up[]    = {2,1,1,3,4,5,7,7,6};
        static constexpr uint8_t level[] = {2,2,2,3,4,5,6,6,6};
        if(!dx)
            dx = horizontal.throttle;
        if(!dy)
            dy = vertical.throttle;
        if(dx)
            pose = dx < 0 ? left[pose] : right[pose];
        pose = dy < 0 ? up[pose] : dy > 0 ? down[pose] : level[pose];
    }

    int sprite_frame(int tick) const
    {
        static constexpr uint8_t frames[] = {7,6,5,4,3,2,1,1,0,0,1,1,2,3,4,5,6,7};
        return frames[pose*2 + (tick & 1)];
    }

    int sector() const { return room/rooms; }
    bool finale() const { return sector() == deliveries; }
    int number() const { return room%rooms; }
    Sector current() const { return layout(sector()); }
    Item pickup_at(int i) const { return item(sector(), i); }

    void spawn(int level, bool halfway)
    {
        *this = {};
        room = level*rooms;
        if(halfway && !finale())
        {
            room += 6;
            x = current().x;
            y = current().y;
        }
    }

    bool cleared_first_half(int mask) const
    {
        for(int i = 0; i < current().count; ++i)
            if(!(mask & (1 << i)) && pickup_at(i).room%rooms < 6)
                return false;
        return true;
    }

    Flow flow() const
    {
        // ON.EXE 0xce5a samples at top-left + (16,-2) in DOS coordinates.
        // The GBA center is top-left + (16,-3). Keep the bottom seam local.
        int row = y+1 < height ? (y+1)/8 : rows-1;
        return Flow::decode(room_grid_bin[(room_index(room)*rows+row)*columns+x/8]);
    }

    // DOS 0xcf71 tests both leading edges against the *old* position.
    // At most two new columns (or one row) can be crossed per update.
    // Cells outside this room are ignored until the center crosses a seam.
    int constrain(int delta, bool across, Axis& axis) const
    {
        if(!delta)
            return 0;
        int sign = delta > 0 ? 1 : -1;
        int lead = across ? x + (sign > 0 ? 19 : -20) : y + (sign > 0 ? 7 : -8);
        int first = across ? (y-8)/8 : (x-20)/8;
        int last = across ? (y+7)/8 : (x+19)/8;
        int limit = across ? rows : columns;
        if(first < 0)
            first = 0;
        if(last >= limit)
            last = limit-1;
        int cell = lead/8 + sign;
        int gap = sign > 0 ? 7-lead%8 : lead%8;
        for(; gap < sign*delta && cell >= 0 && cell < (across ? columns : rows);
            gap += 8, cell += sign)
            for(int i = first; i <= last; ++i)
                if(solid(room, across ? cell : i, across ? i : cell))
                {
                    axis = {};
                    return sign*gap;
                }
        return delta;
    }

    void cross(int& coordinate, int low, int high, Direction negative, Direction positive)
    {
        if(coordinate >= low && coordinate <= high)
            return;
        bool before = coordinate < low;
        int next = neighbor(room, before ? negative : positive);
        if(next >= 0)
            room = next;
        coordinate = (before == (next >= 0)) ? high : low;
    }

    void move(int dx, int dy)
    {
        if(!assisted)
        {
            steer(dx, dy);
            Flow water = flow();
            int vx = horizontal.dos_step(dx, true, water.x);
            int vy = vertical.dos_step(dy, false, water.y);
            int move_x = constrain(vx, true, horizontal);
            int move_y = constrain(vy, false, vertical);
            x = (x + move_x) & ~1;
            y += move_y;
            // ON.EXE 0xc7a5 and 0xc8a6 use anchors -16..286 and 2..145.
            cross(x, 0, width-2, west, east);
            cross(y, -1, height-2, north, south);
            return;
        }
        int vx = horizontal.assisted_step(dx, true);
        int vy = vertical.assisted_step(dy, false);
        for(int i = 0; i < (vx < 0 ? -vx : vx); ++i)
        {
            int next = x + (vx > 0 ? 1 : -1);
            if(!clear_hull(room, next, y))
            {
                horizontal = {};
                break;
            }
            x = next;
            if(x < 0 || x >= width)
            {
                room = neighbor(room, x < 0 ? west : east);
                x += x < 0 ? width : -width;
            }
        }
        for(int i = 0; i < (vy < 0 ? -vy : vy); ++i)
        {
            int next = y + (vy > 0 ? 1 : -1);
            if(!clear_hull(room, x, next))
            {
                vertical = {};
                break;
            }
            y = next;
            if(y < 0 || y >= height)
            {
                room = neighbor(room, y < 0 ? north : south);
                y += y < 0 ? height : -height;
            }
        }
    }

    bool touches(Item obj) const
    {
        // ON.EXE 0xec72 compares unsigned bytes in two-pixel x units.
        // Off the left or top edge, the starting byte wraps until the
        // hull has entered the room. Assisted steering keeps its reach.
        if(!assisted && (x < 16 || y < -3))
            return false;
        int left = (x+width-24)/2, target = (obj.x+width-6)/2;
        return room == obj.room && left+23 >= target && left <= target+5 &&
               y+15 >= obj.y-5 && y-13 <= obj.y+4;
    }
    bool at_station() const
    {
        if(number() != rooms-1)
            return false;
        // DOS 0xc3d3 tests the top-left anchor and the three right-facing poses.
        return assisted ? x >= 194 && y >= 94 && y <= 121 :
                          pose >= 6 && x >= 188 && y >= 82 && y <= 114;
    }
};
}
#endif

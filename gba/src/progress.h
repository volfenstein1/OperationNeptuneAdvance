#ifndef REEF_PROGRESS_H
#define REEF_PROGRESS_H

#include "sector.h"

namespace reef
{
struct Save
{
    uint32_t data, supplies, check;
};

struct Mission : Sub
{
    static constexpr int variants = 1395;
    int collected = 0, dive = 0;
    bool passed = false, docked = false, recorded = false;

    int oxygen = 4, reserves = 2, ink = 21;
    bool tank_taken = false;
    // Stored beside the checkpoint. Zero keeps a pre-randomization voyage intact.
    uint16_t question_seed = 0;

    void replenish()
    {
        oxygen = 4;
        ink = 21;
        if(reserves < 2)
            reserves = 2;
    }

    void take_tank()
    {
        tank_taken = true;
        if(oxygen < 4)
            oxygen = 4;
        else if(reserves < 6)
            ++reserves;
    }

    int log_count() const { return sector() + (collected & 1); }
    bool full() const { return collected == current().mask(); }
    bool last() const { return sector() == sectors-1; }
    bool halfway() const { return passed && cleared_first_half(collected); }

    // Route to the nearest room that still has cargo, then to the dock.
    // A branch can lead back through a room we already visited.
    int heading() const
    {
        int targets = 0;
        const int count = current().count;
        for(int i = 0; i < count; ++i)
            if(!(collected & (1 << i)))
            {
                int target = pickup_at(i).room;
                if(target == room)
                    return -1;
                targets |= 1 << (target%rooms);
            }
        if(!targets)
            targets = 1 << (finale() ? (expert ? 10 : recorded ? 2 : 4) : rooms-1);
        struct Step { int room, first; };
        Step queue[rooms] = {{room, -1}};
        int seen = 1 << number();
        int end = 1;
        for(int i = 0; i < end; ++i)
        {
            auto step = queue[i];
            if(targets & (1 << (step.room%rooms)))
                return step.first;
            for(int d = 0; d < 4; ++d)
            {
                int next = neighbor(step.room, Direction(d));
                if(next >= 0 && !(seen & (1 << (next%rooms))))
                {
                    seen |= 1 << (next%rooms);
                    queue[end++] = {next, i ? step.first : d};
                }
            }
        }
        return -1;
    }

    Save encode() const
    {
        unsigned value = 0xA8000000u | unsigned(dive << 16) | unsigned(recorded << 15) |
                         unsigned(docked << 14) | unsigned(passed << 13) |
                         unsigned((sector()&3) << 11) | unsigned(collected);
        unsigned supplies = unsigned(oxygen + 5*reserves) | unsigned(ink << 8) |
                            unsigned(tank_taken << 16) | unsigned((sector() >> 2) << 17);
        return {value, supplies, ~(value ^ supplies)};
    }

    bool restore(Save save)
    {
        constexpr unsigned legacy = 0x4F4E6000;
        unsigned bits = save.data;
        if(!expert && bits > legacy && bits <= legacy+variants)
        {
            *this = {};
            collected = current().mask();
            dive = int(bits-legacy-1);
            passed = docked = true;
            return true;
        }
        // Preserve all existing sector and checkpoint bits in earlier saves.
        int level = ((bits >> 11)&3) | ((save.supplies >> 15)&12);
        int version = (bits >> 16)&2047;
        int mask = bits&2047;
        if((bits >> 27) != 21 || (bits ^ save.supplies) != ~save.check || level >= sectors ||
           (save.supplies & ~0x7ffffu) || (save.supplies & 255) > 34 ||
           ((save.supplies >> 8)&255) > 21 || version >= variants || mask > layout(level).mask() ||
           ((bits & 0x4000) && mask != layout(level).mask()))
            return false;
        oxygen = (save.supplies&255)%5;
        reserves = (save.supplies&255)/5;
        ink = (save.supplies >> 8)&255;
        tank_taken = save.supplies & 0x10000;
        dive = version;
        collected = mask;
        passed = bits & 0x2000;
        docked = bits & 0x4000;
        recorded = bits & 0x8000;
        room = level*rooms;
        spawn(level, halfway());
        // Recovering X is halfway through the escape. On reload the sub
        // must still pass through the mutant chamber before surfacing.
        if(!expert && finale() && recorded && !docked && oxygen)
        {
            room += 4;
            x = 130;
            y = 112;
        }
        return true;
    }

    void launch()
    {
        int level = sector();
        if(docked)
        {
            level = (level+1)%sectors;
            dive = (dive+1)%variants;
            if(level == 0)
                reserves = 2;
            replenish();
            collected = 0;
            tank_taken = passed = docked = recorded = false;
        }
        else if(finale())
        {
            recorded = false;
            replenish();
        }
        else if(reserves)
        {
            --reserves;
            oxygen = 4;
        }
        else
        {
            collected = 0;
            passed = tank_taken = recorded = false;
            replenish();
        }
        spawn(level, halfway());
    }
};

// Zero-based files within the selected campaign. Browsing never selects a file.
inline constexpr int files_per_campaign = 3;
int last_file();
void select_file(int file);
void erase_file(int file);
bool load_campaign(Mission& mission, int file = last_file());
void save_campaign(const Mission& mission);
}
#endif

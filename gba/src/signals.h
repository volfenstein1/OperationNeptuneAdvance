#ifndef REEF_SIGNALS_H
#define REEF_SIGNALS_H

#include "sector.h"
#include "signals_bin.h"

namespace reef
{
// ON.EXE 0xf620 consumes one gate at a time. Bit 5 allows that gate to
// fire again on re-entry. Each sector contains at most two per room.
struct Signals
{
    static constexpr int headings = 9*16, table = headings + 18;
    static_assert(signals_bin_size == table + 9*(voyager_rooms + total_rooms));
    int used = 0, question = 0, remaining = 0;

    void advance(const Sub& sub, bool entered, bool canister)
    {
        if(canister)
        {
            question = 1;
            remaining = 2;
        }
        auto row = signals_bin + table + 9*room_index(sub.room);
        for(int i = 0; i < row[0]; ++i)
        {
            auto gate = row + 1 + 4*i;
            int bit = 1 << (2*sub.number()+i);
            if(entered && (gate[3] & 32))
                used &= ~bit;
            if((used & bit) || !(gate[3] & 128))
                continue;
            int axes = signals_bin[16*sub.pose + (gate[3] & 15)];
            // The original compares the low bytes of both inclusive bounds.
            if(!axes || ((axes & 1) && (uint8_t(sub.y+3) > gate[1] || uint8_t(sub.y+30) < gate[1])) ||
                        ((axes & 2) && (uint8_t((sub.x-16)>>1) > gate[0] || uint8_t(((sub.x-16)>>1)+23) < gate[0])))
                continue;
            used |= bit;
            question = gate[2];
            remaining = 36;
            break;
        }
        if(remaining)
            --remaining;
    }

    bool lit(int pose) const { return remaining && !(remaining & 1) && (pose <= 2 || pose >= 6); }
    int dx(int pose) const { return signals_bin[headings+pose]-20; }
    int dy(int pose) const { return signals_bin[headings+9+pose]-10; }
};
}
#endif

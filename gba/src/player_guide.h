#ifndef REEF_PLAYER_GUIDE_H
#define REEF_PLAYER_GUIDE_H

#include "bn_sram.h"
#include "../generated/readers.h"

namespace reef::reading
{
enum Tip { movement, low_oxygen, canister, digits, calculator, incoming, fractions };
inline constexpr int count = sizeof(guide)/sizeof(Page);
// Primary slots end at 31 and mirrors start at 48. The campaign, audio and steering
// settings occupy 32..34. Use a tag so an erased byte means undecided.
inline constexpr uint8_t off = 0xa0, on = 0xa1;
inline bool enabled = false;
inline uint8_t seen = 0;

inline bool restore()
{
    uint8_t preference;
    bn::sram::read_offset(preference, 35);
    enabled = preference == on;
    if(enabled)
        bn::sram::read_offset(seen, 36);
    return enabled || preference == off;
}

inline void choose(bool value)
{
    enabled = value;
    seen = 0;
    bn::sram::write_offset(seen, 36);
    bn::sram::write_offset(enabled ? on : off, 35);
}

inline void acknowledge(int tip)
{
    seen |= 1 << tip;
    bn::sram::write_offset(seen, 36);
}

void paragraph(const char* body, int y, int spacing = 9);
void display(int index, bool manual);
void welcome();
}

#endif

#ifndef REEF_EDUCATION_H
#define REEF_EDUCATION_H

#include "lessons.h"
#include "../generated/lesson_bank.h"
#include "station_dials_bin.h"

namespace reef::education
{
constexpr int dial_labels = 116*67;
constexpr int levels = dial_labels + 12*8*6;
constexpr int choices = levels + 10;
constexpr int selections = choices + 62*8;
static_assert(station_dials_bin_size == selections + 30*62*2);

inline int difficulty(int delivery)
{
    return station_dials_bin[levels + delivery/3];
}

inline const unsigned char* initial_row(int delivery, int signal)
{
    return station_dials_bin + selections + 2*(delivery*62+signal);
}

// ON.EXE 0x26896. The DOS runtime advances a 32-bit state and returns
// the upper 15 bits below the sign bit.
inline unsigned draw(unsigned& state)
{
    state = state*0x015a4e35u + 1;
    return (state >> 16) & 0x7fff;
}

// Separate nearby timer samples and consecutive encounters before the DOS
// draws. Generate each encounter independently so opening help, resuming a
// file or taking another route cannot advance the questions.
inline unsigned mix(unsigned value)
{
    value ^= value >> 16;
    value *= 0x7feb352du;
    value ^= value >> 15;
    value *= 0x846ca68bu;
    return value ^ (value >> 16);
}

inline unsigned new_seed(unsigned ticks, int file, bool expert)
{
    return 1 + mix(ticks ^ (unsigned(file*2+expert+1) * 0x9e3779b9u)) % 65535;
}

inline const char* mark(int family, int slot)
{
    auto label = station_dials_bin + dial_labels + 6*(family*8+slot);
    return reinterpret_cast<const char*>(label);
}

struct Choice
{
    int bank, row;
};

constexpr int station_offsets[] = {0, 15, 30, 43, 58};

inline Choice choose(int delivery, int voyage, int signal, unsigned file_seed)
{
    if(!file_seed && !voyage)
    {
        auto first = initial_row(delivery, signal);
        if(first[0] != 255)
            return {first[0], first[1]};
    }
    int level = difficulty(delivery);
    // Avoid the same row at the same signal in consecutive sectors.
    // Reconstruct just this difficulty band (at most nine draws) without
    // keeping a play history in SRAM. Old saves use their original draw.
    int first = delivery;
    if(file_seed)
        while(first && difficulty(first-1) == level)
            --first;
    Choice last = {-1, -1};
    for(int area = first; area <= delivery; ++area)
    {
        unsigned state = unsigned((voyage*30+area)*62+signal);
        if(file_seed)
            state = mix(state + file_seed * 0x9e3779b9u);
        // ON.EXE 0xf827 chooses an eligible topic, then 0xfc7d draws a row.
        int topic = station_dials_bin[choices + signal*8 + level*2 + (draw(state)&1)];
        int bank = 40 + topic*4 + level;
        int count = signal ? bank_offsets[bank-43] - bank_offsets[bank-44] :
                             station_offsets[level+1] - station_offsets[level];
        int row = int(draw(state)) % count;
        if(bank == last.bank && row == last.row && count > 1)
            row = (row + 1 + int(draw(state)) % (count-1)) % count;
        last = {bank, row};
    }
    return last;
}

inline const unsigned char* lock(int delivery, int voyage, int stage, unsigned file_seed = 0)
{
    auto pair = choose(delivery, voyage, 0, file_seed);
    return station_dials_bin + ((station_offsets[pair.bank-40]+pair.row)*2+stage)*67;
}

inline const Lesson& select(int delivery, int voyage, int signal, unsigned file_seed = 0)
{
    auto card = choose(delivery, voyage, signal, file_seed);
    return bank_lessons[bank_offsets[card.bank-44]+card.row];
}
}
#endif

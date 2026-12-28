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
// the upper 15 bits below the sign bit. Use a reproducible per-signal
// seed for unrecorded draws since the GBA save has no DOS timer state.
inline unsigned draw(unsigned& state)
{
    state = state*0x015a4e35u + 1;
    return (state >> 16) & 0x7fff;
}

inline unsigned seed(int delivery, int voyage, int signal)
{
    return unsigned((voyage*30+delivery)*62+signal);
}

inline const unsigned char* lock(int delivery, int voyage, int stage)
{
    constexpr int start[] = {0, 15, 30, 43, 58};
    int level = difficulty(delivery);
    int row = initial_row(delivery, 0)[1];
    if(voyage || row == 255)
    {
        unsigned state = seed(delivery, voyage, 0);
        draw(state);
        row = int(draw(state)) % (start[level+1]-start[level]);
    }
    return station_dials_bin + ((start[level]+row)*2+stage)*67;
}

inline const char* mark(int family, int slot)
{
    auto label = station_dials_bin + dial_labels + 6*(family*8+slot);
    return reinterpret_cast<const char*>(label);
}

// ON.EXE 0xf827 chooses a topic, then 0xfc7d draws within its bank.
// Preserve the measured selections for the opening voyage.
inline const Lesson& select(int delivery, int voyage, int signal)
{
    auto first = initial_row(delivery, signal);
    if(!voyage && first[0] != 255)
        return bank_lessons[bank_offsets[first[0]-44]+first[1]];
    int level = difficulty(delivery);
    unsigned state = seed(delivery, voyage, signal);
    int topic = station_dials_bin[choices + signal*8 + level*2 + (draw(state)&1)];
    int bank = (topic-1)*4 + level;
    int start = bank_offsets[bank];
    int count = bank_offsets[bank+1] - start;
    return bank_lessons[start+int(draw(state))%count];
}
}
#endif

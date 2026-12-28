// Test double for the two Butano SRAM calls used in save_slots.cpp.
#pragma once
#include <array>
#include <cassert>
#include <cstdint>
#include <cstring>

namespace bn::sram
{
using Image = std::array<uint8_t, 240>;
inline Image bytes;
inline int writes, limit;

template<class T> void read_offset(T& value, int offset)
{
    assert(offset + sizeof(T) <= bytes.size());
    std::memcpy(&value, bytes.data() + offset, sizeof(T));
}

template<class T> void write_offset(const T& value, int offset)
{
    assert(offset + sizeof(T) <= bytes.size());
    auto source = reinterpret_cast<const unsigned char*>(&value);
    for(unsigned i = 0; i < sizeof(T); ++i)
        if(writes++ < limit)
            bytes[offset+i] = source[i];
}
}

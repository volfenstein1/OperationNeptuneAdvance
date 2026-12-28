#include "monitors.h"
#include "education.h"
#include "../generated/monitors.h"
#include "monitors_bin.h"
#include "bn_memory.h"
#include "bn_regular_bg_item.h"
#include "bn_regular_bg_ptr.h"

namespace reef::monitors
{
namespace
{
    static_assert(lessons == sizeof(bank_lessons) / sizeof(Lesson));
    constexpr int width = 20, height = 18, cells = width * height;
    struct Topic
    {
        unsigned offset;
        uint16_t first, tiles;
    };
    static_assert(sizeof(Topic) == 8);

    // Read the selected diagram directly from ROM. The topic's tile
    // descriptors index a shared dictionary of eight-pixel scanlines.
    BN_DATA_EWRAM_BSS uint16_t selected[cells];
    BN_DATA_EWRAM_BSS uint16_t slots[tile_count];
    BN_DATA_EWRAM_BSS bn::tile graphics[cells + 1];
    alignas(4) BN_DATA_EWRAM_BSS bn::regular_bg_map_cell map[32 * 32];
    const Lesson* current;
    alignas(4) bn::color colors[16];
    int used;
}

BN_CODE_IWRAM void prepare(const Lesson& lesson)
{
    if(current == &lesson)
        return;

    const auto* topic = reinterpret_cast<const Topic*>(monitors_bin) + (lesson.bank - 44) / 4;
    BN_ASSERT(topic->tiles && topic->tiles <= tile_count);
    const auto* palettes = reinterpret_cast<const bn::color*>(monitors_bin + palette_offset);
    const auto* pairs = reinterpret_cast<const uint16_t*>(monitors_bin + pair_offset);
    const auto* lines = reinterpret_cast<const unsigned*>(monitors_bin + line_offset);
    const auto* dictionary = reinterpret_cast<const uint16_t*>(monitors_bin + topic->offset);
    const auto* base = dictionary + topic->tiles * 4;
    int record = (&lesson - bank_lessons) - topic->first;
    auto patch = base + base[cells + record];
    bn::memory::copy(palettes[*patch++ * 16], 16, *colors);
    bn::memory::copy(*base, cells, *selected);
    int cell = 0;
    for(int edits = *patch++; edits; --edits)
    {
        unsigned change = *patch++;
        if(change >= 0xfc00)
            cell = change & 1023;
        else
        {
            cell += change >> 10;
            selected[cell] = change & 1023;
        }
    }

    bn::memory::clear(topic->tiles, *slots);
    used = 1;  // Tile zero fills the area behind the answer strip.
    for(int y = 0; y < height; ++y)
        for(int x = 0; x < width; ++x)
        {
            int tile = selected[y * width + x];
            auto& slot = slots[tile];
            if(!slot)
            {
                slot = used;
                auto& out = graphics[used++];
                for(int row = 0; row < 4; ++row)
                {
                    int pair = dictionary[tile * 4 + row] * 2;
                    out.data[row * 2] = lines[pairs[pair]];
                    out.data[row * 2 + 1] = lines[pairs[pair + 1]];
                }
            }
            map[(y + 6) * 32 + x + 1] = slot;
        }
    current = &lesson;
}

void display(const Lesson& lesson, bn::regular_bg_ptr& bg)
{
    prepare(lesson);
    bg.set_item(bn::regular_bg_item({graphics, used}, {colors, 16}, bn::bpp_mode::BPP_4,
                                     map[0], bn::size(32, 32)));
}
}

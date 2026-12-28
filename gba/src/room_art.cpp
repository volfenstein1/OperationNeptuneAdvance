#include "room_art.h"
#include "sector.h"
#include "room_art_bin.h"
#include "bn_memory.h"
#include "bn_regular_bg_item.h"
#include "bn_bg_palette_ptr.h"
#include "bn_core.h"
#include "../hw/include/bn_hw_dma.h"

namespace reef::room_art
{
namespace
{
    struct Region
    {
        unsigned words, tiles, small, map;
    };
    static_assert(sizeof(Region) == 16);
    constexpr int count = voyager_rooms + total_rooms;
    constexpr int capacity = 640;

    // Butano retains the source addresses until the next VRAM transfer.
    // Keep these buffers separate even if both rooms have the same size.
    struct Background
    {
        bn::tile tiles[capacity * 2];
        bn::regular_bg_map_cell map[32 * 64];
    };
    BN_DATA_EWRAM_BSS Background buffers[2];
    struct State
    {
        int room = -1, row = 0, slots = 1;
    };
    State state[2];
    int visible;

    template<typename Index>
    inline void unpack(bn::tile* dest, const unsigned* words, const Index* indices)
    {
        for(int i = 0; i < 2; ++i)
            for(int j = 0; j < 8; ++j)
                dest[i].data[j] = words[*indices++];
    }

    BN_CODE_IWRAM void decode(int index, int room, int rows_to_load)
    {
        auto& progress = state[index];
        if(progress.room != room)
            progress = {room, 0, 1};
        const auto& region = reinterpret_cast<const Region*>(room_art_bin)[room];
        const auto* words = reinterpret_cast<const unsigned*>(room_art_bin + region.words);
        const auto* tiles = room_art_bin + region.tiles;
        const auto* cells = reinterpret_cast<const uint16_t*>(room_art_bin + region.map);
        auto& bg = buffers[index];
        while(progress.row < rows && rows_to_load-- > 0)
        {
            int y = progress.row++;
            for(int x = 0; x < columns; ++x)
            {
                unsigned cell = cells[y*columns + x];
                if(cell & 0x8000)
                    cell &= 0x0fff;  // Already decoded, including hardware flips.
                else
                {
                    BN_ASSERT(progress.slots < capacity);
                    auto* dest = bg.tiles + 2*progress.slots;
                    if(cell < region.small)
                        unpack(dest, words, tiles + cell*16);
                    else
                    {
                        auto* src = tiles + region.small*16 + (cell-region.small)*32;
                        unpack(dest, words, reinterpret_cast<const uint16_t*>(src));
                    }
                    cell = progress.slots++;
                }
                // The 64-column map consists of two 32x32 screen blocks.
                bg.map[y*32 + (x < 32 ? x : x+992)] = cell;
            }
        }
    }
}

void prepare_launches()
{
    // The title owns neither buffer. Warm both choices so a campaign
    // change followed immediately by Start still has a complete dock.
    if(state[0].room != 0 || state[0].row < rows)
        decode(0, 0, 4);
    else
        decode(1, voyager_rooms, 4);
}

bool prepare(int room)
{
    if(state[visible].room == room)
        return true;
    decode(visible ^ 1, room, 6);
    return state[visible ^ 1].row == rows;
}

namespace
{
    // The room occupies 20 screen blocks, the map two and the console
    // two more. Borrow the remaining eight blocks for ONE displayed frame.
    // Each 8bpp tile is two bn::tiles. Keep map indices and flip bits intact.
    constexpr int prefix = 256;
    alignas(4) BN_DATA_EWRAM_BSS bn::regular_bg_map_cell temporary[32 * 64];

    void select(int room)
    {
        if(state[visible].room != room)
            visible ^= 1;
        decode(visible, room, rows);
    }

    BN_CODE_IWRAM void remap(int base)
    {
        const auto* src = buffers[visible].map;
        for(int y = 0; y < rows; ++y)
            for(int x = 0; x < columns; ++x)
            {
                int i = y*32 + (x < 32 ? x : x+992);
                unsigned cell = src[i];
                temporary[i] = (cell & 1023) < prefix ? cell + base : cell;
            }
    }

    // One surface is active per dive. This callback runs within core::update
    // after Butano's map and sprite commits, while the surface is still alive.
    bn::tile* destination;
    void commit_tail()
    {
        int remaining = state[visible].slots - prefix;
        if(remaining > 0)
            bn::hw::dma::copy_words(buffers[visible].tiles + 2*prefix, remaining*16, destination);
        bn::core::set_vblank_callback(nullptr);
    }

    bn::regular_bg_map_ptr create_map(int room, bn::regular_bg_tiles_ptr& tiles)
    {
        select(room);
        auto& bg = buffers[visible];
        const auto* palette = reinterpret_cast<const bn::color*>(room_art_bin + count*sizeof(Region));
        bn::hw::dma::copy_words(bg.tiles, state[visible].slots*16, tiles.vram()->data());
        return bn::regular_bg_map_ptr::create({bg.map[0], bn::size(64, 32)}, tiles,
                bn::bg_palette_item({palette, 224}, bn::bpp_mode::BPP_8).create_palette());
    }
}

Surface::Surface(int room) :
    tiles(bn::regular_bg_tiles_ptr::allocate(2*capacity, bn::bpp_mode::BPP_8, false)),
    cells(create_map(room, tiles))
{
    BN_ASSERT(tiles.id() == 0);
}

void Surface::change(int room, bool was_visible)
{
    select(room);
    auto& bg = buffers[visible];
    auto* resident = tiles.vram()->data();
    if(! was_visible)
    {
        // The console has already covered the room for a frame.
        bn::hw::dma::copy_words(bg.tiles, state[visible].slots*16, resident);
        cells.set_cells_ref({bg.map[0], bn::size(64, 32)});
        return;
    }

    // During active display only write to slots the old map cannot see.
    // At VBlank swap the map and replace at most 384 resident tiles.
    staging = bn::regular_bg_tiles_ptr::allocate(2*prefix, bn::bpp_mode::BPP_8);
    BN_ASSERT(staging->id() >= capacity / 32 && staging->id() <= 24);
    int n = bn::min(prefix, state[visible].slots);
    bn::hw::dma::copy_words(bg.tiles, n*16, staging->vram()->data());
    remap(staging->id()*32);
    cells.set_cells_ref({temporary[0], bn::size(64, 32)});
    destination = resident + 2*prefix;
    BN_ASSERT(! bn::core::vblank_callback());
    bn::core::set_vblank_callback(commit_tail);
}

void Surface::settle()
{
    if(staging)
    {
        // No visible cell points at the old prefix now. Return the staging
        // blocks before a calculator, instrument or dial can need them.
        auto& bg = buffers[visible];
        int n = bn::min(prefix, state[visible].slots);
        bn::hw::dma::copy_words(bg.tiles, n*16, tiles.vram()->data());
        cells.set_cells_ref({bg.map[0], bn::size(64, 32)});
        staging.reset();
    }
}
}

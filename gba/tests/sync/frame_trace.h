// Read Butano's last_ticks as the release ROM publishes the three words.
// An unchanged tick count on two successive frames must still count twice.
#include <mgba/internal/arm/arm.h>
#include "offsets.h"
static uint32_t (*original_store)(struct ARMCore*, uint32_t, int, enum LSMDirection, int*);
static FILE *timing;
static unsigned video_frame, commits, tick_address, encounter, art_state, visible_ptr, pilot;
static unsigned buttons_now, tiles_free, blocks_free;
static int word(unsigned address) { return (int)core->busRead32(core, address); }
static unsigned byte(unsigned address) { return core->busRead8(core, address); }

static uint32_t watch_ticks(struct ARMCore* cpu, uint32_t addr, int mask,
                            enum LSMDirection dir, int* cycles)
{
    uint32_t result = original_store(cpu, addr, mask, dir, cycles);
    if(addr == tick_address && mask == 14 && dir == LSM_IA)
    {
        if(commits==4)
            assert(core->busRead16(core, 0x0400010a) == 0x81); // TM2, divide by 64
        ++commits;
        unsigned art = art_state + 12 * (word(visible_ptr) & 1);
        unsigned shot = encounter + offset_projectiles + inkshot_frame;
        fprintf(timing, "%u %d %d %d %u %d %u %d %d %d %d %d %d %d %u %d %d %d %d %d %d %d\n",
                video_frame, word(addr), word(addr+4), word(addr+8), byte(pilot),
                word(encounter+offset_room), byte(encounter+offset_screen), word(encounter+offset_tick),
                word(encounter+offset_x), word(encounter+offset_y), word(encounter+offset_ink),
                word(encounter+offset_oxygen), word(shot), word(shot+inkshot_size), buttons_now,
                word(art), word(art+4), word(art+8), word(encounter+offset_collected),
                word(encounter+offset_reserves), core->busRead16(core, tiles_free), word(blocks_free));
    }
    return result;
}

static void timing_start(void)
{
    assert(sscanf(getenv("NEPTUNE_TIMING"), "%x %x %x %x %x %x %x", &tick_address,
                  &encounter, &art_state, &visible_ptr, &pilot, &tiles_free, &blocks_free) == 7);
    timing = fopen("timing.log", "w");
    assert(timing);
    struct ARMCore* cpu = core->cpu;
    original_store = cpu->memory.storeMultiple;
    cpu->memory.storeMultiple = watch_ticks;
}

static void timing_step(unsigned keys)
{
    buttons_now = keys;
    ++video_frame;
    assert(((struct ARMCore*)core->cpu)->memory.storeMultiple == watch_ticks);
}

static void timing_stop(void)
{
    assert(commits && !fclose(timing));
    ((struct ARMCore*)core->cpu)->memory.storeMultiple = original_store;
}

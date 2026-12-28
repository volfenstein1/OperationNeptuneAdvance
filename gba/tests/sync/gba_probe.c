// Capture only game ticks, retaining each tick's video and continuous mixer time.
// This is the normal release cartridge, with member offsets from its matching ELF.
#include <mgba/flags.h>
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba-util/audio-buffer.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "offsets.h"
#include "mixer_trace.h"

static struct mCore *core;
#ifdef NEPTUNE_PROFILE
#include "frame_trace.h"
#endif
static mColor pixels[240 * 160];
static unsigned base, video, samples;
#ifdef NEPTUNE_PROFILE
#include <string.h>
static mColor transfer[240 * 144];
static FILE *seams;
static int pending_transfer, last_room;
static void check_transfer(void)
{
    if(pending_transfer)
    {
        fprintf(seams, "%d %u %d %d\n", pending_transfer, video_frame - 1, last_room,
                !memcmp(transfer, pixels, sizeof transfer));
        pending_transfer = 0;
    }
}
#endif
static FILE *audio, *frames, *state, *actors, *hud;
static FILE *commands, *events, *menus;

static int read_int(unsigned address) { return (int)core->busRead32(core, address); }
#define field(name) read_int(base + offset_##name)
#define byte_field(name) core->busRead8(core, base + offset_##name)

static void step(int keys)
{
    core->setKeys(core, keys);
#ifdef NEPTUNE_PROFILE
    timing_step(keys);
#endif
    core->runFrame(core);
#ifdef NEPTUNE_PROFILE
    check_transfer();
#endif
    ++video;
    int16_t buffer[2048];
    size_t count;
    while ((count = mAudioBufferRead(core->getAudioBuffer(core), buffer, 1024)))
    {
        fwrite(buffer, 4, count, audio);
        samples += count;
    }
    trace_samples = samples;
    trace_frame(core);
}

static void capture(unsigned index)
{
#ifdef NEPTUNE_PROFILE
    if(index && field(room) != last_room)
    {
        memcpy(transfer, pixels, sizeof transfer);
        pending_transfer = index;
    }
    last_room = field(room);
#endif
    fprintf(state, "%u %u %u %d %d %d %d %d %d %d %d %d %d %d", video, index, samples,
            field(room), field(x), field(y), field(pose), field(horizontal), field(vertical),
            field(oxygen), field(ink), field(collected), field(grace), field(last_sub));
    for(int i=0; i<2; ++i)
    {
        unsigned slot = base + offset_projectiles + i*inkshot_size;
        fprintf(state, " %d %d %d %d",read_int(slot+inkshot_x), read_int(slot+inkshot_y),
                read_int(slot+inkshot_direction), read_int(slot+inkshot_frame));
    }
    fprintf(state, " %d %u\n", read_int(base + offset_patrols + offset_flags),
            (unsigned)core->busRead8(core, base + offset_recorded));
    unsigned addr = base + offset_patrols + offset_actors;
    for (int i = 0; i < 29 * actor_size; i++)
        fputc(core->busRead8(core, addr + i), actors);
    fwrite(pixels, 4, 240 * 144, frames);
    if (hud)
        assert(fwrite(pixels + 240 * 144, 4, 240 * 16, hud) == 240 * 16);
}

#ifdef NEPTUNE_MONITOR_TEST
#include "monitor_sweep.h"
#endif

// The optional input file contains ordinary controller presses between
// two swimming ticks. Read state and the full screen at named checkpoints.
static void actions(unsigned index)
{
    static unsigned at, count, buttons;
    static char tag[48];
    if (!commands)
        return;
    while (1)
    {
        if (!count && fscanf(commands, "%u %u %u %47s", &at, &count, &buttons, tag) != 4)
            return;
        assert(at >= index && count > 0 && count <= 600);
        if (at > index)
            return;
        if (buttons == 1024) // Hard reset with the same in-memory save.
        {
            core->reset(core);
            buttons = 0;
        }
        for (unsigned j = 0; j < count; j++)
            step(buttons);
        count = 0;
#ifdef NEPTUNE_MONITOR_TEST
        if (!strcmp(tag, "sweep")) {
            sweep_monitors();
            return;
        }
#endif
        if (tag[0] == '-')
            continue;
        unsigned lesson = field(lesson);
        fprintf(events, "%u %s %u %u %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d %d\n",
                index, tag, video, samples, byte_field(screen), field(room), field(dive),
                field(oxygen), field(reserves), field(ink), field(collected), byte_field(passed),
                byte_field(docked), field(stage), field(dial), field(mistakes),
                byte_field(negative) ? -field(answer) : field(answer),
                read_int(base + offset_signals + offset_question), field(x), field(y), field(tick),
                lesson ? read_int(lesson+offset_bank) : -1, lesson ? read_int(lesson+offset_row) : -1,
                field(timer), field(passes), field(place), field(weights), field(weight_cursor));
        fwrite(pixels, 4, 240 * 160, menus);
        fflush(events);
    }
}

int main(int argc, char **argv)
{
    assert(argc == 6 && sizeof(mColor) == 4);
    FILE *keys = fopen("keys.bin", "rb");
    audio = fopen("gba.pcm", "wb");
    frames = fopen("gba.rgb", "wb");
    state = fopen("gba.log", "w");
    actors = fopen("gba.actors", "wb");
    if (getenv("NEPTUNE_HUD"))
    {
        hud = fopen("gba.hud", "wb");
        assert(hud);
    }
    commands = fopen("gba.inputs", "r");
    if (commands)
    {
        events = fopen("gba.events", "w");
        menus = fopen("gba.menus", "wb");
        assert(events && menus);
    }
    assert(audio && frames && state && actors && keys);
    core = GBACoreCreate();
    assert(core && core->init(core));
    mCoreInitConfig(core, "reef-compare");
    core->setVideoBuffer(core, pixels, 240);
    assert(mCoreLoadFile(core, argv[1]));
    core->reset(core);
    trace_init();
#ifdef NEPTUNE_PROFILE
    timing_start();
    seams = fopen("seams.log", "w");
    assert(seams);
#endif
    for (int i = 0; i < 30; i++)
        step(0);
    // Timed comparisons use the same disabled tutorials as the DOS probe.
    const char *tip = getenv("NEPTUNE_UNREAD_TIP");
    core->busWrite8(core, 0x0e000023, tip ? 0xa1 : 0xa0);
    if (tip)
    {
        int index = atoi(tip);
        assert(index >= 0 && index < 7);
        core->busWrite8(core, 0x0e000024, 127 ^ (1 << index));
    }
    int level = atoi(argv[2]), expert = atoi(argv[3]), cargo = atoi(argv[4]);
    assert(level >= 0 && level <= 15 && (expert == 0 || expert == 1));
    int voyage = atoi(argv[5]);
    assert(voyage >= 0 && (!voyage || level) && voyage*16+level < 1395);
    if (!level)
    {
        // Time the first swimming frame from a newly created Room 1 save.
        // The campaign replays separately start empty and skip the opening.
        unsigned data = 0xa8000000u, supplies = 0x150e;
        unsigned record[] = {data, supplies, ~(data ^ supplies)};
        for (int i = 0; i < 12; i++)
            core->busWrite8(core, 0x0e000000 + 16*expert + i, ((unsigned char *)record)[i]);
    }
    else
    {
        // Complete the previous dock on the in-memory cartridge. Start then
        // performs a normal launch with fresh room programs and supplies.
        assert(cargo > 0 && cargo <= 11);
        unsigned prev = level - 1;
        unsigned data = 0xa8006000u | ((prev+16*voyage) << 16) | ((prev & 3) << 11) | ((1u << cargo) - 1);
        unsigned supplies = 0x150e | ((prev >> 2) << 17);
        unsigned record[] = {data, supplies, ~(data ^ supplies)};
        for (int i = 0; i < 12; i++)
            core->busWrite8(core, 0x0e000000 + 16*expert + i, ((unsigned char *)record)[i]);
    }
    // Open Files, then select the campaign and confirm its active file.
    step(8);
    for (int i = 0; i < 10; i++)
        step(0);
    if (expert)
    {
        step(16);
        for (int i = 0; i < 10; i++)
            step(0);
    }
    if (level)
    {
        step(8);
        for (int i = 0; i < 25; i++)
            step(0);
    }
    step(8);
    step(0);
    step(0);
    for (unsigned ptr = 0x03000000; ptr < 0x03007ff0; ptr += 4)
        if (read_int(ptr) == 64 && read_int(ptr + 4) == 98 && read_int(ptr + 8) == level * 12 &&
            read_int(ptr + offset_pose) == 6 && read_int(ptr + offset_ink) == 21)
        {
            assert(!base);
            base = ptr;
        }
    // The first dive loads directly from Files, other dives depart a dock.
    // Wait for a visible playfield before sampling tick zero. Some rooms
    // have black water, so a pair of dark pixels is insufficient.
    for (int wait = 0; ; ++wait)
    {
        int pixel = 0;
        while (pixel < 240 * 144 && !(pixels[pixel] & 0xffffff))
            ++pixel;
        if (pixel < 240 * 144)
            break;
        assert(wait < 2);
        step(0);
    }
    assert(base && field(tick) == 0 && field(oxygen) == 4);
#ifdef NEPTUNE_PROFILE
    fprintf(stderr, "encounter %x\n", base);
#endif
    fprintf(stderr, "rate %u\n", core->audioSampleRate(core));
    capture(0);
    int mask;
    unsigned i = 0;
    while ((mask = fgetc(keys)) != EOF)
    {
        int old = field(tick);
        step(mask);
        for (unsigned j = 0; field(tick) == old; j++)
        {
            assert(j < 10);
            step(mask & ~1);
        }
        assert(field(tick) == (old + 1) % 120);
        // mGBA presents the rendered frame after the VBlank transfer.
        step(mask & ~1);
        step(mask & ~1);
        assert(field(tick) == (old + 1) % 120);
        ++i;
        // A fatal collision goes straight to the rescue launch in the DOS
        // trace. Keep the oxygen and reserve screens in the separate log.
        if (commands && !field(oxygen))
            actions(i);
        capture(i);
        actions(i);
    }
#ifdef NEPTUNE_PROFILE
    // Keep the tail separate so PCM and snapshots above can be checked
    // byte for byte against the uninstrumented run.
    FILE *launch = fopen("launch.rgb", "wb");
    assert(launch);
    core->setKeys(core, 0);
    for(int j = 0; j < 5; ++j)
    {
        assert(fwrite(pixels, sizeof pixels, 1, launch) == 1);
        if(j != 4)
        {
            timing_step(0);
            core->runFrame(core);
            check_transfer();
        }
    }
    assert(!fclose(seams));
    assert(!fclose(launch));
    timing_stop();
#endif
    core->unloadROM(core);
    mCoreConfigDeinit(&core->config);
    core->deinit(core);
    return 0;
}

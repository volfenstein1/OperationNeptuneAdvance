// Headless mGBA run. No filesystem-backed save is opened.
#include <mgba/flags.h>
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba-util/audio-buffer.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "sync/mixer_trace.h"

static struct mCore* core;
#ifdef NEPTUNE_PROFILE
#include "sync/frame_trace.h"
#endif
static mColor pixels[240 * 160];
static int low, high;
static FILE *audio;

static void run(int frames, int keys)
{
    core->setKeys(core, keys);
    low = 32767;
    high = -32768;
    while(frames--)
    {
#ifdef NEPTUNE_PROFILE
        timing_step(keys);
#endif
        core->runFrame(core);
        struct mAudioBuffer* buffer = core->getAudioBuffer(core);
        int16_t samples[2048];
        size_t length;
        while((length = mAudioBufferRead(buffer, samples, 1024)))
        {
            if(audio)
            {
                assert(fwrite(samples, 4, length, audio) == length);
                trace_samples += length;
            }
            for(size_t j = 0; j < length; ++j)
            {
                int value = samples[2*j];
                if(value < low) low = value;
                if(value > high) high = value;
            }
        }
        trace_frame(core);
    }
}

static void capture(const char* name)
{
    FILE* output = fopen(name, "wb");
    assert(output);
    for(int i = 0; i < 240 * 160; ++i)
        for(int channel = 0; channel < 3; ++channel)
            fputc((pixels[i] >> (8 * channel)) & 255, output);
    assert(fclose(output) == 0);
}

static unsigned save_word(unsigned offset)
{
    unsigned result = 0;
    for(unsigned i = 0; i < 4; ++i)
        result |= (unsigned)core->busRead8(core, 0x0E000000 + offset + i) << (8*i);
    return result;
}

int main(int argc, char** argv)
{
    assert((argc == 2 || argc == 3) && sizeof(mColor) == 4);
    core = GBACoreCreate();
    assert(core && core->init(core));
    mCoreInitConfig(core, "reef-test");
    core->setVideoBuffer(core, pixels, 240);
    assert(mCoreLoadFile(core, argv[1]));
    core->reset(core);
    trace_init();
#ifdef NEPTUNE_PROFILE
    timing_start();
    if(trace_file || getenv("NEPTUNE_PCM"))
#else
    if(trace_file)
#endif
    {
        audio = fopen("gba.pcm", "wb");
        assert(audio);
    }
    run(11, 0);
    // Timed replays start with tutorials declined. The onboarding suite
    // exercises both choices on erased SRAM and the legacy-save path.
    if(!getenv("NEPTUNE_FIRST_DIVE"))
        core->busWrite8(core, 0x0e000023, 0xa0);
    if(argc == 3)
    {
        // Synthetic previous-dock records are confined to emulator memory.
        FILE* input = fopen(argv[2], "rb");
        assert(input);
        for(int i = 0; i < 32; ++i)
        {
            int byte = fgetc(input);
            assert(byte >= 0);
            core->busWrite8(core, 0x0e000000 + i, byte);
        }
        fclose(input);
    }
    FILE* saves = fopen("saves.txt", "w");
    assert(saves);
    FILE* levels = fopen("levels.txt", "w");
    assert(levels);
    int frames, keys;
    char filename[80];
    while(scanf("%d %d %79s", &frames, &keys, filename) == 3)
    {
        if(keys <= -2)
        {
            // Record a final held direction and the following idle frames.
            FILE* film = fopen(filename, keys == -3 ? "ab" : "wb");
            assert(film);
            while(frames--)
            {
                run(1, keys == -3 ? 0 : -keys-2);
                assert(fwrite(pixels, 4, 240 * 160, film) == 240 * 160);
            }
            assert(fclose(film) == 0);
            continue;
        }
        if(keys < 0)
        {
            core->reset(core);
            keys = 0;
        }
        run(frames, keys);
        if(filename[0] != '-')
        {
            capture(filename);
            fprintf(levels, "%s %d %d\n", filename, low, high);
            fprintf(saves, "%s %08x %08x %08x %08x %08x %08x\n", filename,
                    save_word(0), save_word(4), save_word(8),
                    save_word(16), save_word(20), save_word(24));
        }
    }
    assert(fclose(levels) == 0);
    assert(fclose(saves) == 0);
#ifdef NEPTUNE_PROFILE
    timing_stop();
#endif
    core->unloadROM(core);
    mCoreConfigDeinit(&core->config);
    core->deinit(core);
    return 0;
}

// Trace byte stores by the unmodified ROM. Each invocation cold-boots one
// disposable SRAM image and returns requested screens and final SRAM.
#include <mgba/flags.h>
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/arm/arm.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>

static void (*store8)(struct ARMCore*, uint32_t, int8_t, int*);
static FILE *trace;
enum { SRAM_BYTES = 240 };

static void observe(struct ARMCore* cpu, uint32_t address, int8_t value, int* cycles)
{
    store8(cpu, address, value, cycles);
    if(address >> 24 == 0x0e)
    {
        assert(address < 0x0e000000 + SRAM_BYTES);
        fputc(address & 255, trace);
        fputc((uint8_t)value, trace);
    }
}

static void run(struct mCore* core, int frames, int keys)
{
    core->setKeys(core, keys);
    while(frames--)
        core->runFrame(core);
}

int main(int argc, char** argv)
{
    assert(argc == 2);
    struct mCore* core = GBACoreCreate();
    assert(core && core->init(core));
    mCoreInitConfig(core, "reef-recovery");
    static mColor pixels[240 * 160];
    core->setVideoBuffer(core, pixels, 240);
    assert(mCoreLoadFile(core, argv[1]));
    core->reset(core);
    run(core, 11, 0);
    for(int i = 0; i < SRAM_BYTES; ++i)
    {
        int byte = getchar();
        assert(byte >= 0);
        core->busWrite8(core, 0x0e000000 + i, byte);
    }
    core->reset(core);
    struct ARMCore* cpu = core->cpu;
    store8 = cpu->memory.store8;
    trace = fopen("trace", "wb");
    assert(trace);
    cpu->memory.store8 = observe;
    FILE *out = fopen("screens", "wb");
    assert(out);
    int frames, keys, capture;
    while(scanf("%d %d %d", &frames, &keys, &capture) == 3)
    {
        if(keys == -1)
        {
            core->reset(core);
            keys = 0;
        }
        run(core, frames, keys);
        if(capture)
            assert(fwrite(pixels, sizeof pixels, 1, out) == 1);
    }
    for(int i = 0; i < SRAM_BYTES; ++i)
        fputc(core->busRead8(core, 0x0e000000 + i), out);
    assert(!fclose(out) && !fclose(trace));
    cpu->memory.store8 = store8;
    core->unloadROM(core);
    mCoreConfigDeinit(&core->config);
    core->deinit(core);
}

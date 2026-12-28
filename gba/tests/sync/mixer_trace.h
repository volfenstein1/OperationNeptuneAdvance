// Optional read-only trace from the release ROM and its matching ELF.
// GBA Maxmod channels are 16 bytes, with a 20.12 sample cursor at +4.
#include <stdlib.h>

static FILE *trace_file;
static unsigned mix_start, mix_end, score_phase, score_room, mute_flags;
static unsigned trace_video, trace_samples;

static void trace_init(void)
{
    const char *addresses = getenv("NEPTUNE_MIXER");
    if (addresses)
    {
        assert(sscanf(addresses, "%x %x %x %x %x", &mix_start, &mix_end,
                      &score_phase, &score_room, &mute_flags) == 5);
        trace_file = fopen("gba.sound", "w");
        assert(trace_file);
    }
}

static void trace_frame(struct mCore *machine)
{
    if (!trace_file)
        return;
    unsigned start = machine->busRead32(machine, mix_start);
    unsigned end = machine->busRead32(machine, mix_end);
    fprintf(trace_file, "%u %u %d %u %u", ++trace_video, trace_samples,
            (int)machine->busRead32(machine, score_room),
            machine->busRead32(machine, score_phase), machine->busRead8(machine, mute_flags));
    if (start >= 0x02000000 && end <= 0x03008000 && end - start <= 16 * 32)
        for (unsigned addr = start; addr < end; addr += 16)
        {
            unsigned src = machine->busRead32(machine, addr);
            if (src >= 0x08000000 && src < 0x0a000000)
                fprintf(trace_file, " %u,%x,%u,%u", (addr - start) / 16, src,
                        machine->busRead32(machine, addr + 4) >> 12,
                        machine->busRead8(machine, addr + 8));
        }
    fputc('\n', trace_file);
}

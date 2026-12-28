// Seek a score or a repeating effect without restarting the other voices.
// These are the channel definitions from Butano's bundled GBA Maxmod.
#include <stdint.h>
#include <stdbool.h>
#include <maxmod.h>
#include "main_gba.h"
#include "mixer.h"

extern mm_mixer_channel* mm_mixch_end;
static mm_sfxhand score, loop;

static void stop(mm_sfxhand* voice)
{
    if(*voice && mmEffectActive(*voice))
        mmEffectCancel(*voice);
    *voice = MM_SFXHAND_INVALID;
}

void reef_score_stop(void) { stop(&score); }
void reef_loop_stop(void) { stop(&loop); }

static void seek(mm_sfxhand* voice, unsigned id, unsigned offset, bool change, unsigned volume)
{
    if(!change && *voice && mmEffectActive(*voice))
        return;

    mm_mas_gba_sample* sample = mmGetSampleAddress(id);
    if(!sample || offset >= sample->length)
        return;
    mm_sound_effect sound = {
        .id = id, .rate = 1024, .handle = *voice, .volume = volume, .panning = 128
    };
    *voice = mmEffectEx(&sound);
    if(!*voice)
        return;
    // Looping cues and scores use samples distinct from one-shot effects.
    for(mm_mixer_channel* channel = mm_mix_channels; channel < mm_mixch_end; ++channel)
        if(channel->src == (uintptr_t)sample->data)
        {
            mmMixerChannelSetSampleOffset(channel, offset);
            return;
        }
}

void reef_score_seek(unsigned id, unsigned offset, bool change)
{
    seek(&score, id, offset, change, 166);
}

void reef_loop_seek(unsigned id, unsigned offset, bool change)
{
    seek(&loop, id, offset, change, 110);
}

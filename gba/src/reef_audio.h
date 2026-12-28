#ifndef REEF_AUDIO_H
#define REEF_AUDIO_H

#include "bn_config_audio.h"
#include "bn_core.h"
#include "bn_optional.h"
#include "bn_sound_handle.h"
#include "bn_sram.h"
#include "sector.h"
#include "../generated/sound_items.h"

namespace reef::sound
{
static_assert(sizeof(music)/sizeof(music[0]) == voyager_rooms+total_rooms);
static_assert(sizeof(fx)/sizeof(fx[0]) == 48);

extern "C" void reef_score_stop();
extern "C" void reef_score_seek(unsigned id, unsigned offset, bool change);
extern "C" void reef_loop_stop();
extern "C" void reef_loop_seek(unsigned id, unsigned offset, bool change);
static_assert(sizeof(periods)/sizeof(periods[0]) == 2*sectors);
static_assert(sizeof(attacks)/sizeof(attacks[0]) == 2*sectors);
static_assert(sizeof(held)/sizeof(held[0]) == voyager_rooms+total_rooms);
static_assert(sizeof(bridge_start)/sizeof(bridge_start[0]) == sizeof(bridges)/sizeof(bridges[0]));
inline int score_room = -1, key_room = 0;
inline bool early_key = false;
inline unsigned phase = 0, first_attack = 0;
inline bn::optional<bn::sound_handle> effects[BN_CFG_AUDIO_MAX_SOUND_CHANNELS];
inline uint8_t muted = 0;

inline void stop()
{
    reef_score_stop();
    score_room = -1;
}

// 280896 cycles per display, PIT frequency 1193182 / 16384 Hz, 16.16 time.
inline unsigned elapsed() { return 79908u * (1 + bn::core::last_missed_frames()); }
inline unsigned sample(unsigned time) { return unsigned((uint64_t(time)*752483) >> 28); }

inline int loop_id = -1;
inline unsigned loop_phase, loop_period, loop_left;

inline void cancel_loop()
{
    reef_loop_stop();
    loop_id = -1;
}

inline void repeat(int id, unsigned ticks, unsigned duration = 0)
{
    cancel_loop();
    loop_id = id;
    loop_phase = 0;
    loop_period = ticks << 16;
    loop_left = duration << 16;
    if(!(muted & 2))
        reef_loop_seek(fx[id].id(), 0, true);
}

inline void advance_loop()
{
    if(loop_id < 0)
        return;
    unsigned delta = elapsed();
    if(loop_left)
    {
        if(loop_left <= delta)
        {
            cancel_loop();
            return;
        }
        loop_left -= delta;
    }
    loop_phase += delta;
    bool wrap = loop_phase >= loop_period;
    if(wrap)
        loop_phase %= loop_period;
    if(!(muted & 2))
        reef_loop_seek(fx[loop_id].id(), sample(loop_phase), wrap);
}

inline void stop_effects(bool keep_time = false)
{
    // Muting cuts the current sound immediately. Keep timing a repeating effect
    // so it can rejoin the action if the player restores FX mid-scene.
    if(keep_time)
        reef_loop_stop();
    else
        cancel_loop();
    for(auto& voice : effects)
    {
        if(voice && voice->active())
            voice->stop();
        voice.reset();
    }
}

inline void play(int id, bool ambient = false)
{
    if((muted & 2) || id < 0 || id >= 48)
        return;
    // Keep the mixer handles so muting also cuts off effects already in progress.
    // The room score uses a separate handle and keeps its position.
    auto handle = fx[id].play_with_priority_optional(ambient ? 0 : 2, ambient ? 0.31 : 0.62);
    if(handle)
        for(auto& voice : effects)
            if(!voice || !voice->active())
            {
                voice = handle;
                return;
            }
}

inline void swim(int room)
{
    // The first controllable frame follows 29 six-interrupt intervals
    // at the dock. Use a 16.16 PIT clock and retain the fractional remainder
    // at each phrase boundary, independent of the PCM release tail.
    int next = room_index(room);
    int level = sector_index(room/rooms);
    unsigned period = periods[level] << 16;
    bool change = next != score_room;
    if(score_room < 0)
    {
        key_room = room%rooms;
        phase = room%rooms ? 0 : dock_ticks << 16;
        first_attack = room%rooms ? 0 : attacks[level] << 16;
    }
    else
    {
        phase += elapsed();
        if(phase >= period)
        {
            phase %= period;
            key_room = room%rooms;
            change = true;
        }
    }
    score_room = next;
    // Do not let the previous percussion hit's release tail leak out
    // when the player dismisses the launch instructions.
    if(phase < first_attack)
        return;
    first_attack = 0;
    // DOS changes instruments on entry but holds the phrase's original
    // key through subsequent crossings. A bridge can omit its unused
    // prefix. Decide once on entry, even while muted, so restoring music
    // never changes the chosen key halfway through the room.
    constexpr int count = voyager_rooms + total_rooms;
    int take = held[next][key_room];
    unsigned position = sample(phase);
    unsigned start = take >= count ? bridge_start[take-count] : 0;
    if(change)
        early_key = position < start;
    if(!(muted & 1))
    {
        if(take >= count && !early_key)
            reef_score_seek(bridges[take-count].id(), position-start, change);
        else
            reef_score_seek(music[take < 0 || early_key ? next : take].id(), position, change);
    }
}

inline void restore()
{
    bn::sram::read_offset(muted, 33);
    if(muted > 3)
        muted = 0;
}

inline void toggle(int channel)
{
    muted ^= channel;
    if(channel == 1)
        reef_score_stop();
    else if(muted & 2)
        stop_effects(true);
    else
        play(34);
    bn::sram::write_offset(muted,33);
}
}
#endif

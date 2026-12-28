#ifndef SWIM_MOTION_H
#define SWIM_MOTION_H

namespace reef
{
// ON.EXE programs PIT channel 0 with divisor 0x4000 at 0x5aca.
// A swimming step waits six interrupts (0xc34e, 0xcadc). Against the
// GBA frame clock the ratio reduces to 872812633 / 2^32, so each carry
// advances the simulation with no per-frame division or accumulated drift.
struct Clock
{
    unsigned phase = 0;
    bool advance()
    {
        unsigned before = phase;
        phase += 872812633u;
        return phase < before;
    }
};
static_assert(sizeof(unsigned) == 4);

// DOS uses signed eighths of a pixel. A set bit 7 on the terrain
// selects one of eight directions with an even strength from 2 to 16.
inline bool assisted = false;

struct Flow
{
    int x = 0, y = 0;

    static constexpr Flow decode(int tile)
    {
        if(!(tile & 128))
            return {};
        int strength = ((tile & 56) >> 2) + 2;
        int dir = tile & 7;
        return {(dir == 1 || dir == 6 ? 0 : dir == 0 || dir == 3 || dir == 5 ? -strength : strength),
                dir < 3 ? -strength : dir < 5 ? 0 : strength};
    }
};

struct Axis
{
    int throttle = 0;

    int dos_step(int direction, bool horizontal, int current)
    {
        // ON.EXE 0xc56b-0xc7a2. Reverse thrust has the same magnitude as
        // forward thrust. Drag only applies with the corresponding key up.
        const int limit = horizontal ? 64 : 48;
        if(direction)
            throttle += direction*6;
        else if(throttle > 3)
            throttle -= 3;
        else if(throttle < -3)
            throttle += 3;
        else
            throttle = 0;
        throttle = clamp(throttle, limit);
        throttle = clamp(throttle + current, limit);
        // Signed SAR rounds toward minus infinity. Keep an odd horizontal
        // step for the collision probe. Only the final x is rounded to even.
        return throttle >= 0 ? throttle/8 : -((7-throttle)/8);
    }

    static constexpr int clamp(int value, int limit)
    {
        return value > limit ? limit : value < -limit ? -limit : value;
    }

    // Preserve the original handheld response for assisted steering.
    int assisted_step(int direction, bool horizontal)
    {
        static constexpr int x_speed[] = {0, 0, 2, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6};
        static constexpr int y_speed[] = {0, 1, 1, 2, 2, 2, 3, 3, 3, 4, 4, 5, 5, 5, 6};
        const int limit = horizontal ? 12 : 14;
        if(direction)
        {
            throttle += direction * (throttle*direction < 0 ? 4 : 2);
            if(throttle > limit)
                throttle = limit;
            if(throttle < -limit)
                throttle = -limit;
        }
        else if(throttle)
            throttle += throttle < 0 ? 1 : -1;
        int index = throttle < 0 ? -throttle : throttle;
        int speed = horizontal ? x_speed[index] : y_speed[index];
        return throttle < 0 ? -speed : speed;
    }
};
}
#endif

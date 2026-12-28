#ifndef REEF_PATROL_H
#define REEF_PATROL_H

#include "programs_bin.h"
#include "shapes_bin.h"
#include "ink.h"

namespace reef
{
static_assert(programs_bin_size == 6000*sectors && shapes_bin_size == 114*12);

// The first two bytes of each DOS actor independently control execution
// and drawing. Projectiles can be started by another actor in the same tick.
struct Actor
{
    int16_t x, y;
    uint16_t pc, resume, loops[3];
    uint8_t room, frame, flip, low, high;
    int8_t contact;
    bool paused, hidden;
    // DOS has separate return addresses for a normal script call and
    // an interrupting contact/ink sequence. Its loop counters stay live.
    uint16_t interrupted;
    int16_t old_x, old_y;
    uint8_t old_frame, old_flip;
    uint8_t hold;

    const uint8_t* shape() const
    {
        // Local frame numbers restart at 35 for each zone.
        static constexpr int local[] = {35, 45, 54, 61, 70, 88};
        if(frame == 45 && room < 3*rooms)
            return shapes_bin + 113*12;
        int offset = frame >= 35 ? (expert && room >= deliveries*rooms ? 103 : local[room/(3*rooms)])-35 : 0;
        return shapes_bin + (frame+offset)*12;
    }
    bool hostile() const { return contact > 0; }
    bool tank() const { return contact < 0; }

    bool overlaps(int left, int top, int right, int bottom) const
    {
        const auto* hit = shape()+4+flip*4;
        return left <= x+hit[2] && top <= y+hit[3] && right >= x+hit[0] && bottom >= y+hit[1];
    }

    bool meets(const Sub& sub) const
    {
        if(assisted)
            return overlaps(sub.x+9-hull_w, sub.y+17-hull_h,
                            sub.x+8+hull_w, sub.y+16+hull_h);
        // ON.EXE 0xd50c. Inclusive VGA bounds for all nine poses.
        static constexpr uint8_t bounds[9][4] = {
            {5,7,45,21}, {2,8,43,22}, {1,7,47,21}, {3,7,39,21}, {13,7,35,21},
            {8,7,44,21}, {0,7,46,21}, {4,8,45,22}, {2,7,42,21}
        };
        auto box = bounds[sub.pose];
        int left = sub.x-16, top = sub.y+3;
        return overlaps(left+box[0], top+box[1], left+box[2], top+box[3]);
    }

    void react(int address)
    {
        interrupted = pc;
        old_x = x;
        old_y = y;
        old_frame = frame;
        old_flip = flip;
        pc = address;
    }

};

class Patrols
{
    const uint8_t* program = nullptr;
    unsigned flags = 0;

    static int word(const uint8_t* p) { return int16_t(p[0] + 256*p[1]); }

    void tick(Actor& a, const Sub& sub)
    {
        if(a.hold && --a.hold)
            return;
        if(a.paused)
            return;
        // Only the opcodes used by the two campaigns are needed.
        for(int budget = 80; budget; --budget)
        {
            if(a.pc > 2995)
                break;
            int op = program[a.pc++];
            const uint8_t* p = program+a.pc;
            switch(op)
            {
            case 0: return;
            case 1:
            case 2:
                if(op == 2)
                    a.resume = a.pc+2;
                a.pc += 2 + word(p);
                break;
            case 3:
                if(a.interrupted)
                {
                    a.pc = a.interrupted;
                    a.interrupted = 0;
                    a.x = a.old_x;
                    a.y = a.old_y;
                    a.frame = a.old_frame;
                    a.flip = a.old_flip;
                }
                else
                    a.pc = a.resume;
                break;
            case 4:
            case 5:
            case 6:
            {
                auto& n = a.loops[op-4];
                if(!n)
                    n = word(p+2)+1;
                a.pc += 4;
                if(--n)
                    a.pc += word(p);
                break;
            }
            case 7:
                // Leave one of the four mixer voices for the room score.
                // Several actors may request the same sound on this tick.
                if(*p >= 48)
                    return invalid();
                if(a.room != sub.room)
                {
                    ++a.pc;
                    break;
                }
                for(auto& cue : cues)
                {
                    if(cue == *p)
                        break;
                    if(cue < 0)
                    {
                        cue = *p;
                        break;
                    }
                }
                ++a.pc;
                break;
            case 8:
            case 9:
            {
                int target = (p[0]&128) ? (&a-actors)+(p[0]&127) : p[0];
                if(target >= count())
                    return invalid();
                if(op == 8)
                    a.interrupted = 0;
                actors[target].paused = op == 8;
                ++a.pc;
                break;
            }
            case 10:
                a.low = p[0];
                a.high = p[1];
                a.pc += 2;
                break;
            case 11:
                a.frame = p[0]&127;
                a.flip = p[0]>>7;
                ++a.pc;
                break;
            case 12:
                a.x += int8_t(p[0]);
                a.y += int8_t(p[1]);
                a.flip = p[2]>>7;
                if(p[2]&127)
                {
                    a.frame += p[2]&127;
                    if(int8_t(a.frame) < a.low)
                        a.frame = a.high;
                    else if(a.frame > a.high)
                        a.frame = a.low;
                }
                a.pc += 3;
                return;
            case 13:
            case 14:
                a.x = 2*p[0];
                a.y = p[1];
                a.frame = p[2]&127;
                a.flip = p[2]>>7;
                if(op == 14)
                {
                    if(p[3] >= rooms)
                        return invalid();
                    a.room = a.room/rooms*rooms + p[3];
                    ++a.pc;
                }
                a.pc += 3;
                return;
            case 15: a.hidden = true; return;
            case 16: a.hidden = false; break;
            case 17:
            case 18:
            case 19:
            case 20:
            case 24:
            {
                // DOS compares the top left of the sub in 320 x 200 space.
                bool skip = op == 17 ? sub.x-16 <= 2*p[0] :
                            op == 18 ? sub.x-16 >= 2*p[0] :
                            op == 19 ? sub.y+3 <= p[0] :
                            op == 20 ? sub.y+3 >= p[0] : !(flags & (1u << p[0]));
                ++a.pc;
                if(skip)
                {
                    // Operand lengths from the interpreter's skip table.
                    static constexpr uint8_t lengths[] = {
                        0,2,2,0,4,4,4,1,1,1,2,1,3,3,4,0,0,1,1,1,1,1,1,1,1
                    };
                    if(p[1] >= sizeof(lengths))
                        return invalid();
                    a.pc += 1+lengths[p[1]];
                }
                break;
            }
            case 22: flags |= 1u << p[0]; ++a.pc; break;
            case 23: flags &= ~(1u << p[0]); ++a.pc; break;
            default: return invalid();
            }
        }
        invalid();
    }

    void invalid() { valid = false; }

public:
    int8_t cues[3] = {-1, -1, -1};
    Actor actors[29] = {};
    bool valid = true;

    int count() const { return program[0]; }
    bool recovered() const { return (flags & 0x8000) != 0; }

    void load(int level)
    {
        program = programs_bin + 3000*sector_index(level);
        for(auto& cue : cues)
            cue = -1;
        flags = 0;
        valid = count() <= 29;
        for(int i = 0; valid && i < count(); ++i)
        {
            auto p = program+1+i*34;
            Actor& a = actors[i];
            a = {};
            a.paused = p[0];
            a.hidden = p[1];
            a.room = p[2]+level*rooms;
            a.x = word(p+3);
            a.y = word(p+5);
            a.frame = p[7];
            a.flip = p[8];
            a.low = p[9];
            a.high = p[10];
            a.contact = int8_t(p[15]);
            a.pc = word(p+16);
        }
    }

    void launch(const Sub& sub, bool reserve_launch)
    {
        load(sub.sector());
        // The dock departure animates the opening room for 29 steps,
        // then updates once under the instructions on a new dive.
        // The instructions do not appear on a return to the same dock.
        if(!assisted && !sub.number())
            for(int i = 0; i < (reserve_launch ? 29 : 30); ++i)
                advance(sub);
    }

    // Assisted steering keeps horizontal aim, the continuous hit sweep
    // and its forgiving stun duration. The two slots are shared by both modes.
    void assist_shot(InkShot& shot, int room)
    {
        if(!shot.flying())
            return;
        for(int step = 0; step < 12; ++step)
        {
            shot.x += shot.direction < 3 ? -1 : 1;
            if(shot.x < 0 || shot.x >= width || solid(room, shot.x/8, shot.y/8))
            {
                shot.frame = 1;
                return;
            }
            for(int i = 0; i < count(); ++i)
            {
                auto& a = actors[i];
                if(a.room == room && !a.hidden && !a.interrupted && !a.hold && a.hostile() &&
                   a.overlaps(shot.x+6, shot.y+14, shot.x+11, shot.y+19))
                {
                    a.hold = expert && room >= deliveries*rooms ? 12 : 65;
                    shot.frame = 1;
                    return;
                }
            }
        }
    }

    // Actors move first, test the sub, then test the *previous* pellet
    // positions. Newly launched ink cannot hit until the next step.
    int interact(const Sub& sub, Ink& ink, bool tank_taken)
    {
        int contact = -1;
        for(int i = 0; i < count(); ++i)
        {
            auto& a = actors[i];
            if(a.room != sub.room || a.hidden || a.interrupted || a.hold || (a.tank() && tank_taken))
                continue;
            const auto* record = program+1+i*34;
            if(a.meets(sub))
            {
                if(contact < 0 || a.tank())
                    contact = i;
                if(!assisted)
                    a.react(word(record+11));
                continue;
            }
            if(assisted)
                continue;
            for(auto& shot : ink.shots)
                if(shot.flying() && a.overlaps(shot.x+4, shot.y+12, shot.x+11, shot.y+19))
                {
                    a.react(word(record+13));
                    shot.frame = 1;
                    break;
                }
        }
        return contact;
    }

    void advance(const Sub& sub)
    {
        for(auto& cue : cues)
            cue = -1;
        for(int i = 0; valid && i < count(); ++i)
        {
            auto& a = actors[i];
            if(a.room == sub.room || a.interrupted)
            {
                tick(a, sub);
                static constexpr int limit[] = {46, 44, 42, 44, 53, 50};
                if(a.frame >= (expert && sub.finale() ? 45 : limit[a.room/(3*rooms)]) || a.shape()[2] == 0)
                    invalid();
            }
        }
    }
};
}
#endif

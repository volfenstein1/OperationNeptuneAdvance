#ifndef REEF_INK_H
#define REEF_INK_H

#include "sector.h"

namespace reef
{
// Coordinates are the pellet center in room space. DOS stores the upper
// left of an 8x8 sprite on the full VGA screen, i.e. (x+4, y+12).
struct InkShot
{
    int x = 0, y = 0, direction = 0, frame = -1;

    bool active() const { return frame >= 0; }
    int image() const { return frame > 0 ? frame-1 : frame; }
    bool flying() const { return frame == 0; }

    void launch(const Sub& sub, int pose)
    {
        // ON.EXE 0xd8a5, DS:14c2..14dc. Only the bow-on pose splashes
        // immediately. The two intermediate turning poses still fire.
        static constexpr int8_t muzzle_x[] = {-18,-20,-20,-20,0,18,18,16,16};
        static constexpr int8_t muzzle_y[] = {4,-2,-1,-1,-1,-1,-1,-2,4};
        static constexpr uint8_t directions[] = {0,1,2,2,3,4,4,5,6};
        x = sub.x + muzzle_x[pose];
        y = sub.y + muzzle_y[pose];
        direction = directions[pose];
        if(assisted)
            x = sub.x + (pose < 4 ? -18 : 18);
        frame = direction == 3 ? 1 : 0;
    }

    // A hit by an actor or a rock enters frame 1 before drawing that tick.
    // The third image still occupies a slot until the following update.
    void advance(int room)
    {
        if(!flying())
            return;
        static constexpr int8_t dx[] = {-4,-4,-4,0,4,4,4};
        static constexpr int8_t dy[] = {1,-1,0,0,0,-1,1};
        for(int i = 0; i < 3; ++i)
        {
            x += dx[direction];
            y += dy[direction];
            if(x <= -4 || x >= width+4 || y <= -4 || y >= height+4)
            {
                frame = -1;
                break;
            }
            int col = x < width ? x/8 : columns-1;
            int row = y < height ? y/8 : rows-1;
            if(solid(room, col, row))
            {
                frame = 1;
                break;
            }
        }
    }
};

struct Ink
{
    InkShot shots[2];

    // Reserve a free slot before aging the previous tick's splashes.
    int launch(const Sub& sub, int pose, bool fire, int available)
    {
        int cue = -1;
        for(auto& shot : shots)
        {
            if(shot.active())
                continue;
            if(fire)
            {
                if(available)
                {
                    shot.launch(sub, pose);
                    cue = 24;
                }
                else
                    cue = 30;
            }
            break;
        }
        return cue;
    }

    void age()
    {
        for(auto& shot : shots)
        {
            if(shot.frame > 0)
                shot.frame = shot.frame == 4 ? -1 : shot.frame+1;
        }
    }

    int step(const Sub& sub, int pose, bool fire, int available)
    {
        int cue = launch(sub, pose, fire, available);
        for(auto& shot : shots)
            shot.advance(sub.room);
        age();
        return cue;
    }
};
}
#endif

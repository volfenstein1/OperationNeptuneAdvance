#include "swim_motion.h"
#include <cassert>

int main()
{
    reef::Clock clock;
    int updates = 0;
    for(int frame = 1; frame <= 1000000; ++frame)
    {
        updates += clock.advance();
        if(frame < 1000 || frame % 1000 == 0)
            assert(updates == (1193182LL*280896*frame)/(6LL*16384*16777216));
    }

    // The two DOSBox recordings move 50 pixels right and 64 pixels up,
    // including the coast after the key is released.
    reef::Axis east, up;
    int x_total = 0, y_total = 0;
    for(int t = 0; t < 25; ++t)
    {
        x_total = (x_total + east.dos_step(t < 8, true, 0)) & ~1;
        y_total += up.dos_step(t < 7 ? -1 : 0, false, 0);
    }
    assert(x_total == 50 && y_total == -64);
    assert(!east.throttle && !up.throttle);
    reef::Axis x, y;
    for(int t = 0; t < 15; ++t)
    {
        x.dos_step(-1, true, 0);
        y.dos_step(1, false, 0);
    }
    assert(x.throttle == -64 && y.throttle == 48);
    assert(x.dos_step(1, true, 0) == -8 && x.throttle == -58);
    assert(y.dos_step(-1, false, 0) == 5 && y.throttle == 42);
    assert(x.dos_step(-1, true, 16) == -6 && x.throttle == -48);
    assert(y.dos_step(1, false, 16) == 6 && y.throttle == 48);

    constexpr int dirs[8][2] = {{-1,-1},{0,-1},{1,-1},{-1,0},{1,0},{-1,1},{0,1},{1,1}};
    for(int tile = 0; tile < 256; ++tile)
    {
        const auto flow = reef::Flow::decode(tile);
        int strength = tile < 128 ? 0 : (1 + (tile/8)%8)*2;
        assert(flow.x == dirs[tile%8][0]*strength);
        assert(flow.y == dirs[tile%8][1]*strength);
    }

    // Straight motion from rest in the two measured directions, then release.
    const int climb[] = {1,2,3,3,4,5,6,5,5,5,4,4,3,3,3,2,2,2,1,1,0};
    const int swim[] = {2,2,2,4,4,6,4,4,4,4,4,2,2,2,2,2,0};
    for(int sign = -1; sign <= 1; sign += 2)
    {
        reef::Axis x, y;
        int step = 0;
        for(int pixels : climb)
            assert(y.assisted_step(step++ < 7 ? sign : 0, false) == pixels*sign);
        step = 0;
        for(int pixels : swim)
            assert(x.assisted_step(step++ < 6 ? sign : 0, true) == pixels*sign);
    }
}

#ifndef REEF_ROOM_ART_H
#define REEF_ROOM_ART_H

#include "bn_regular_bg_map_ptr.h"
#include "bn_regular_bg_tiles_ptr.h"
#include "bn_optional.h"

namespace reef::room_art
{
    // One visible background and one candidate for the next crossing.
    bool prepare(int room);
    void prepare_launches();

    class Surface
    {
    public:
        explicit Surface(int room);
        const bn::regular_bg_map_ptr& map() const { return cells; }
        void change(int room, bool was_visible);
        void settle();

    private:
        bn::regular_bg_tiles_ptr tiles;
        bn::regular_bg_map_ptr cells;
        bn::optional<bn::regular_bg_tiles_ptr> staging;
    };
}
#endif

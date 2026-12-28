#ifndef REEF_FOES_H
#define REEF_FOES_H

#include "bn_sprite_ptr.h"
#include "../generated/actor_items.h"
#include "bn_sprite_items_snapper_tail.h"
#include "bn_sprite_items_artifact_beam_tail.h"
#include "bn_optional.h"
#include "patrol.h"

namespace reef
{
class Foe
{
    const bn::sprite_item& tail_art() const
    {
        return expert && actor.room == final_room() ? bn::sprite_items::artifact_beam_tail :
                                                     bn::sprite_items::snapper_tail;
    }
    Actor& actor;
    bn::sprite_ptr sprite;
    bn::optional<bn::sprite_ptr> tail;
    int drawn_group = -1;
    int drawn_frame = -1;

public:
    explicit Foe(Actor& state) :
        actor(state), sprite(art[state.shape()[0]]->create_sprite(0, 0))
    {
        drawn_group = actor.shape()[0];
        sprite.set_bg_priority(2);
    }

    bool source() const
    {
        // Keep the contact frame until the reaction script runs.
        return (assisted || !actor.interrupted) && actor.room == final_room() &&
               actor.frame >= 35 && actor.frame < (expert ? 37 : 40);
    }
    bool tank() const { return actor.tank() && (assisted || !actor.interrupted); }
    void draw(int left, bool swimming, bool& reorder)
    {
        auto shape = actor.shape();
        bool visible = swimming && !actor.hidden && (!actor.hold || actor.hold % 6 < 3);
        // A wide actor can temporarily become a single ink cloud.
        bool wide = art[shape[0]] == &bn::sprite_items::snapper ||
                    art[shape[0]] == &bn::sprite_items::artifact_beam;
        // A room can be re-entered while its wide actor is still a cloud.
        if(wide && !tail)
        {
            tail = tail_art().create_sprite(0, 0);
            tail->set_bg_priority(2);
            reorder = true;
        }
        // DOS draws in actor order. A newly allocated right half must
        // stay behind both halves of every later actor in this room.
        if(reorder || drawn_frame < 0)
        {
            sprite.put_above();
            if(tail)
                tail->put_above();
        }
        int x = actor.x-8+shape[2]-left-120, y = actor.y-16+shape[3]-80;
        int shift = wide ? (actor.flip ? -32 : 32) : 0;
        sprite.set_visible(visible);
        sprite.set_position(x-shift, y);
        sprite.set_horizontal_flip(actor.flip);
        if(tail)
        {
            tail->set_visible(visible && wide);
            tail->set_position(x+shift, y);
            tail->set_horizontal_flip(actor.flip);
        }
        if(drawn_frame != actor.frame)
        {
            if(drawn_group != shape[0])
            {
                drawn_group = shape[0];
                sprite.set_item(*art[drawn_group], shape[1]);
            }
            else
                sprite.set_tiles(art[drawn_group]->tiles_item(), shape[1]);
            if(tail && wide)
                tail->set_tiles(tail_art().tiles_item(), shape[1]);
            drawn_frame = actor.frame;
        }
    }
};
}
#endif

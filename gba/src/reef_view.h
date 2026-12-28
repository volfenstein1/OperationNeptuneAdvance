#ifndef REEF_VIEW_H
#define REEF_VIEW_H

#include "bn_regular_bg_ptr.h"
#include "room_art.h"
#include "bn_sprite_items_foliage.h"
#include "bn_sprite_items_foliage_short.h"
#include "bn_sprite_ptr.h"
#include "bn_optional.h"
#include "bn_vector.h"
#include "plants_bin.h"
#include "patrol.h"
#include "sector.h"

namespace reef
{
class View
{
    struct Plant
    {
        int16_t x, y;
        uint16_t first, room;
        uint8_t count, phase, height, first_narrow;
        const bn::sprite_item& art() const
        {
            return height == 32 ? bn::sprite_items::foliage_short : bn::sprite_items::foliage;
        }
    };
    static_assert(sizeof(Plant) == 12 && plants_bin_size % sizeof(Plant) == 0);
    struct Layer
    {
        Plant plant;
        bn::optional<bn::sprite_ptr> sprite;
        int frame;
        int erased = 31;

        // The narrow frond leaves five scanlines of the previous wide
        // image behind. Drawing any sprite over this rim replaces it.
        void erase(int x, int y, int w, int h)
        {
            if(x <= plant.x+5 && x+w > plant.x+4)
            {
                constexpr int rim_rows[] = {-4, 3, 4, 5, 6};
                for(int i = 0; i < 5; ++i)
                    if(unsigned(plant.y+rim_rows[i]-y) < unsigned(h))
                        erased |= 1 << i;
            }
        }
    };
    room_art::Surface surface{room_index(0)};
    bn::regular_bg_ptr background = bn::regular_bg_ptr::create(surface.map());
    bool was_visible = false;
    bn::vector<Layer, 13> plants;
    int current_room = room_index(0);
    bool loaded = false;

public:
    View() { background.set_priority(3); }

    void begin_frame()
    {
        surface.settle();
        was_visible = background.visible();
    }

    // Upload the next dock behind the station screen. This keeps a
    // large background DMA out of the first visible frame of the dive.
    void prepare_launch(int room)
    {
        if(room != current_room && room_art::prepare(room))
        {
            surface.change(room, was_visible);
            current_room = room;
        }
    }

    // Release the previous room before allocating any new actor tiles.
    void release_plants()
    {
        plants.clear();
        loaded = false;
    }

    // Make room for menus and worked answers in Sea Forest. Keep
    // the frond phase and overdraw mask, only relinquish the OBJ tiles.
    void suspend_plants()
    {
        for(auto& layer : plants)
            layer.sprite.reset();
    }

    void set_visible(bool show)
    {
        background.set_visible(show);
        for(auto& layer : plants)
        {
            if(show && !layer.sprite)
            {
                layer.sprite = layer.plant.art().create_sprite(0, 0, layer.frame);
                layer.sprite->set_bg_priority(1);
                layer.sprite->put_above();
            }
            if(layer.sprite)
                layer.sprite->set_visible(show);
        }
    }

    // DOS restores 29 lines under the previous hull at 0xcaf4.
    void restore_hull(const Sub& sub)
    {
        for(auto& layer : plants)
            if(layer.plant.first_narrow)
                layer.erase(sub.x-24, sub.y-13, 48, 29);
    }

    void restore_background()
    {
        for(auto& layer : plants)
            layer.erased = 31;
    }

    void move(const Sub& sub, int left, int tick, bool draw_sub, const Patrols& patrols)
    {
        if(!loaded)
        {
            int room = room_index(sub.room);
            loaded = true;
            if(room != current_room)
                surface.change(room, was_visible);
            current_room = room;
            // Records are sorted by room. Only copy this room's sprites.
            unsigned lo = 0, hi = plants_bin_size/sizeof(Plant);
            while(lo < hi)
            {
                unsigned mid = (lo+hi)/2;
                auto record = plants_bin+mid*sizeof(Plant);
                if(record[6]+256*record[7] < room)
                    lo = mid+1;
                else
                    hi = mid;
            }
            for(unsigned i = lo*sizeof(Plant); i < plants_bin_size; i += sizeof(Plant))
            {
                Plant p;
                __builtin_memcpy(&p, plants_bin + i, sizeof(Plant));
                if(p.room != room)
                    break;
                auto spr = p.art().create_sprite(0, 0, p.first);
                spr.set_bg_priority(1);
                // DOS draws overlapping foreground records in file order.
                spr.put_above();
                plants.push_back({p, bn::move(spr), p.first});
            }
        }
        background.set_position(136-left, 48);
        for(auto& layer : plants)
        {
            layer.sprite->set_visible(tick >= 0);
            if(tick < 0)
                continue;
            const auto& p = layer.plant;
            layer.sprite->set_position(p.x-left-120, p.y-80);
            int frame = p.first + (p.count > 1 ? (tick+p.phase) % p.count : 0);
            if(p.first_narrow)
            {
                if(frame < p.first+p.first_narrow)
                    layer.erased = 0;
                else
                {
                    // All eight hull records are 48 by 27. The blink
                    // at 0xcb91 suppresses this write, including the rim.
                    if(draw_sub)
                        layer.erase(sub.x-24, sub.y-13, 48, 27);
                    for(int i = 0; i < patrols.count() && layer.erased != 31; ++i)
                    {
                        const auto& actor = patrols.actors[i];
                        if(actor.room == sub.room && !actor.hidden)
                        {
                            auto shape = actor.shape();
                            layer.erase(actor.x-8, actor.y-16, 2*shape[2], 2*shape[3]);
                        }
                    }
                    if(layer.erased)
                        frame = p.first+p.count+layer.erased-1;
                }
            }
            if(frame != layer.frame)
            {
                layer.sprite->set_tiles(p.art().tiles_item(), frame);
                layer.frame = frame;
            }
        }
    }
};
}
#endif

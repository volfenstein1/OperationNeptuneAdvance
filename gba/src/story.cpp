#include "bn_math.h"
#include "bn_bg_palettes.h"
#include "bn_color.h"
#include "bn_sprite_ptr.h"
#include "bn_vector.h"
#include "story.h"
#include "file_menu.h"
#include "room_art.h"
#include "ui.h"
#include "settings.h"
#include "player_guide.h"
#include "reef_audio.h"
#include "progress.h"
#include "bn_core.h"
#include "bn_keypad.h"
#include "bn_sram.h"
#include "bn_regular_bg_ptr.h"
#include "bn_sprite_text_generator.h"
#include "bn_regular_bg_items_title_sea.h"
#include "bn_regular_bg_items_brief_sea.h"
#include "bn_regular_bg_tiles_ptr.h"
#include "bn_regular_bg_map_ptr.h"
#include "bn_bg_palette_item.h"
#include "bn_bg_palette_ptr.h"
#include "v15_bin.h"
#include "e15_bin.h"
#include "intro_bin.h"
#include "bn_regular_bg_items_radar.h"
#include "bn_regular_bg_items_debrief.h"
#include "bn_sprite_items_trail_dot.h"
#include "bn_sprite_items_signal.h"
#include "bn_string.h"

namespace reef
{
namespace
{
enum class Tune { radar, approach, ship, logo, voyager, recovery, silent };

// Use the same seekable score channel as the dive. The PIT clock keeps
// advancing under mute, including changes to the Expert instrumentation.
Tune tune = Tune::silent;
int phrase = 0;

void seek_tune(bool change)
{
    if(tune == Tune::silent || (sound::muted & 1))
        return;
    int id;
    switch(tune)
    {
    case Tune::recovery: id = sound::endings[sound::recovery_order[phrase]].id(); break;
    case Tune::voyager:
    case Tune::ship: id = sound::endings[0].id(); break;
    case Tune::approach: id = sound::opening[1].id(); break;
    case Tune::logo: id = sound::opening[2].id(); break;
    default: id = sound::opening[0].id(); break;
    }
    sound::reef_score_seek(id, sound::sample(sound::phase), change);
}

void start_tune(Tune next)
{
    sound::stop();
    if(next != Tune::ship || tune != Tune::approach)
        sound::phase = 0;
    tune = next;
    phrase = 0;
    seek_tune(true);
}

void advance_score()
{
    sound::advance_loop();
    if(tune == Tune::silent)
        return;
    unsigned ticks = tune == Tune::recovery ? sound::ending_periods[1] :
                     tune == Tune::radar ? sound::opening_periods[0] :
                     tune == Tune::logo ? sound::opening_periods[2] : sound::ending_periods[0];
    unsigned period = ticks << 16;
    sound::phase += sound::elapsed();
    bool wrap = sound::phase >= period;
    if(wrap)
    {
        sound::phase %= period;
        if(tune == Tune::logo)
            start_tune(Tune::silent);
        if(tune == Tune::recovery)
        {
            constexpr int count = sizeof(sound::recovery_order) / sizeof(sound::recovery_order[0]);
            phrase = (phrase + 1) % count;
        }
    }
    seek_tune(wrap);
}

void story_update()
{
    bn::core::update();
    advance_score();
}

struct Panel
{
    bn::sprite_text_generator font{ui::body_font};
    bn::vector<bn::sprite_ptr, 80> labels;

    Panel()
    {
        font.set_center_alignment();
        font.set_bg_priority(0);
    }

    void line(int y, const char* value)
    {
        if(*value)
            font.generate(0, y, value, labels);
    }

    void page(int index, int top, int spacing)
    {
        labels.clear();
        for(int i = 0; i < 9; ++i)
            line(top+i*spacing, story_line(index, i));
    }
};

void change_settings()
{
    Settings settings;
    bool closed;
    do
    {
        bn::core::update();
        closed = settings.done();
        advance_score();
    }
    while(!closed);
}

void options(bn::regular_bg_ptr& bg, Panel& panel)
{
    bg.set_visible(false);
    for(auto& sprite : panel.labels)
        sprite.set_visible(false);
    change_settings();
    bg.set_visible(true);
    for(auto& sprite : panel.labels)
        sprite.set_visible(true);
}

void briefing_pages(int first, int end, bool launch = false)
{
    auto bg = (first == 6 ? bn::regular_bg_items::brief_sea :
                               bn::regular_bg_items::debrief).create_bg(0, 0);
    Panel panel;
    for(int page = first; page < end; ++page)
    {
        panel.page(page, first == 6 ? -31 : -2, first == 6 ? 11 : 9);
        ui::begin();
        if(first == 6)
        {
            ui::print(22,24,"MISSION BRIEFING",ui::cyan,1,true);
            bn::string<8> counter = bn::to_string<1>(page-5);
            counter += " / 6";
            ui::print(189,24,counter,ui::gold);
            ui::box(22,36,196,1,ui::edge);
        }
        else
            ui::center(120,54,reading::heading,ui::gold,1,true);
        ui::action(27,126,"A",page == end-1 ? (launch ? "Dive" : "Done") : "Next",ui::gold);
        ui::action(88,126,"START","Skip");
        ui::arrow(168,131,3,ui::cyan);
        ui::print(177,128,"Settings",ui::ice);
        ui::finish(panel.labels,true);
        if(first == 42)
        {
            constexpr int letters[] = {147, 140, 117};
            sound::repeat(28, 2, 2*letters[page-42]);
        }
        do
        {
            story_update();
            if(bn::keypad::down_pressed())
            {
                options(bg,panel);
                story_update();
            }
            if(bn::keypad::start_pressed())
                return;
        }
        while(!bn::keypad::a_pressed());
    }
}

// 240 x 144 indexed cutscenes. Two 32-byte GBA tiles per VGA cell.
// The table stores only changed cells, measured at 40 ms intervals.
bool sequence(const uint8_t* data, const char* caption, Tune scene)
{
    auto header = reinterpret_cast<const uint32_t*>(data);
    int frames = header[0];
    auto colors = reinterpret_cast<const bn::color*>(data+8);
    auto dictionary = reinterpret_cast<const bn::tile*>(data+520);
    auto changes = reinterpret_cast<const uint16_t*>(dictionary + 2*header[1]);
    auto tiles = bn::regular_bg_tiles_ptr::allocate(1082, bn::bpp_mode::BPP_8, false);
    auto palette = bn::bg_palette_item(bn::span<const bn::color>(colors,256),bn::bpp_mode::BPP_8).create_palette();
    auto map = bn::regular_bg_map_ptr::allocate(bn::size(32,32), tiles, palette);
    auto cells = *map.vram();
    auto pixels = *tiles.vram();
    pixels[1080] = pixels[1081] = bn::tile{};
    for(int i = 0; i < 1024; ++i)
        cells[i] = i/32 < 18 && i%32 < 30 ? (i/32)*30+i%32 : 540;
    auto bg = bn::regular_bg_ptr::create(8,48,map);
    Panel panel;
    panel.line(72, caption);
    sound::cancel_loop();
    start_tune(scene);
    int phase = 0;
    for(int frame = 0; frame < frames; ++frame)
    {
        // Relative to the first 25 Hz frame, observed in the DOS driver.
        if(scene == Tune::recovery && frame == 1182)
        {
            // The last crew member is now in place. Make the option to
            // proceed during the closing hold explicit.
            panel.labels.clear();
            panel.line(72, "ARTIFACT RECOVERED     A  Continue");
        }
        if(scene == Tune::voyager)
        {
            if(frame == 43)
                sound::play(44);
            if(frame == 55)
                sound::repeat(45, 206);
            if(frame == 257)
                sound::cancel_loop();
        }
        if(scene == Tune::ship)
        {
            if(frame == 299)
                sound::play(43);
            if(frame == 671 || frame == 755 || frame == 847)
                start_tune(Tune::logo);
            if(frame == 940)
                start_tune(Tune::radar);
        }
        while(changes[0] != 65535)
        {
            int target = changes[0]*2;
            int source = changes[1]*2;
            pixels[target] = dictionary[source];
            pixels[target+1] = dictionary[source+1];
            changes += 2;
        }
        changes += 2;
        // 59.7275 Hz display, 25 Hz source. Never round each hold independently.
        phase += 597275;
        while(phase >= 250000)
        {
            phase -= 250000;
            story_update();
            if(bn::keypad::down_pressed())
            {
                options(bg,panel);
                story_update();
            }
            if(bn::keypad::start_pressed())
                return false;
            if(bn::keypad::a_pressed())
                return true;
        }
    }
    return true;
}

void briefing(bool launch)
{
    {
        auto bg = bn::regular_bg_items::radar.create_bg(8, 48);
        // Trace of the capsule over the Pacific, in 25 Hz VGA samples.
        struct Point { int frame, x, y; };
        static constexpr Point path[] = {
            {43,288,50}, {81,282,46}, {119,276,43}, {157,268,41}, {192,260,40},
            {230,252,40}, {268,244,40}, {307,234,40}, {346,224,40}, {382,214,41},
            {419,204,42}, {457,194,45}, {496,184,48}, {534,174,52}, {571,166,58},
            {609,158,64}, {648,150,70}, {685,142,76}, {723,134,82}, {759,126,91}, {797,118,101}
        };
        bn::vector<bn::sprite_ptr,21> trail;
        auto signal = bn::sprite_items::signal.create_sprite(-29, -6);
        signal.set_visible(false);
        Panel panel;
        start_tune(Tune::radar);
        constexpr static bn::color alert_colors[16] = {
            {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, ui::colors[ui::gold], {}
        };
        for(int page = 0; page < 6; ++page)
        {
            panel.font.set_palette_item(bn::sprite_palette_item(alert_colors,bn::bpp_mode::BPP_4));
            panel.page(page,30,10);
            panel.font.set_palette_item(ui::palette);
            panel.line(73, page == 5 ? "A Watch ship    Start Skip    Down Settings" :
                                      "A Next    Start Skip    Down Settings");
            static constexpr int boundaries[] = {7,278,460,640,817,951,1107};
            // Character sounds run at three timer interrupts per glyph.
            static constexpr int typing[] = {95,279,462,641,819,952};
            static constexpr int letters[] = {95,94,91,89,46,55};
            int typed = 0;
            bn::optional<bn::sound_handle> key;
            int hold = (boundaries[page+1]-boundaries[page])*5973/2500;
            for(int t = 0; t < hold; ++t)
            {
                int sample = boundaries[page] + t*2500/5973;
                if(sample >= 820 && tune == Tune::radar)
                {
                    start_tune(Tune::approach);
                    sound::repeat(42, 36);
                }
                if(typed < letters[page] && t >= (typing[page]-boundaries[page])*5973/2500 + typed*246/100)
                {
                    if(key && key->active())
                        key->stop();
                    if(!(sound::muted & 2))
                        key = sound::fx[46].play_with_priority_optional(0, 0.31);
                    ++typed;
                }
                while(trail.size() < 21 && path[trail.size()].frame <= sample)
                {
                    auto point = path[trail.size()];
                    if(point.frame == sample)
                        sound::play(41);
                    trail.push_back(bn::sprite_items::trail_dot.create_sprite(
                            (point.x-160)*206/304, -78+point.y*102/156));
                }
                if(sample >= 817)
                {
                    signal.set_visible(true);
                    signal.set_tiles(bn::sprite_items::signal.tiles_item(), t/8%4);
                }
                story_update();
                if(bn::keypad::down_pressed())
                {
                    bool active = signal.visible();
                    signal.set_visible(false);
                    for(auto& dot : trail)
                        dot.set_visible(false);
                    options(bg,panel);
                    signal.set_visible(active);
                    for(auto& dot : trail)
                        dot.set_visible(true);
                    story_update();
                }
                if((sound::muted & 2) && key && key->active())
                    key->stop();
                if(bn::keypad::start_pressed())
                    return;
                if(bn::keypad::a_pressed())
                    break;
            }
        }
    }
    bn::core::update();
    // Advancing the final alert enters the movie, just like waiting for it.
    if(!sequence(intro_bin, "A Briefing    Start Skip    Down Settings", Tune::ship))
        return;
    bn::core::update();
    sound::cancel_loop();
    start_tune(Tune::radar);
    briefing_pages(6, 12, launch);
}

void title_screen()
{
    auto bg = bn::regular_bg_items::title_sea.create_bg(0, 0);
    ui::Labels labels;
    ui::title(labels);
    do
    {
        room_art::prepare_launches();
        story_update();
    }
    while(!bn::keypad::start_pressed() && !bn::keypad::a_pressed());
}

int choose_file()
{
    ui::Labels labels;
    FileMenu menu(labels);
    for(;;)
    {
        // On entry the title's Start press is already consumed. A held
        // button must never launch a file or skip the opening.
        story_update();
        switch(menu.update())
        {
        case FileMenu::Action::back:
            return -1;
        case FileMenu::Action::launch:
            return menu.selection();
        case FileMenu::Action::settings:
            labels.clear();
            change_settings();
            menu.draw();
            break;
        case FileMenu::Action::replay:
            labels.clear();
            bn::core::update();
            briefing(false);
            sound::stop_effects();
            start_tune(Tune::radar);
            menu.draw();
            break;
        default:
            break;
        }
    }
}
}

void choose_campaign()
{
    bn::bg_palettes::set_transparent_color(bn::color(0, 0, 0));
    uint8_t mode;
    bn::sram::read_offset(mode, 32);
    expert = mode == 1;
    bn::sram::read_offset(mode, 34);
    assisted = mode == 1;
    sound::restore();
    reading::restore();
    start_tune(Tune::radar);
    const bool previous = expert;
    int launch;
    do
    {
        expert = previous;
        title_screen();
        launch = choose_file();
    }
    while(launch < 0);

    Mission saved;
    if(!load_campaign(saved, launch))
    {
        bn::core::update();
        briefing(true);
        sound::stop_effects();
    }
    start_tune(Tune::silent);
    select_file(launch);
    bn::sram::write_offset(uint8_t(expert), 32);
}

void ending()
{
    if(expert)
        sequence(e15_bin, "ARTIFACT RECOVERY     Start  Skip", Tune::recovery);
    else if(sequence(v15_bin, "SUBSTANCE X     Start  Skip", Tune::voyager))
    {
        sound::cancel_loop();
        bn::core::update();
        briefing_pages(42, 45);
    }
    start_tune(Tune::silent);
    sound::stop_effects();
}
}

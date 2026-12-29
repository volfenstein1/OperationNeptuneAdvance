#include "bn_core.h"
#include "bn_timer.h"
#include "ui.h"
#include "settings.h"
#include "bn_keypad.h"
#include "bn_math.h"
#include "bn_regular_bg_ptr.h"
#include "bn_regular_bg_map_ptr.h"
#include "reef_audio.h"
#include "bn_sprite_ptr.h"
#include "bn_sprite_text_generator.h"
#include "bn_string.h"
#include "bn_vector.h"
#include "bn_regular_bg_items_console.h"
#include "bn_regular_bg_items_wheel.h"
#include "bn_regular_bg_items_keypad.h"
#include "bn_regular_bg_items_ballast.h"
#include "../generated/instruments.h"
#include "monitors.h"
#include "reef_view.h"
#include "codes_bin.h"
#include "questions_bin.h"
#include "story.h"
#include "progress.h"
#include "signals.h"
#include "bn_sprite_items_signal_lamp.h"
#include "calculator.h"
#include "flight_log_bin.h"
#include "locks_bin.h"
#include "education.h"
#include "guidance.h"
#include "player_guide.h"
#include "../generated/transmissions.h"
#include "speeds_bin.h"
#include "alerts_bin.h"
#include "bn_sprite_items_ink_splash.h"
#include "bn_sprite_items_hull_hit.h"
#include "reef_foes.h"
#include "hud.h"
#include "bn_sprite_items_canister.h"
#include "bn_sprite_items_dive_sub.h"
#include "bn_sprite_items_pellet.h"
#include "common_variable_8x8_sprite_font.h"

namespace
{
enum class Screen { swim, paused, manifest, entry, solution, recorded, log, missing, lock, accepted, assist, empty, docked, dispatch, calculator, transmission, hint, diagram, tip, guide };
static_assert(sizeof(reef::bank_messages)/sizeof(reef::Transmission) == sizeof(reef::bank_lessons)/sizeof(reef::Lesson));
static_assert(sizeof(reef::extra_messages)/sizeof(reef::Transmission)*130 + 32 == questions_bin_size);
static_assert(sizeof(reef::alert_messages)/sizeof(reef::Transmission)*8 == alerts_bin_size);
static_assert(sizeof(reef::guides::bank)/sizeof(reef::guides::Guide) == sizeof(reef::bank_lessons)/sizeof(reef::Lesson));
static_assert(sizeof(reef::guides::station)/sizeof(reef::guides::Guide)*67 == reef::education::dial_labels);
static_assert(sizeof(reef::guides::assisted_station)/sizeof(reef::guides::Guide)*67 == locks_bin_size);
static_assert(sizeof(reef::guides::extra)/sizeof(reef::guides::Guide)*130+32 == questions_bin_size);
static_assert(sizeof(reef::guides::codes)/sizeof(reef::guides::Guide)*14 == codes_bin_size);
static_assert(sizeof(reef::guides::alerts)/sizeof(reef::guides::Guide)*8 == alerts_bin_size);
static_assert(flight_log_bin_size == 2*reef::deliveries*(1+288));
static_assert(alerts_bin_size == (15+14+10)*8);
static_assert(codes_bin_size == 61*14 && locks_bin_size == 30*2*67 && speeds_bin_size == 9*8);

class Encounter : private reef::Mission
{
public:
    explicit Encounter(unsigned ticks)
    {
        const bool saved = reef::load_campaign(*this);
        // Older files keep their questions through the current voyage. A
        // results screen writes its new seed only when the next dive starts.
        if(!saved || (!question_seed && docked && finale()))
            question_seed = reef::education::new_seed(ticks, reef::last_file(), reef::expert);
        if(saved)
        {
            if(docked)
                screen = Screen::docked;
            else if(!oxygen)
                screen = Screen::empty;
        }
        else
        {
            // The opening and one-time tips question have finished. Even
            // leaving before the first pickup should now offer Resume.
            save();
        }
        message = reef::assisted && passed && !recorded;
        start_patrols();
        font.set_center_alignment();
        font.set_palette_item(ui::palette);
        font.set_bg_priority(0);
        font.set_z_order(-3);
        sub.set_bg_priority(2);
        sub.set_z_order(2);
        for(int i = 0; i < 2; ++i)
        {
            pellets[i].set_bg_priority(2);
            pellets[i].set_z_order(-2-i);
        }
        load_room();
        refresh();
    }

    bool ending = false, return_title = false;

    void update()
    {
        view.begin_frame();
        reef::sound::advance_loop();
        if(screen == Screen::swim || reef::sound::score_room >= 0)
            reef::sound::swim(room);
        if(reef::reading::enabled && tutorial())
        {
            draw_actors();
            return;
        }
        if((screen == Screen::entry || screen == Screen::solution || screen == Screen::lock ||
            screen == Screen::hint || screen == Screen::assist || screen == Screen::diagram) &&
           bn::keypad::l_pressed())
        {
            transmit(screen);
            draw_actors();
            return;
        }
        if(mistakes && bn::keypad::r_pressed() &&
           (screen == Screen::entry || screen == Screen::lock || screen == Screen::solution ||
            screen == Screen::diagram || (screen == Screen::assist && reef::assisted)))
        {
            open_hint();
            draw_actors();
            return;
        }
        if((screen == Screen::entry || screen == Screen::lock) && bn::keypad::select_pressed())
        {
            return_screen = screen;
            show(Screen::calculator);
            draw_actors();
            return;
        }
        switch(screen)
        {
        case Screen::tip:
            if(bn::keypad::a_pressed())
            {
                reef::reading::acknowledge(page);
                show(tip_return);
            }
            break;
        case Screen::guide:
            if(bn::keypad::a_pressed() || bn::keypad::b_pressed() || bn::keypad::r_pressed())
                show(Screen::paused);
            else if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
            {
                int dir = bn::keypad::left_pressed() ? -1 : 1;
                page = (page+dir+reef::reading::count)%reef::reading::count;
                refresh();
            }
            break;
        case Screen::calculator:
            use_calculator();
            break;
        case Screen::paused:
            if(bn::keypad::a_pressed() || bn::keypad::start_pressed())
                show(Screen::swim);
            else if(bn::keypad::b_pressed())
                return_title = true;
            else if(bn::keypad::r_pressed())
            {
                page = 0;
                show(Screen::guide);
            }
            else if(bn::keypad::down_pressed())
            {
                labels.clear();
                console.set_visible(false);
                {
                    reef::Settings settings;
                    bool closed;
                    do
                    {
                        bn::core::update();
                        closed = settings.done();
                        reef::sound::advance_loop();
                        if(reef::sound::score_room >= 0)
                            reef::sound::swim(room);
                    }
                    while(!closed);
                    if(settings.steering_changed)
                    {
                        signals = {};
                        message = reef::assisted && passed && !recorded;
                        horizontal = vertical = {};
                        pose = facing < 0 ? 2 : 6;
                        if(!reef::assisted)
                            x &= ~1;
                    }
                }
                refresh();
            }
            break;
        case Screen::swim:
            // Finish displaying the last swimming frame before changing
            // screens. No keypad taps from the dialog may leak into thrust.
            if(pending)
            {
                if(--pending)
                    clock.advance();
                else if(signals.remaining == 1)
                {
                    signals.remaining = 0;
                    begin_problem(signals.question != 1);
                }
                else if(full())
                    transmit(Screen::lock);
                else
                    show(Screen::missing);
                break;
            }
            if(bn::keypad::start_pressed())
            {
                show(Screen::paused);
                break;
            }
            if(bn::keypad::select_pressed())
            {
                show(Screen::manifest);
                break;
            }
            if((message || signals.remaining) && bn::keypad::b_pressed())
            {
                signals.remaining = 0;
                begin_problem(true);
                break;
            }
            fire |= bn::keypad::a_pressed();
            if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
                tap_x = bn::keypad::right_pressed() ? 1 : -1;
            if(bn::keypad::up_pressed() || bn::keypad::down_pressed())
                tap_y = bn::keypad::down_pressed() ? 1 : -1;
            if(clock.advance())
            {
                swim();
                if(screen == Screen::swim)
                    update_hud();
                tap_x = tap_y = 0;
                fire = false;
            }
            else
            {
                // Prepare the next background between swimming updates.
                int next = -1;
                if(x < 16 || x >= reef::width-16)
                    next = reef::neighbor(room, x < 16 ? reef::west : reef::east);
                if(next < 0 && (y < 16 || y >= reef::height-16))
                    next = reef::neighbor(room, y < 16 ? reef::north : reef::south);
                if(next >= 0)
                    reef::room_art::prepare(reef::room_index(next));
            }
            break;
        case Screen::transmission:
            if(bn::keypad::a_pressed() || bn::keypad::l_pressed())
            {
                if(return_screen == Screen::lock && stage < 0)
                    start_lock(0);
                else
                    show(return_screen);
            }
            else if(return_screen == Screen::entry && lesson && !lesson->weights)
                reef::monitors::prepare(*lesson);
            break;
        case Screen::entry:
            enter_answer();
            break;
        case Screen::hint:
            if(bn::keypad::a_pressed() || bn::keypad::r_pressed() || bn::keypad::b_pressed())
                show(hint_return);
            break;
        case Screen::diagram:
        case Screen::solution:
            if(bn::keypad::a_pressed())
                solve_problem();
            else if(bn::keypad::b_pressed() && lesson)
                show(screen == Screen::diagram ? Screen::solution : Screen::diagram);
            break;
        case Screen::manifest:
        case Screen::missing:
            if(bn::keypad::b_pressed() && log_count())
                open_log();
            else if(bn::keypad::a_pressed() || bn::keypad::select_pressed())
                show(Screen::swim);
            break;
        case Screen::log:
            if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
            {
                int pos = 0;
                while(log_order[pos] != log_page)
                    ++pos;
                int dir = bn::keypad::left_pressed() ? -1 : 1;
                log_page = log_order[(pos+dir+log_count())%log_count()];
                refresh();
            }
            else if(bn::keypad::a_pressed() || bn::keypad::b_pressed())
                show(docked ? Screen::docked : Screen::swim);
            break;
        case Screen::recorded:
            if(bn::keypad::a_pressed() || bn::keypad::b_pressed())
                show(Screen::swim);
            break;
        case Screen::lock:
            turn_lock();
            break;
        case Screen::accepted:
            if(bn::keypad::a_pressed())
                start_lock(1);
            break;
        case Screen::assist:
            if(bn::keypad::a_pressed())
                accept_lock();
            break;
        case Screen::dispatch:
            if(bn::keypad::a_pressed() || bn::keypad::b_pressed())
                show(Screen::docked);
            break;
        case Screen::empty:
        case Screen::docked:
            if(bn::keypad::select_pressed())
                return_title = true;
            else if(bn::keypad::start_pressed())
                restart();
            else if(docked && !finale() && bn::keypad::a_pressed())
                show(Screen::dispatch);
            else if(docked && bn::keypad::b_pressed())
                open_log();
            else
            {
                int next = docked ? (sector()+1)%reef::sectors : sector();
                bool checkpoint = !docked && !finale() && reserves && halfway();
                view.prepare_launch(reef::room_index(next*reef::rooms + (checkpoint ? 6 : 0)));
            }
            break;
        default:
            break;
        }
        draw_actors();
    }

private:
    // Reserve the room's character base at block zero, then pin both
    // console blocks so that swimming always leaves eight contiguous blocks.
    reef::View view;
    bn::regular_bg_ptr console = bn::regular_bg_items::console.create_bg(0, 0);
    bn::regular_bg_map_ptr console_map = console.map();
    const bn::regular_bg_item* current_art = &bn::regular_bg_items::console;
    reef::Hud hud;
    reef::Patrols patrols;
    bn::vector<reef::Foe, 10> foes;
    bn::sprite_ptr sub = bn::sprite_items::dive_sub.create_sprite(0, 0);
    struct Pickup
    {
        int index;
        bn::sprite_ptr sprite;
        int frame;
    };
    bn::vector<Pickup, 3> pickups;
    reef::Ink projectiles;
    bn::sprite_ptr pellets[2] = {bn::sprite_items::pellet.create_sprite(0, 0),
                                 bn::sprite_items::pellet.create_sprite(0, 0)};
    bn::optional<bn::sprite_ptr> splashes[2], damage, lamp;
    reef::Signals signals;
    int pending = 0;
    bn::sprite_text_generator font{common::variable_8x8_sprite_font};
    bn::vector<bn::sprite_ptr, 80> labels;
    Screen screen = Screen::swim, return_screen = Screen::entry;
    Screen hint_return = Screen::entry, tip_return = Screen::swim;
    int page = 0;
    reef::Calculator calc;
    int facing = 1;
    int previous_contact = -1;
    int grace = 0, tick = 0;
    bool last_blink = false, rescue_frame = false;
    int phase_offset = 0;
    int answer = 0, place = 1, mistakes = 0;
    bool message = false, ship_problem = false;
    const reef::Lesson* lesson = nullptr;
    const uint8_t* station_pair = nullptr;
    int weights = 0, weight_cursor = 0;
    bool negative = false;
    int log_order[reef::sectors] = {};
    int log_page = 0, stage = 0, dial = 0, timer = 0, passes = 0;
    int dial_base = 0;
    bool canvas_only = false;
    bool station_contact = false, fire = false;
    int tap_x = 0, tap_y = 0, last_sub = -1;
    reef::Clock clock;
    int room_ticks[reef::rooms] = {};
    int glint = 0;

    bool tutorial()
    {
        using namespace reef::reading;
        int tip = -1;
        if(screen == Screen::swim && !pending)
        {
            if(!(seen & (1 << movement)))
                tip = movement;
            else if(oxygen == 1 && !(seen & (1 << low_oxygen)))
                tip = low_oxygen;
            else if(message || (signals.remaining && signals.question != 1))
                tip = incoming;
        }
        else if(screen == Screen::transmission && return_screen == Screen::entry && !ship_problem)
            tip = canister;
        else if(screen == Screen::calculator)
            tip = calculator;
        else if(screen == Screen::entry && !(lesson && lesson->weights))
        {
            if(!(seen & (1 << digits)))
                tip = digits;
            else if((lesson && lesson->fraction()) || (!lesson && !ship_problem && code(6)>>8))
                tip = fractions;
        }
        if(tip < 0 || (seen & (1 << tip)))
            return false;
        page = tip;
        tip_return = screen;
        show(Screen::tip);
        return true;
    }

    void start_patrols(bool reserve_launch = false)
    {
        pending = 0;
        signals = {};
        patrols.launch(*this, reserve_launch);
        for(int& ticks : room_ticks)
            ticks = 0;
        if(rescue_frame)
        {
            // A midpoint rescue first shows only the static scenery.
            // The shared cargo blink counter survives the rescue.
            room_ticks[number()] = -1;
            return;
        }
        // The 29 dock frames start at zero. A fresh dive then shows
        // one extra frame under the instructions. The cargo counter
        // carries over when a reserve brings the sub back to the dock.
        room_ticks[number()] = !reef::assisted && !number() ? (reserve_launch ? 28 : 29) : 0;
        if(!reserve_launch)
            glint = 0;
        for(int i = 0; i < current().count; ++i)
            if(pickup_at(i).room == room && !(collected & (1 << i)))
            {
                glint = (glint + room_ticks[number()]) & 15;
                break;
            }
    }

    void load_room()
    {
        pickups.clear();
        for(int i = 0; i < current().count; ++i)
            if(pickup_at(i).room == room && !(collected & (1 << i)))
            {
                auto sprite = bn::sprite_items::canister.create_sprite(0, 0);
                sprite.set_bg_priority(2);
                sprite.set_z_order(3);
                pickups.push_back({i, bn::move(sprite), -1});
            }
        previous_contact = -1;
        projectiles = {};
        for(auto& splash : splashes)
            splash.reset();
        damage.reset();
        foes.clear();
        view.release_plants();
        for(int i = 0; i < patrols.count(); ++i)
            if(patrols.actors[i].room == room)
                foes.emplace_back(patrols.actors[i]);
    }

    void save() const
    {
        reef::save_campaign(*this);
    }

    const uint8_t* logs() const
    {
        return flight_log_bin + (reef::expert ? flight_log_bin_size/2 : 0);
    }

    void open_log()
    {
        // Open the last recovered page, but browse in numeric log order.
        log_page = log_count()-1;
        for(int i = 0; i <= log_page; ++i)
        {
            int pos = i;
            while(pos && logs()[log_order[pos-1]] > logs()[i])
            {
                log_order[pos] = log_order[pos-1];
                --pos;
            }
            log_order[pos] = i;
        }
        show(Screen::log);
    }

    void text(int y_pos, const bn::string_view& value)
    {
        if(y_pos == -55)
            ui::heading(value);
        else if((screen == Screen::log || screen == Screen::dispatch) && y_pos < 50)
        {
            bn::sprite_text_generator paragraph(ui::body_font);
            paragraph.set_center_alignment();
            paragraph.set_bg_priority(0);
            paragraph.generate(0,y_pos,value,labels);
        }
        else if(y_pos == -25 && (screen == Screen::entry || screen == Screen::diagram))
            ui::center(120,39,value,ui::white);
        else if(y_pos == -11)
            ui::center(120,56,value,ui::gold,1,ui::width(value,1,true) <= 214);
        else if(value.size() > 3 && value[1] == ' ' && value[2] == ' ' &&
                (value[0] == 'A' || value[0] == 'B'))
            ui::action(120-(ui::width(value.substr(3))+15)/2,75+y_pos,
                       value.substr(0,1),value.substr(3),value[0] == 'A' ? ui::gold : ui::ice);
        else if(value.size() > 7 && value.substr(0,7) == "Start  ")
            ui::action(120-(ui::width(value.substr(7))+38)/2,75+y_pos,"START",value.substr(7),ui::gold);
        else if(value == "Select  Title")
            ui::action(96,75+y_pos,"SEL","Title");
        else
            ui::center(120,76+y_pos,value,y_pos == 5 ? ui::gold : ui::white);
    }

    // Assisted steering has its own smaller, text-only families. Vary
    // their starting rows while retaining the original rotation and level.
    int assisted_row(int family, int index, int count) const
    {
        if(question_seed)
            index += int(reef::education::mix((unsigned(question_seed) << 16) + family) >> 16);
        return index % count;
    }

    int code_row() const
    {
        return reef::expert ? 31+assisted_row(1, dive, 30) : assisted_row(1, dive+2, 31);
    }

    int code(int index) const
    {
        int offset = code_row()*14 + index*2;
        return codes_bin[offset] + 256*codes_bin[offset+1];
    }

    int speed_row() const { return assisted_row(2, dive, 9); }
    const uint8_t* speeds() const { return speeds_bin + speed_row()*8; }
    int topic() const { return sector() < 3 ? 0 : 1+sector()%3; }
    int alert_row() const
    {
        // Step each family once per voyage so every question can appear.
        int index = dive/reef::sectors + sector();
        return topic() == 1 ? assisted_row(3, index, 15) :
               topic() == 2 ? 15+assisted_row(4, index, 14) : 29+assisted_row(5, index, 10);
    }

    int alert(int field) const
    {
        auto p = alerts_bin + alert_row()*8 + field*2;
        return p[0] + 256*p[1];
    }
    bool extended() const { return reef::expert || sector() >= 6; }

    const uint8_t* question() const
    {
        // Rotate rows within each family on successive trips.
        int family = (sector() + (reef::expert ? 4 : 2))%8;
        const auto* dir = questions_bin + 4*family;
        int row = assisted_row(6+family, dive/reef::sectors + sector()/8, dir[2]);
        return questions_bin + 32 + dir[0] + 256*dir[1] + 130*row;
    }

    const char* field(int n) const
    {
        return reinterpret_cast<const char*>(question()+32*n);
    }

    int solution() const
    {
        if(lesson)
            return lesson->value;
        if(!ship_problem)
            return code(5);
        if(extended())
            return question()[128] + 256*question()[129];
        return sector() < 3 ? speeds()[7] : alert(3);
    }
    int delivery() const { return sector() + (reef::expert ? reef::deliveries : 0); }

    const uint8_t* lock() const
    {
        return station_pair + stage*67;
    }

    bn::string<6> mark(int slot) const
    {
        if(reef::assisted)
            return bn::to_string<6>(lock()[64] + slot*lock()[65]);
        return reef::education::mark(lock()[64], slot);
    }

    void show(Screen next)
    {
        if(next == Screen::empty || next == Screen::docked ||
           next == Screen::entry || next == Screen::lock || next == Screen::transmission)
            reef::sound::stop();
        if(screen == Screen::accepted || screen == Screen::docked ||
           screen == Screen::recorded || screen == Screen::log)
            reef::sound::cancel_loop();
        if(next == Screen::empty)
            reef::sound::play(29);
        if(screen == Screen::swim)
        {
            fire = false;
            tap_x = tap_y = 0;
        }
        // Release the fronds before a question opens. The worked answer
        // can need new tiles while the diagram's tiles await the next VBlank.
        if(next == Screen::paused || next == Screen::manifest || next == Screen::missing ||
           next == Screen::entry || next == Screen::transmission || next == Screen::tip)
            view.suspend_plants();
        bool reuse_dial = (screen == Screen::lock && next == Screen::accepted) ||
                          (screen == Screen::accepted && next == Screen::lock);
        screen = next;
        const auto* art = &bn::regular_bg_items::console;
        if(next == Screen::calculator)
            art = &bn::regular_bg_items::keypad;
        else if(next == Screen::lock || next == Screen::accepted)
            art = reef::assisted ? &bn::regular_bg_items::wheel : reef::wheels[lock()[64]];
        else if(lesson && (next == Screen::entry || next == Screen::diagram))
        {
            if(lesson->weights)
                art = &bn::regular_bg_items::ballast;
            else
                art = nullptr;  // The selected record supplies a dynamic map.
        }
        if(art != current_art)
        {
            if(art == &bn::regular_bg_items::console)
                console.set_map(console_map);
            else if(art)
                console.set_item(*art);
            else
                reef::monitors::display(*lesson,console);
            current_art = art;
        }
        // Both stages cover the same panel. Keep its sprites allocated so
        // changing combinations doesn't delay the next sequence of clicks.
        if(reuse_dial)
        {
            ui::begin_edit();
            combination();
            ui::finish(labels);
            draw_dial();
        }
        else
            refresh();
    }

    const char* zone_name() const
    {
        static constexpr const char* names[] = {
            "DRAGON REEF", "FOSSIL TRENCH", "LIMESTONE RIDGE", "SEA FOREST", "HAMMERHEAD", "FINAL MISSION"
        };
        return names[sector()/3];
    }

    void manifest()
    {
        if(finale())
        {
            text(-55, "FINAL MISSION");
            text(-24, reef::expert ? "Reach the artifact in room 11." : recorded ? "Substance X secured." : "Recover Substance X in room 5.");
            text(5, reef::expert ? "Ink stuns sharks for a second." : recorded ? "Ascend to room 3." : "Avoid mutants and red shots.");
            text(29, "B  Read flight log");
            text(42, "Unlimited rescue attempts");
            text(56, "A  Resume dive");
            return;
        }
        bn::string<32> title = zone_name();
        title += "   /   SECTOR ";
        title += bn::to_string<1>(sector()%3+1);
        bool missing = screen == Screen::missing;
        if(missing)
            ui::heading(reef::reading::heading);
        else
            text(-55,title);
        // One column per room. A separate mark for each missing item keeps
        // two pickups in the same room visible even at the 240-pixel width.
        int counts[reef::rooms] = {};
        int aboard = 0;
        for(int i = 0; i < current().count; ++i)
            if(collected & (1 << i))
                ++aboard;
            else
                ++counts[pickup_at(i).room % reef::rooms];
        if(missing)
            reef::reading::paragraph(reef::reading::missing[current().count-aboard-1],32);
        else
        {
            bn::string<20> cargo = "Cargo  ";
            cargo += bn::to_string<2>(aboard);
            cargo += "/";
            cargo += bn::to_string<2>(current().count);
            ui::print(17,39,cargo,full() ? ui::green : ui::gold,1,true);
            ui::print(127,39,halfway() ? "Checkpoint  R07" : "Checkpoint  R01",ui::ice);
        }
        int offset = missing ? 25 : 0;
        int canister = (collected & 1) ? -1 : pickup_at(0).room % reef::rooms;
        for(int i = 0; i < reef::rooms; ++i)
        {
            int left = 13 + 18*i;
            bool here = i == number();
            ui::frame(left,55+offset,17,26,here ? ui::cyan : ui::blue,
                      here ? ui::cyan : ui::marine,here ? ui::blue : ui::navy);
            ui::center(left+8,60+offset,bn::to_string<2>(i+1),here ? ui::cyan : counts[i] ? ui::white : ui::ice);
            for(int j = 0; j < counts[i]; ++j)
                ui::box(left+7+4*j-2*(counts[i]-1),72+offset,3,4,
                        !j && i == canister ? ui::coral : ui::gold);
        }
        if(full())
            ui::center(120,93+offset,"Face right to dock in room 12.",ui::green);
        else
        {
            ui::frame(17,92+offset,8,8,ui::cyan,ui::cyan,ui::blue);
            ui::print(30,93+offset,"You",ui::ice);
            ui::box(69,94+offset,5,5,ui::gold);
            ui::print(79,93+offset,"Piece",ui::ice);
            if(canister >= 0)
            {
                ui::box(143,94+offset,5,5,ui::coral);
                ui::print(153,93+offset,"Canister",ui::ice);
            }
            else
                ui::print(136,93+offset,"Canister aboard",ui::green);
        }
        if(log_count())
        {
            ui::action(26,missing ? 131 : 122,"A","Resume dive",ui::gold);
            ui::action(139,missing ? 131 : 122,"B","Flight log");
        }
        else
            ui::action(82,missing ? 131 : 122,"A","Resume dive",ui::gold);
    }

    void edit_digits(int cx, int cy, int space, const char* format, int divisor)
    {
        int places = 0, punctuation = 0;
        for(auto ptr = format; *ptr; ++ptr)
            if(*ptr == '#')
                ++places;
            else
                punctuation += *ptr == ' ' ? 4 : 7;
        int spacing = bn::min(15, (space-punctuation)/places);
        int zoom = spacing >= 13 ? 2 : 1;
        int height = zoom == 2 ? 20 : 16;
        int x0 = cx-(places*spacing+punctuation)/2;
        for(auto ptr = format; *ptr; ++ptr)
        {
            if(*ptr != '#')
            {
                if(*ptr != ' ')
                {
                    if(*ptr == '-')
                        ui::box(x0,cy-3,7,8,cx == 200 ? ui::navy : ui::black);
                    char symbol[2] = { *ptr == '-' && !negative ? '+' : *ptr, 0 };
                    ui::center(x0+3,cy-3+(*ptr == '.' && zoom == 2 ? 3 : 0),symbol,ui::white);
                }
                x0 += *ptr == ' ' ? 4 : 7;
                continue;
            }
            bool focus = place == divisor;
            ui::frame(x0,cy-height/2,spacing-1,height,focus ? ui::white : ui::blue,
                      focus ? ui::rim : ui::edge,focus ? ui::gold : ui::marine);
            char number[2] = { char('0'+answer/divisor%10), 0 };
            ui::center(x0+(spacing-1)/2,cy-(zoom == 2 ? 7 : 3),number,
                       focus ? ui::ink : ui::white,zoom,zoom == 1 && spacing >= 10);
            divisor /= 10;
            x0 += spacing;
        }
    }

    void monitor_frame(const char* header, int color)
    {
        // The entire 160 x 144 DOS diagram remains available to the player.
        ui::box(160,0,80,144,ui::navy);
        ui::box(160,0,1,144,ui::edge);
        ui::box(166,16,68,1,ui::edge);
        ui::box(166,16,12,1,color);
        ui::center(200,5,header,color,1,true);
        ui::frame(0,144,240,16,ui::edge,ui::black,ui::navy);
    }

    void instrument_digits()
    {
        edit_digits(200,124,74,lesson->format,lesson->limit());
    }

    void panel_digits()
    {
        if(solution() > 99)
            edit_digits(120,86,145,"####",1000);
        else
            edit_digits(120,86,145,"##",10);
    }

    void redraw_answer()
    {
        ui::begin_edit();
        if(lesson)
            instrument_digits();
        else
            panel_digits();
        ui::finish(labels);
    }

    void answer_controls(int top, bool sign)
    {
        if(top == 127)  // Full-width keypad. Diagrams have their own side panel.
        {
            ui::action(mistakes ? 64 : 94,100,"L","Message",ui::cyan);
            if(mistakes)
            {
                ui::action(137,100,"R","Hint",ui::gold);
                ui::center(120,114,"Oxygen -1. Try again.",ui::coral);
            }
        }
        ui::action(sign ? 7 : 10,top,"START","Submit",ui::gold);
        if(sign)
            ui::action(87,top,"A","Sign");
        ui::action(sign ? 139 : 113,top,"SEL","Calc");
        ui::oxygen_gauge(198,top+1,oxygen);
    }

    void solution_controls(int top)
    {
        ui::action(8,top,"A","Accept",ui::gold);
        ui::action(65,top,"B","Steps",ui::ice);
        ui::action(119,top,"L","Message",ui::cyan);
        ui::action(191,top,"R","Hint",ui::gold);
    }

    void instrument_problem()
    {
        bool solved = screen == Screen::diagram;
        monitor_frame(solved ? "SOLUTION" : mistakes ? "TRY AGAIN" : "QUESTION",
                      solved ? ui::green : mistakes ? ui::coral : ui::cyan);
        int next = ui::wrap(166,23,68,lesson->prompt,ui::white);
        ui::box(168,next+3,64,1,ui::blue);
        if(solved)
        {
            next = ui::wrap(166,next+11,68,lesson->worked,ui::gold);
            ui::wrap(166,next+8,68,lesson->hint,ui::ice);
            solution_controls(147);
        }
        else
        {
            // The full hint already reports the oxygen penalty. Keep all
            // operands visible while the player works out the same problem.
            ui::wrap(166,next+11,68,lesson->data,ui::gold);
            if(mistakes)
            {
                ui::action(164,98,"L","Msg",ui::cyan);
                ui::action(201,98,"R","Hint",ui::gold);
            }
            else
                ui::action(171,98,"L","Message",ui::cyan);
            bool sign = lesson->format[0] == '-';
            instrument_digits();
            answer_controls(147,sign);
        }
    }

    void ballast_item(int i, int selected, bool reveal)
    {
        int x0 = i < 5 ? 37 : 133;
        int y0 = 28 + i%5*12;
        bool focus = !reveal && weight_cursor == i;
        bool on = selected & (1<<i);
        ui::box(x0,y0,73,8,focus ? ui::gold : ui::clear);
        ui::frame(x0+4,y0,8,8,ui::ice,ui::edge,ui::navy);
        if(on)
            ui::box(x0+6,y0+2,4,4,ui::green);
        bn::string<12> item;
        int mass = lesson->weight(i);
        if(lesson->weights == 3)
            item += mass < 10 ? "0.0" : "0.";
        item += bn::to_string<3>(mass);
        ui::center(x0+39,y0,item,focus ? ui::ink : on ? ui::green : ui::white,1,true);
    }

    int ballast_row() const
    {
        // Leave room for the hint and oxygen penalty only on a retry.
        return mistakes ? 90 : 101;
    }

    void ballast_total(bool reveal)
    {
        bn::string<32> total = "Selected   ";
        int sum = reveal ? lesson->value : answer;
        if(lesson->weights == 3)
            total += sum < 10 ? "0.0" : "0.";
        total += bn::to_string<4>(sum);
        total += " lb";
        int top = reveal ? 92 : ballast_row()+2;
        if(!reveal)
            ui::box(94,top,118,8,ui::clear);
        ui::center(reveal ? 120 : 153,top,total,ui::cyan,1,true);
    }

    void ballast_panel()
    {
        ui::heading(lesson->prompt);
        bool reveal = screen == Screen::diagram;
        int selected = reveal ? lesson->ballast_solution() : weights;
        for(int i = 0; i < 10; ++i)
            ballast_item(i,selected,reveal);
        if(!reveal)
            ui::action(23,ballast_row(),"L","Message",ui::cyan);
        ballast_total(reveal);
        if(reveal)
        {
            ui::center(120,109,lesson->worked,ui::gold);
            solution_controls(129);
        }
        else
        {
            if(mistakes)
            {
                ui::action(23,106,"R","Hint",ui::gold);
                ui::center(153,109,"Oxygen -1. Try again.",ui::coral);
            }
            ui::action(7,128,"START","Submit",ui::gold);
            ui::action(84,128,"A","Toggle");
            ui::action(136,128,"SEL","Calc");
            ui::oxygen_gauge(191,129,oxygen);
        }
    }

    void problem()
    {
        if(lesson)
        {
            if(lesson->weights)
                ballast_panel();
            else
                instrument_problem();
            return;
        }
        bn::string<48> seq;
        int denominator = ship_problem ? 0 : code(6)>>8;
        if(ship_problem && extended())
        {
            text(-55, field(0));
            text(-25, field(1));
            seq += field(2);
        }
        else if(ship_problem && sector() >= 3)
        {
            seq += bn::to_string<2>(alert(0));
            if(topic() == 3)
            {
                text(-55, "SHIP MESSAGE   /   SONAR");
                text(-25, "How far away in feet?");
                seq += "/";
                seq += bn::to_string<2>(alert(1));
                seq += " sec echo at 5000 ft/sec";
            }
            else
            {
                text(-55, "SHIP MESSAGE   /   TRAVEL TIME");
                text(-25, topic() == 1 ? "How many hours to arrive?" : "How many minutes to arrive?");
                seq += " miles at ";
                seq += bn::to_string<2>(alert(1));
                seq += " MPH";
            }
        }
        else
        {
            text(-55, ship_problem ? "SHIP MESSAGE   /   SPEED" : "CANISTER ACCESS");
            text(-25, ship_problem ? "Average speed in MPH?" : denominator ? "Enter the next numerator." : "What number comes next?");
            for(int i = 0; i < (ship_problem ? 6 : 4); ++i)
            {
                if(i)
                    seq += "   ";
                seq += bn::to_string<4>(ship_problem ? speeds()[i] : code(i));
                if(denominator)
                {
                    seq += "/";
                    seq += bn::to_string<3>(denominator);
                }
            }
            if(!ship_problem)
            {
                seq += "   ?";
                if(denominator)
                {
                    seq += "/";
                    seq += bn::to_string<3>(denominator);
                }
            }
        }
        text(-11, seq);
        panel_digits();
        answer_controls(127,false);
    }

    void open_hint()
    {
        hint_return = screen;
        show(Screen::hint);
    }

    bool station_reader(Screen from) const
    {
        if(from == Screen::hint)
            from = hint_return;
        return from == Screen::lock || from == Screen::assist;
    }

    const reef::guides::Guide& guide(bool station) const
    {
        using namespace reef::guides;
        if(station)
            return reef::assisted ? assisted_station[(lock()-locks_bin)/67] :
                                    reef::guides::station[(lock()-station_dials_bin)/67];
        if(lesson)
            return bank[lesson-reef::bank_lessons];
        if(!ship_problem)
            return codes[code_row()];
        if(extended())
            return extra[(question()-(questions_bin+32))/130];
        if(topic() == 0)
            return bank[reef::bank_offsets[49-44]+speed_row()];
        return alerts[alert_row()];
    }

    void explanation()
    {
        bool station = station_reader(screen);
        bool hint = screen == Screen::hint;
        const auto& card = guide(station);
        ui::heading(hint ? "HINT" : "SHIP'S SOLUTION");
        if(!hint)
        {
            if(!station && lesson)
                ui::action(17,10,"B","View",ui::ice);
            if(!station || reef::assisted)
                ui::action(183,10,"R","Hint",ui::gold);
        }
        const char* title = station ? (stage ? "STATION LOCK  2/2" : "STATION LOCK  1/2") :
                            lesson ? lesson->title : !ship_problem ? "CANISTER ACCESS" :
                            extended() ? field(0) : !topic() ? "SPEED LOG" :
                            topic() == 3 ? "DEPTH SOUNDER" : "TRAVEL TIME";
        ui::print(17,34,title,ui::gold,1,true);
        ui::print(172,34,"Oxygen -1",ui::coral);
        ui::box(17,45,206,1,ui::blue);
        reef::guides::draw(hint ? card.hint : card.worked,hint);
        bool retry = hint_return == Screen::entry || hint_return == Screen::lock;
        ui::action(17,126,"A",hint ? (retry ? "Try again" : "Solution") : "Accept answer",ui::gold);
        ui::action(113,126,"L","Message",ui::cyan);
        ui::oxygen_gauge(183,127,oxygen);
    }

    // A reader is modal. Returning never selects a row, edits an answer
    // or restarts a moving dial. Stage -1 means the first dial has yet to start.
    void transmit(Screen destination)
    {
        if(screen == Screen::swim && destination == Screen::lock)
            stage = -1;
        return_screen = destination;
        show(Screen::transmission);
    }

    const reef::Transmission& problem_message() const
    {
        if(lesson)
            return reef::bank_messages[lesson - reef::bank_lessons];
        if(!ship_problem)
            return reef::bank_messages[0];  // All access codes use one alert.
        if(extended())
            return reef::extra_messages[(question() - (questions_bin+32))/130];
        if(topic() == 0)
            return reef::bank_messages[reef::bank_offsets[49-44]];
        return reef::alert_messages[alert_row()];
    }

    static void message_lines(bn::string_view body, int y, bool reply)
    {
        while(!body.empty())
        {
            int n = 0;
            while(n < body.size() && body[n] != '\n')
                ++n;
            auto line = body.substr(0,n);
            if(reply)
                ui::center(120,y,line,ui::ice);
            else
                ui::print(20,y,line,ui::white);
            y += !reply && line.back() == '.' ? 12 : 10;
            body.remove_prefix(n < body.size() ? n+1 : n);
        }
    }

    void transmission()
    {
        bool station = station_reader(return_screen);
        const auto& card = station ? reef::station_message : problem_message();
        ui::heading("SURFACE SHIP");
        ui::print(20,35,card.title,ui::gold,1,true);
        ui::box(20,49,200,1,ui::blue);
        ui::box(20,49,24,1,ui::gold);
        message_lines(card.body,56,false);
        if(return_screen == Screen::lock)
            ui::action(20,125,"A",stage < 0 ? "Begin" : "Resume lock",ui::gold);
        else
            ui::continue_marker(120,131);
        ui::oxygen_gauge(179,126,oxygen);
    }

    void reading()
    {
        // Keep the existing acknowledgment step. A ship-assisted answer
        // must not be presented as a successful submission by the player.
        ui::heading(lesson ? lesson->title : extended() ? field(0) : "SHIP MESSAGE");
        bool helped = mistakes >= 2;
        ui::center(120,40,helped ? "Ship's answer" : "Correct",helped ? ui::cyan : ui::green,2);
        bn::string<48> result;
        if(lesson)
            result = lesson->worked;
        else
        {
            if(!extended() && !topic())
            {
                result = bn::to_string<3>(speeds()[6]);
                result += " / 6 = ";
            }
            result += bn::to_string<4>(solution());
            if(!extended())
            {
                static constexpr const char* unit[] = {" MPH", " hours", " minutes", " ft"};
                result += topic() == 1 && solution() == 1 ? " hour" : unit[topic()];
            }
        }
        ui::center(120,70,result,ui::gold,1,ui::width(result,1,true) <= 214);
        bool has_hint = !lesson && extended();
        if(has_hint)
            ui::center(120,83,field(3),ui::ice);
        message_lines(problem_message().reply,has_hint ? 98 : 86,true);
        ui::continue_marker();
    }

    bool calculator_copy() const
    {
        return return_screen == Screen::entry && (!lesson || lesson->can_copy());
    }

    void use_calculator()
    {
        if(bn::keypad::b_pressed() || bn::keypad::select_pressed())
        {
            calc.dismiss();
            show(return_screen);
            return;
        }
        if(calc.error)
        {
            if(!bn::keypad::a_pressed())
                return;
            calc.dismiss();
        }
        else if(bn::keypad::start_pressed() && calculator_copy())
        {
            int digits;
            const char* format = lesson ? lesson->format : (solution() > 99 ? "####" : "##");
            if(calc.copy(format, digits))
            {
                negative = digits < 0;
                answer = bn::abs(digits);
                place = 1;
                show(return_screen);
                return;
            }
        }
        else if(bn::keypad::a_pressed())
        {
            reef::sound::play(34, true);
            calc.press(calc.keys[calc.cursor]);
        }
        else
        {
            int dx = int(bn::keypad::right_pressed()) - int(bn::keypad::left_pressed());
            int dy = int(bn::keypad::down_pressed()) - int(bn::keypad::up_pressed());
            if(!dx && !dy)
                return;
            calc.move(dx, dy);
        }
        refresh();
    }

    void calculator_panel()
    {
        using Calc = reef::Calculator;
        ui::print(15,12,"CALC",ui::cyan,1,true);
        if(calc.error)
        {
            ui::print(129,12,"Calculator error",ui::coral,1,true);
            ui::frame(5,30,230,114,ui::edge,ui::navy,ui::ink);
            reef::reading::paragraph(reef::reading::calculator_errors[calc.error-1],44,11);
            ui::continue_marker();
            return;
        }
        const auto display = calc.display();
        ui::print(224-ui::width(display.text,2),9,display.text,ui::green,2);
        if(calc.field == Calc::numerator || calc.field == Calc::denominator)
            ui::print(53,12,"F",ui::gold);
        if(calc.op)
        {
            char symbol[2] = {calc.op, 0};
            ui::center(76,9,symbol,ui::gold,2);
        }
        ui::print(13,39,"M",calc.has_memory() ? ui::green : ui::rim,1,true);
        auto stored = calc.stored();
        const char* saved = calc.has_memory() ? stored.text : "Empty";
        ui::print(96-ui::width(saved),39,saved,calc.has_memory() ? ui::green : ui::rim);
        static constexpr const char* functions[] = {"Frac", "Neg", "Store", "Recall", "Del", "Clear"};
        for(int i = 0; i < Calc::count; ++i)
        {
            bool extra = i >= 16;
            if(!extra && i != calc.cursor)
                continue;  // The background carries the fixed numeric legends.
            int cx = extra ? 32 + (i%2)*47 : 121 + i%4*31;
            int cy = extra ? 65 + (i-16)/2*22 : 43 + i/4*22;
            char key[] = {Calc::keys[i], 0};
            const char* name = extra ? functions[i-16] : key;
            int color = i >= 20 ? ui::coral : ui::ice;
            if(i == calc.cursor)
            {
                int half = extra ? 21 : 13;
                ui::frame(cx-half,cy-9,half*2+1,18,ui::white,ui::rim,ui::gold);
                color = ui::ink;
            }
            ui::center(cx,cy-(extra ? 3 : 7),name,color,extra ? 1 : 2,extra);
        }
        const char* cue;
        if(calc.field == Calc::numerator)
            cue = "Enter the top number, then choose /";
        else if(calc.field == Calc::denominator)
            cue = calc.needs_bottom() ? "Enter the bottom number" : "Choose an operation or =";
        else if(calc.cursor >= 16)
        {
            static constexpr const char* help[] = {
                "Start a fraction after any whole part",
                "Change the sign of the number",
                "Save this number in memory",
                "Use the number saved in memory",
                "Delete the last character",
                "Clear entry. Press twice to clear all."
            };
            cue = help[calc.cursor-16];
        }
        else if(calc.waiting())
            cue = "Enter the next number";
        else if(calc.has_result())
            cue = "Result ready.";
        else
            cue = "Choose = to calculate";
        ui::center(120,128,cue,ui::ice);
        ui::action(calculator_copy() ? 28 : 101,146,"B","Back");
        if(calculator_copy())
            ui::action(152,146,"START","Copy");
    }

    void combination()
    {
        auto row = lock();
        bn::string<32> sum = reinterpret_cast<const char*>(row + (mistakes ? 32 : 0));
        sum += " = ?";
        bool accepted = screen == Screen::accepted;
        monitor_frame(stage ? "LOCK 2/2" : "LOCK 1/2",accepted ? ui::green : ui::cyan);
        ui::wrap(166,25,68,accepted ? "First number accepted. Get ready!" :
                 mistakes ? "Oxygen -1." : "Stop when the answer reaches the arrow.",
                 accepted ? ui::green : mistakes ? ui::coral : ui::white);
        if(accepted)
        {
            ui::action(74,147,"A","Next combination",ui::gold);
        }
        else
        {
            if(mistakes)
                ui::action(171,58,"R","Hint",ui::gold);
            ui::oxygen_gauge(180,80,oxygen);
            ui::box(166,94,68,1,ui::blue);
            ui::cap(164,99,"A",ui::gold);
            ui::action(178,99,"START","Stop",ui::gold);
            ui::action(171,114,"SEL","Calc");
            ui::action(171,129,"L","Message",ui::cyan);
            ui::center(120,149,sum,ui::gold,1,ui::width(sum,1,true)<=226);
        }
    }

    // A click moves only the numbered ring and its readout. Redrawing
    // the whole panel here would stretch the dial's 30 or 90 frame dwell.
    void draw_dial()
    {
        while(labels.size() > dial_base)
            labels.pop_back();
        static constexpr int dx[] = {0,37,55,37,0,-37,-55,-37};
        static constexpr int dy[] = {-48,-33,0,33,48,33,0,-33};
        for(int i = 0; i < 8; ++i)
            font.generate(-40+dx[i],-11+dy[i],mark((dial+i)%8),labels);
        font.generate(-40,-6,stage ? "2" : "1",labels);
        font.generate(-40,54,mark(dial),labels);
    }

    void update_hud()
    {
        bool alert = (message && tick % 24 < 12) || (signals.remaining && signals.question != 1);
        if(hud.paint(*this, alert, labels.empty()))
            ui::finish(labels);
    }

    void refresh()
    {
        bool swimming = screen == Screen::swim;
        bool transient = screen == Screen::docked || screen == Screen::log ||
                         screen == Screen::dispatch || screen == Screen::recorded;
        // Pause starts a fresh HUD strip before drawing the menu. It must
        // release the guide's sprites before that strip resets the canvas.
        bool reuse = canvas_only && !labels.empty() && !swimming && !transient && screen != Screen::paused;
        canvas_only = !swimming && !transient && screen != Screen::lock && screen != Screen::accepted;
        if(!reuse)
            labels.clear();
        console.set_visible(!swimming);
        if(!swimming)
            ui::begin(reuse);
        switch(screen)
        {
        case Screen::guide:
        case Screen::tip:
            reef::reading::display(page,screen == Screen::guide);
            break;
        case Screen::calculator:
            calculator_panel();
            break;
        case Screen::paused:
        {
            // Pausing always shows the location, even during a ship alert.
            hud.paint(*this, false, true);
            ui::heading(reef::expert ? "EXPERT    /    PAUSED" : "VOYAGER    /    PAUSED");
            bn::string<32> line = "Room ";
            line += bn::to_string<2>(number()+1);
            line += "    Current ";
            auto water = flow();
            if(!water.x && !water.y)
                line += "calm";
            else
            {
                if(water.y)
                    line += water.y > 0 ? "S" : "N";
                if(water.x)
                    line += water.x > 0 ? "E" : "W";
                line += " ";
                line += bn::to_string<2>(bn::abs(water.x ? water.x : water.y));
            }
            bn::string<24> zone = zone_name();
            if(!finale())
            {
                zone += "   /   ";
                zone += bn::to_string<1>(sector()%3+1);
            }
            ui::center(120,39,zone,ui::gold,1,true);
            ui::center(120,56,line,ui::white);
            ui::center(120,72,reef::assisted ? "Assisted steering, currents off" : "DOS steering",ui::ice);
            ui::box(25,91,190,1,ui::blue);
            ui::arrow(36,104,3,ui::cyan);
            ui::print(47,101,"Settings",ui::cyan,1,true);
            ui::action(133,99,"R","Pilot guide",ui::cyan);
            ui::action(27,123,"A","Resume dive",ui::gold);
            ui::action(135,123,"B","Title screen");
            break;
        }
        case Screen::swim:
            update_hud();
            break;
        case Screen::manifest:
        case Screen::missing:
            manifest();
            break;
        case Screen::transmission:
            transmission();
            break;
        case Screen::hint:
        case Screen::solution:
        case Screen::assist:
            explanation();
            break;
        case Screen::entry:
        case Screen::diagram:
            problem();
            break;
        case Screen::recorded:
            reading();
            break;
        case Screen::log:
        {
            bn::string<32> title = reef::expert ? "FLIGHT LOG   /   2." : "FLIGHT LOG   /   1.";
            if(logs()[log_page] < 10)
                title += "0";
            title += bn::to_string<2>(logs()[log_page]);
            text(-55, title);
            for(int line = 0; line < 9; ++line)
            {
                auto start = logs() + reef::deliveries + log_page*288 + line*32;
                if(*start)
                    text(-33+line*9, reinterpret_cast<const char*>(start));
            }
            if(log_count() > 1)
            {
                ui::arrow(44,15,0,ui::cyan);
                ui::arrow(196,15,1,ui::cyan);
            }
            ui::continue_marker();
            break;
        }
        case Screen::lock:
        case Screen::accepted:
            combination();
            break;
        case Screen::empty:
            text(-26, "Select  Title");
            text(-55, "OXYGEN DEPLETED");
            text(5, "Rescue sub dispatched.");
            if(finale())
            {
                text(28, "Unlimited rescue attempts");
                text(49, "Start  Retry final mission");
            }
            else if(reserves)
            {
                text(28, halfway() ? "Resume in room 7" : "Resume in room 1");
                text(49, "Start  Use reserve tank");
            }
            else
            {
                text(28, "All tanks empty. Cargo lost.");
                text(49, "Start  Restart this sector");
            }
            break;
        case Screen::dispatch:
        {
            ui::heading("STATION REPORT");
            ui::center(120,36,"Lock opened.",ui::green,1,true);
            bn::string<36> result = bn::to_string<2>(current().count);
            result += " pieces sent to the ship.";
            ui::center(120,56,result,ui::white);
            ui::center(120,73,"Oxygen and ink restored.",ui::gold);
            if(sector() == 14)
                ui::center(120,92,reef::expert ? "Recover the Alien Artifact." : "Recover Substance X.",ui::ice);
            ui::continue_marker();
            break;
        }
        case Screen::docked:
        {
            bn::string<32> title = "SECTOR ";
            title += bn::to_string<1>(sector()%3+1);
            title += " COMPLETE";
            if(finale())
                title = reef::expert ? "EXPERT COMPLETE" : "VOYAGER COMPLETE";
            else if(sector()%3 == 2)
            {
                title = zone_name();
                title += " COMPLETE";
            }
            text(-55, title);
            if(finale())
            {
                text(-38, reef::expert ? "Alien Artifact recovered." : "Substance X recovered.");
                ui::center(120,55,reef::expert ? "133 pieces   /   15 logs" : "142 pieces   /   15 logs",ui::gold);
            }
            else
            {
                // The dispatch is part of each delivery. A player going
                // straight to the next sector still sees the whole story.
                ui::center(120,32,reef::reading::heading,ui::gold,1,true);
                for(int i = 0; i < 6; ++i)
                    ui::center(120,45+9*i,reef::story_line(12+delivery(),i),ui::white);
            }
            if(finale())
            {
                ui::center(73,86,"Saved",ui::green);
                ui::action(140,84,"B","Flight log");
                ui::action(93,101,"SEL","Title");
            }
            else
            {
                ui::action(19,106,"A","Report",ui::gold);
                ui::action(83,106,"B","Flight log");
                ui::action(164,106,"SEL","Title");
            }
            static constexpr const char* next[] = {
                "Start  Fossil Trench", "Start  Limestone Ridge", "Start  Sea Forest",
                "Start  Hammerhead", "Start  Final mission"
            };
            text(55, finale() ? "Start  New voyage" :
                     sector()%3 == 2 ? next[sector()/3] : "Start  Next sector");
            break;
        }
        default:
            break;
        }
        // Allocate the HUD before restoring the large plant tiles.
        // Butano can defer uploads for static graphics until VBlank.
        view.set_visible(swimming);
        if(!swimming)
            ui::finish(labels,transient);
        if(screen == Screen::lock || screen == Screen::accepted)
        {
            dial_base = labels.size();
            draw_dial();
        }
    }

    void restart()
    {
        // A midpoint rescue skips the animation toggle on its empty
        // frame. A rescue at the dock plays the departure animation.
        bool reserve_launch = !docked && !reef::assisted && !finale() && reserves;
        rescue_frame = reserve_launch && halfway();
        phase_offset = rescue_frame ? (phase_offset + tick + 1) & 1 : 0;
        launch();
        start_patrols(reserve_launch);
        facing = 1;
        grace = tick = mistakes = tap_x = tap_y = 0;
        last_blink = false;
        fire = station_contact = false;
        message = reef::assisted && passed && !recorded;
        save();
        clock = {};
        load_room();
        show(Screen::swim);
        reef::sound::stop();
    }

    void begin_problem(bool ship)
    {
        calc = {};
        ship_problem = ship;
        lesson = nullptr;
        weights = weight_cursor = 0;
        negative = false;
        if(!reef::assisted)
            lesson = &reef::education::select(delivery(), dive/reef::sectors,
                                              ship ? signals.question : 1, question_seed);
        mistakes = answer = 0;
        place = 1;
        transmit(Screen::entry);
    }

    void solve_problem()
    {
        reef::sound::play(32);
        if(ship_problem)
        {
            recorded = true;
            message = false;
            save();
            show(Screen::recorded);
            reef::sound::repeat(28, 2, 2*18);
            return;
        }
        collected |= 1;
        save();
        if(reef::assisted)
            grace = 16;
        open_log();
        // The DOS canister signal repeats for 2.49 s or until dismissal.
        reef::sound::repeat(29, 130, 182);
    }

    void mistake(Screen help)
    {
        reef::sound::play(33);
        ++mistakes;
        // A retry starts with an empty calculator, including stored memory.
        calc = {};
        // DOS clears the input before the hint, including the ballast grid.
        if(!reef::assisted && help == Screen::solution && mistakes == 1)
        {
            answer = weights = weight_cursor = 0;
            negative = false;
            place = 1;
        }
        --oxygen;
        save();
        if(!oxygen)
            show(Screen::empty);
        else if(mistakes == 2 || (!reef::assisted && help == Screen::assist))
            show(help);
        else
            open_hint();
    }

    void enter_answer()
    {
        bool toggle = bn::keypad::a_pressed() && lesson && (lesson->weights || lesson->format[0] == '-');
        bool edit = toggle || bn::keypad::up_pressed() || bn::keypad::down_pressed() ||
                    bn::keypad::left_pressed() || bn::keypad::right_pressed();
        // An edit wins over a simultaneous Start. Holding Start after a
        // calculator copy can't submit until the player releases and presses again.
        if(!edit && !bn::keypad::start_pressed())
            return;
        reef::sound::play(31, true);
        if(!edit)
        {
            if(lesson ? lesson->accepts(negative ? -answer : answer) : answer == solution())
                solve_problem();
            else
                mistake(Screen::solution);
            return;
        }
        if(lesson && lesson->weights)
        {
            int previous = weight_cursor;
            if(bn::keypad::up_pressed())
                weight_cursor = weight_cursor/5*5 + (weight_cursor+4)%5;
            else if(bn::keypad::down_pressed())
                weight_cursor = weight_cursor/5*5 + (weight_cursor+1)%5;
            else if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
                weight_cursor = (weight_cursor+5)%10;
            else
            {
                weights ^= 1 << weight_cursor;
                answer += (weights & (1 << weight_cursor)) ? lesson->weight(weight_cursor) : -lesson->weight(weight_cursor);
            }
            // Moving the highlight changes two cells. Toggling changes
            // one cell and the total. Keep the other OBJ tiles in place.
            ui::begin_edit();
            ballast_item(weight_cursor,weights,false);
            if(previous == weight_cursor)
                ballast_total(false);
            else
                ballast_item(previous,weights,false);
            ui::finish(labels);
            return;
        }
        if(toggle)
        {
            negative = !negative;
            redraw_answer();
            return;
        }
        int limit = lesson ? lesson->limit() : solution() > 99 ? 1000 : 10;
        if(bn::keypad::left_pressed())
            place = place == limit ? 1 : place*10;
        else if(bn::keypad::right_pressed())
            place = place == 1 ? limit : place/10;
        else
        {
            int current = answer/place%10;
            int next = (current + (bn::keypad::up_pressed() ? 1 : 9))%10;
            answer += (next-current)*place;
        }
        redraw_answer();
    }

    void start_lock(int number)
    {
        if(!number)
            station_pair = reef::assisted ?
                locks_bin + ((reef::expert ? 15 : 0)+assisted_row(0, dive, 15))*2*67 :
                reef::education::lock(delivery(), dive/reef::sectors, 0, question_seed);
        calc = {};
        stage = number;
        mistakes = timer = passes = 0;
        // The DOS wheel advances four substeps before its first stop and
        // carries its physical position across the two equations.
        dial = reef::assisted ? 4 : ((stage ? dial : 0)+7)%8;
        show(Screen::lock);
        // The handheld presents the completed number setup in one step.
        reef::sound::play(39);
        reef::sound::play(38, true);
    }

    void accept_lock()
    {
        reef::sound::play(32);
        if(!stage)
            show(Screen::accepted);
        else
        {
            docked = true;
            replenish();
            save();
            show(Screen::docked);
        }
        reef::sound::repeat(28, 2, 2*(stage ? 12 : 32));
    }

    void turn_lock()
    {
        if(bn::keypad::a_pressed() || bn::keypad::start_pressed())
        {
            if(dial == lock()[66])
                accept_lock();
            else
            {
                timer = 0;
                mistake(Screen::assist);
            }
        }
        else
        {
            // ON.EXE 0x15b75 and 0x15cee use 4*9 movement ticks and
            // 73 dwell ticks. At 72.83 Hz that is about 90 GBA frames.
            ++timer;
            // DOS moves four times at nine PIT ticks per click. Keep the
            // selectable stop and both steering modes' dwell times intact.
            if(timer == 7 || timer == 15 || timer == 22)
                reef::sound::play(38, true);
            if(!reef::assisted && timer == 60 && dial == lock()[66] && ++passes == 2)
                mistake(Screen::assist);
            else if(timer == (reef::assisted ? 30 : 90))
            {
                timer = 0;
                reef::sound::play(38, true);
                dial = (dial + (reef::assisted ? 1 : 7))%8;
                draw_dial();
            }
        }
    }

    void collect_debris()
    {
        // ON.EXE 0xC50A checks loose cargo before applying this tick's
        // thrust. The numbered canister opens its own modal question.
        for(const auto& pickup : pickups)
        {
            int i = pickup.index;
            if((i || !reef::assisted) && !(collected & (1 << i)) && touches(pickup_at(i)))
            {
                collected |= 1 << i;
                save();
                reef::sound::play(27);
                break;
            }
        }
    }

    void swim()
    {
        view.restore_hull(*this);
        ++room_ticks[number()];
        if(!rescue_frame)
            for(const auto& pickup : pickups)
                if(!(collected & (1 << pickup.index)))
                {
                    glint = (glint+1) & 15;
                    break;
                }
        rescue_frame = false;
        tick = (tick + 1) % 120;
        int old_cargo = collected;
        if(!reef::assisted)
            collect_debris();
        if(reef::expert && room == reef::final_room() && reef::assisted)
        {
            // Assisted steering ignores currents and supplies a guided pull.
            patrols.advance(*this);
            x += bn::clamp(113-x, -5, 5);
            y += bn::clamp(94-y, -3, 3);
            if(x == 113 && y == 94)
            {
                recorded = true;
                docked = ending = true;
                save();
            }
            return;
        }
        // DOS currents steer the sub into the artifact. Its reaction sets
        // flag 15, read by ON.EXE at 0xC9B4 before the next actor update.
        if(reef::expert && room == reef::final_room() && patrols.recovered())
        {
            recorded = docked = ending = true;
            save();
            return;
        }
        int dx = int(bn::keypad::right_held()) - int(bn::keypad::left_held());
        int dy = int(bn::keypad::down_held()) - int(bn::keypad::up_held());
        if(!dx)
            dx = tap_x;
        if(!dy)
            dy = tap_y;
        if(dx)
            facing = dx;

        int previous = room;
        move(dx, dy);
        if(room != previous)
        {
            if(!reef::expert && finale() && recorded && number() == 2)
            {
                docked = ending = true;
                save();
                show(Screen::docked);
                return;
            }
            if(reef::assisted && !finale() && number() == (sector() < 3 ? 4 : 3) && !recorded)
                message = true;
            if(!finale() && number() == 6 && !passed)
            {
                passed = true;
                save();
            }
            load_room();
        }
        last_blink = grace == 1;
        if(grace)
            --grace;
        if(reef::assisted)
        {
            int pitch = vertical.throttle < 0 ? 1 : vertical.throttle > 0 ? 0 : 2;
            pose = facing < 0 ? pitch : 8-pitch;
        }
        patrols.advance(*this);
        BN_ASSERT(patrols.valid, "Invalid DOS actor command");

        for(int cue : patrols.cues)
            if(cue >= 0)
                reef::sound::play(cue, true);
        bool trigger = fire && (!finale() || reef::expert);
        int cue = -1;
        if(reef::assisted)
        {
            cue = projectiles.launch(*this, facing < 0 ? 2 : 6, trigger, ink);
            for(auto& shot : projectiles.shots)
                patrols.assist_shot(shot, room);
            projectiles.age();
        }
        int contact = patrols.interact(*this, projectiles, tank_taken);
        if(contact >= 0 && (reef::assisted || contact != previous_contact))
        {
            const auto& actor = patrols.actors[contact];
            if(!reef::expert && finale() && actor.frame >= 35 && actor.frame < 40 && !recorded)
            {
                recorded = true;
                // The DOS actor program supplies its own collection cue.
                if(reef::assisted)
                    reef::sound::play(27);
                save();
            }
            // 0xca60 bypasses the oxygen handler for every contact
            // during damage protection, including Zoom's tank.
            if(actor.tank() && !tank_taken && (reef::assisted || !grace))
            {
                take_tank();
                if(reef::assisted)
                    reef::sound::play(22);
                save();
            }
            if(actor.hostile() && !grace)
            {
                reef::sound::play(26);
                grace = reef::assisted ? 28 : 30;
                oxygen = finale() ? 0 : bn::max(0, oxygen-actor.contact);
                save();
                if(!oxygen)
                {
                    show(Screen::empty);
                    return;
                }
            }
        }
        previous_contact = contact;
        if(!reef::assisted)
            cue = projectiles.step(*this, pose, trigger, ink);
        if(cue == 24)
        {
            --ink;
            save();
        }
        reef::sound::play(cue);
        for(const auto& shot : projectiles.shots)
            if(shot.image() == 1)
                reef::sound::play(25);
        if(reef::assisted)
            collect_debris();
        if(!reef::assisted && !finale())
        {
            signals.advance(*this, previous != room, (old_cargo ^ collected) & 1);
            if(signals.remaining == 35 || ((old_cargo ^ collected) & 1))
                reef::sound::play(47);
            // The first warning closes its tutorial before this frame is drawn.
            if(signals.remaining == 35 && !recorded)
                view.restore_background();
            if(signals.remaining == 1)
                pending = 3;
        }
        if(reef::assisted && !finale() && !(collected & 1) && touches(pickup_at(0)))
        {
            projectiles = {};
            horizontal = vertical = {};
            begin_problem(false);
            return;
        }
        if(!at_station())
            station_contact = false;
        else if(!station_contact)
        {
            station_contact = true;
            if(!reef::assisted)
            {
                pending = 3;
                return;
            }
            horizontal = vertical = {};
            if(full())
                transmit(Screen::lock);
            else
                show(Screen::missing);
        }
    }

    void draw_actors()
    {
        bool swimming = screen == Screen::swim;
        int left = bn::clamp(x-120, 0, reef::width-240);
        int origin = left+120;
        int phase = 1 - ((tick + phase_offset) & 1);
        bool hull_visible = reef::assisted ? grace%4 < 2 : (grace >= 22 || phase);
        bool draw_sub = swimming && !rescue_frame && ((!grace && !last_blink) || hull_visible);
        if(swimming)
            view.move(*this, left, room_ticks[number()], draw_sub, patrols);
        swimming = swimming && !rescue_frame;
        bool reorder = false;
        for(auto& foe : foes)
            foe.draw(left, swimming && !(tank_taken && foe.tank()) && !(finale() && recorded && foe.source()), reorder);
        for(auto& pickup : pickups)
        {
            auto obj = pickup_at(pickup.index);
            bool visible = swimming && !(collected & (1 << pickup.index)) &&
                           bn::abs(obj.x-origin) < 128;
            pickup.sprite.set_visible(visible);
            pickup.sprite.set_position(obj.x-origin, obj.y-80);
            // ON.EXE 0xECCA uses the old 4-bit counter for cargo, then
            // bit one of the incremented counter for the code canister.
            static constexpr uint8_t shine[16] = {1, 2, 1};
            int frame = pickup.index ? shine[glint] : 3 + (((glint+1) >> 1) & 1);
            if(reef::assisted)
                frame = pickup.index ? tick / 6 % 3 : 3 + tick / 6 % 2;
            if(visible && pickup.frame != frame)
            {
                pickup.sprite.set_tiles(bn::sprite_items::canister.tiles_item(), frame);
                pickup.frame = frame;
            }
        }
        for(int i = 0; i < 2; ++i)
        {
            const auto& shot = projectiles.shots[i];
            pellets[i].set_visible(swimming && shot.flying() && bn::abs(shot.x-origin) < 124);
            pellets[i].set_position(shot.x-origin, shot.y-80);
            auto& splash = splashes[i];
            if(swimming && shot.image() > 0)
            {
                int frame = shot.image()-1;
                const auto& art = bn::sprite_items::ink_splash;
                if(!splash)
                {
                    splash = art.create_sprite_optional(0, 0, frame);
                    if(splash)
                    {
                        splash->set_bg_priority(2);
                        splash->set_z_order(-2-i);
                    }
                }
                if(splash)
                {
                    splash->set_tiles(art.tiles_item(), frame);
                    splash->set_position(shot.x-origin, shot.y-80-(frame == 1 ? 1 : 0));
                }
            }
            else
                splash.reset();
        }
        // DOS draws the hull flash before processing contact for this tick.
        if(swimming && !reef::assisted && grace >= 22 && grace < 30)
        {
            int frame = (29-grace)/2;
            const auto& art = bn::sprite_items::hull_hit;
            if(!damage)
            {
                damage = art.create_sprite_optional(0, 0, frame);
                if(damage)
                {
                    damage->set_bg_priority(2);
                    damage->set_z_order(1);
                }
            }
            if(damage)
            {
                damage->set_tiles(art.tiles_item(), frame);
                damage->set_horizontal_flip(pose < 4);
                damage->set_position(x-origin+(pose < 4 ? -3 : 3), y-80);
            }
        }
        else
            damage.reset();
        // ON.EXE 0xcb91 skips the lamp with the hull during a damage blink.
        if(draw_sub && signals.lit(pose))
        {
            if(!lamp)
            {
                lamp = bn::sprite_items::signal_lamp.create_sprite(0, 0);
                lamp->set_bg_priority(2);
                lamp->set_z_order(1);
            }
            lamp->set_position(x-origin+signals.dx(pose), y-80+signals.dy(pose));
        }
        else
            lamp.reset();
        // ON.EXE 0xcb91 draws before it flips the animation phase. The
        // first controllable frame after launch uses the second image.
        sub.set_visible(draw_sub);
        sub.set_horizontal_flip(reef::assisted ? facing < 0 : pose < 4);
        sub.set_position(x-origin, y-80);
        int pitch = vertical.throttle < 0 ? 4 : vertical.throttle > 0 ? 6 : 2;
        int frame = reef::assisted ? pitch + tick%2 : sprite_frame(phase);
        if(last_sub != frame)
        {
            sub.set_tiles(bn::sprite_items::dive_sub.tiles_item(), frame);
            last_sub = frame;
        }
    }
};
}

int main()
{
    bn::core::init();
    const bn::timer play_time;
    reef::Hud::prepare();
    bool title = true;
    while(true)
    {
        if(title)
        {
            reef::choose_campaign();
            bn::core::update();
            reef::reading::welcome();
        }
        {
            Encounter session(unsigned(play_time.elapsed_ticks()));
            while(!session.ending && !session.return_title)
            {
                session.update();
                bn::core::update();
            }
            title = session.return_title;
        }
        reef::sound::stop();
        reef::sound::stop_effects();
        bn::core::update();
        if(!title)
        {
            reef::ending();
            bn::core::update();
        }
    }
}

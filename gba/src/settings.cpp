#include "settings.h"
#include "player_guide.h"
#include "reef_audio.h"
#include "bn_keypad.h"
#include "bn_sram.h"

namespace reef
{
namespace
{
void icon(int x, int y, int index, int color)
{
    // Steering wheel, two beamed notes, speaker with sound waves, help bubble.
    static constexpr unsigned short art[][11] = {
        {0x020, 0x0f8, 0x124, 0x222, 0x222, 0x7ff, 0x272, 0x222, 0x124, 0x0f8, 0x020},
        {0x00e, 0x07e, 0x072, 0x042, 0x042, 0x042, 0x04e, 0x04e, 0x1ce, 0x1c0, 0x1c0},
        {0x000, 0x022, 0x031, 0x3a9, 0x3a5, 0x3a5, 0x3a5, 0x3a9, 0x031, 0x022, 0x000},
        {0x3fe, 0x401, 0x471, 0x489, 0x411, 0x421, 0x401, 0x421, 0x7fe, 0x200, 0x400}};
    for(int j = 0; j < 11; ++j)
        for(int i = 0; i < 11; ++i)
            if(art[index][j] & (1 << (10 - i)))
                ui::box(x + i, y + j, 1, 1, color);
}
}

Settings::Settings()
{
    draw();
}

bool Settings::done()
{
    if(bn::keypad::b_pressed() || bn::keypad::a_pressed() || bn::keypad::start_pressed())
        return true;
    int move = int(bn::keypad::down_pressed()) - int(bn::keypad::up_pressed());
    if(move)
    {
        row = (row + 4 + move) % 4;
        sound::play(34, true);
    }
    else if(bn::keypad::left_pressed() != bn::keypad::right_pressed())
    {
        if(!row)
        {
            assisted = !assisted;
            steering_changed = true;
            bn::sram::write_offset(uint8_t(assisted), 34);
            sound::play(34);
        }
        else if(row == 3)
        {
            reading::choose(!reading::enabled);
            sound::play(34);
        }
        else
            sound::toggle(row);
    }
    else
        return false;
    draw();
    return false;
}

void Settings::draw()
{
    using namespace ui;
    if(previous < 0)
    {
        begin();
        center(120, 8, "SETTINGS", cyan, 2);
        for(int x : {16, 178})
        {
            box(x, 14, 46, 1, edge);
            box(x + 15, 14, 16, 1, cyan);
            box(x + 20, 12, 6, 1, edge);
            box(x + 20, 16, 6, 1, edge);
        }
    }
    else
        begin_edit();
    const char* names[] = {"Steering", "Music", "Sound effects", "New player tips"};
    const char* values[] = {assisted ? "Assisted" : "DOS", sound::muted & 1 ? "Off" : "On",
                            sound::muted & 2 ? "Off" : "On", reading::enabled ? "On" : "Off"};
    for(int i = 0; i < 4; ++i)
    {
        if(previous >= 0 && i != row && i != previous)
            continue;
        int y = 32 + i * 20;
        bool selected = row == i;
        frame(16, y, 208, 16, selected ? cyan : blue, selected ? edge : marine, selected ? blue : navy);
        box(17, y + 1, 2, 14, selected ? cyan : marine);
        icon(25, y + 2, i, selected ? white : ice);
        print(45, y + 4, names[i], selected ? white : ice);
        center(178, y + 4, values[i], selected ? gold : white, 1, true);
        if(selected)
        {
            arrow(139, y + 7, 0, gold);
            arrow(215, y + 7, 1, gold);
        }
    }
    const char* hint = row == 0 ? (assisted ? "Direct steering, no currents." : "Original thrust and currents.")
                       : row == 1 ? "Music during dives and briefings."
                       : row == 2 ? "Ink shots, alerts and other sounds."
                                  : "Show a tip the first time you need it.";
    box(14, 116, 212, 9, clear);
    center(120, 117, hint, ice);
    if(previous < 0)
    {
        box(16, 135, 208, 1, blue);
        arrow(22, 147, 2, cyan);
        arrow(31, 147, 3, cyan);
        print(39, 144, "Choose", white);
        arrow(95, 147, 0, cyan);
        arrow(104, 147, 1, cyan);
        print(112, 144, "Change", white);
        action(177, 142, "B", "Back", gold);
    }
    previous = row;
    finish(labels);
}
}

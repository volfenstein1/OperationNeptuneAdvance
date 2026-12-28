#include "file_menu.h"
#include "progress.h"
#include "reef_audio.h"
#include "bn_keypad.h"
#include "bn_string.h"

namespace reef
{
namespace
{
// Decode the same checkpoint as gameplay, including legacy and recovered
// saves. The file list and confirmation must identify the same dive.
struct Summary
{
    bn::string<20> area;
    bn::string<16> status;
    bn::string<16> cargo;
    const char* action = "New game";
    bool valid;

    explicit Summary(int file)
    {
        Mission saved;
        valid = load_campaign(saved, file);
        if(!valid)
        {
            area = "Empty";
            return;
        }
        static constexpr const char* names[] = {
            "Dragon Reef", "Fossil Trench", "Limestone Ridge", "Sea Forest", "Hammerhead", "Final mission"
        };
        area = names[saved.sector()/3];
        if(saved.finale())
            cargo = !expert && saved.recorded && !saved.docked ? "X safe" : "15 logs";
        else
        {
            area += " ";
            area += bn::to_string<1>(saved.sector()%3+1);
            int aboard = 0;
            for(int bits = saved.collected; bits; bits >>= 1)
                aboard += bits & 1;
            cargo = bn::to_string<2>(aboard);
            cargo += "/";
            cargo += bn::to_string<2>(saved.current().count);
            cargo += " cargo";
        }
        if(saved.docked)
        {
            action = saved.finale() ? "Results" : "Station";
            status = saved.finale() ? "Complete" : "Delivered";
        }
        else if(!saved.oxygen)
        {
            action = "Rescue";
            status = "Rescue";
        }
        else
        {
            action = "Resume";
            status = "Room ";
            status += bn::to_string<2>(saved.number()+1);
        }
    }

    void append_to(bn::istring& line) const
    {
        line += area;
        if(valid)
        {
            line += "  /  ";
            line += status;
        }
    }
};

void heading(const char* name, int color)
{
    const int margin = (240 - ui::width(name, 2)) / 2 - 10;
    ui::center(120, 9, name, color, 2);
    ui::box(10, 16, margin-8, 1, ui::edge);
    ui::box(238-margin, 16, margin-8, 1, ui::edge);
    ui::box(12, 134, 216, 1, ui::blue);
}

void confirmation(int file, bool erase)
{
    using namespace ui;
    heading("ERASE FILE?", coral);
    frame(16, 34, 208, 41, edge, edge, navy);
    bn::string<24> name = expert ? "EXPERT   /   FILE " : "VOYAGER   /   FILE ";
    name += bn::to_string<1>(file+1);
    center(120, 42, name, gold, 1, true);
    bn::string<44> checkpoint;
    Summary(file).append_to(checkpoint);
    center(120, 58, checkpoint, white);
    center(120, 85, "This cannot be undone.", white);
    for(int i = 0; i < 2; ++i)
    {
        const int x = 21 + i*105;
        const bool focus = erase == bool(i);
        const int color = i ? coral : cyan;
        const int line = focus ? color : marine;
        frame(x, 104, 93, 20, line, line, focus ? blue : navy);
        if(focus)
            arrow(x+11, 114, 1, color);
        print(x+28, 110, i ? "Erase" : "Cancel", focus ? color : ice, 1, true);
    }
    arrow(16, 147, 0, cyan);
    arrow(26, 147, 1, cyan);
    print(34, 144, "Choose", ice);
    action(90, 142, "A", "Confirm", gold);
    action(172, 142, "B", "Back", cyan);
}
}

FileMenu::FileMenu(ui::Labels& sprites) : labels(sprites), row(last_file())
{
    draw();
}

void FileMenu::draw(bool erased)
{
    using namespace ui;
    // Keep canvas sprites across D-pad moves and the erase dialog.
    // Returning from Settings or the intro leaves the list empty.
    begin(!labels.empty());
    if(page != Page::list)
    {
        confirmation(row, page == Page::erase);
        finish(labels);
        return;
    }

    center(120, 9, expert ? "EXPERT" : "VOYAGER", cyan, 2);
    arrow(62, 16, 0, gold);
    arrow(178, 16, 1, gold);
    box(12, 16, 39, 1, edge);
    box(189, 16, 39, 1, edge);

    occupied = false;
    for(int i = 0; i < files_per_campaign; ++i)
    {
        const Summary info(i);
        const int y = 32 + i*28;
        const bool focus = i == row;
        const int line = focus ? cyan : marine;
        frame(12, y, 216, 26, line, line, focus ? blue : navy);
        if(focus)
        {
            occupied = info.valid;
            box(12, y, 3, 26, cyan);
            arrow(21, y+12, 1, gold);
            action(14, 142, "A", info.action, gold);
        }
        bn::string<8> name = "File ";
        name += bn::to_string<1>(i+1);
        print(30, y+9, name, focus ? gold : ice, 1, true);
        box(72, y+4, 1, 18, focus ? cyan : edge);
        if(info.valid)
        {
            print(82, y+4, info.area, white, 1, true);
            print(82, y+15, info.status, ice);
            print(218-ui::width(info.cargo), y+15, info.cargo, ice);
        }
        else
        {
            print(82, y+9, "New game", green, 1, true);
            print(218-ui::width("Empty"), y+9, "Empty", ice);
        }
    }
    if(erased)
    {
        bn::string<16> notice = "File ";
        notice += bn::to_string<1>(row+1);
        notice += " erased";
        center(120, 122, notice, green);
    }
    else
    {
        for(int side = 0; side < 2; ++side)
        {
            int x = 12 + 110*side;
            bool focus = row == files_per_campaign && settings == bool(side);
            int border = focus ? cyan : blue;
            frame(x, 118, 106, 16, border, border, focus ? blue : navy);
            if(focus)
                arrow(x+8, 126, 1, gold);
            center(x+53, 122, side ? "Settings" : "Replay intro", focus ? gold : ice, 1, true);
        }
    }
    box(12, 137, 216, 1, blue);
    if(row == files_per_campaign)
        action(14, 142, "A", "Open", gold);
    action(99, 142, "B", "Back", cyan);
    if(occupied)
        action(166, 142, "SEL", "Erase");
    finish(labels);
}

FileMenu::Action FileMenu::update()
{
    if(page != Page::list)
    {
        // Confirmation requires a separate A press. B always cancels.
        if(bn::keypad::b_pressed() || bn::keypad::a_pressed())
        {
            const bool erase = page == Page::erase && !bn::keypad::b_pressed();
            if(erase)
                erase_file(row);
            page = Page::list;
            draw(erase);
        }
        else if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
        {
            page = bn::keypad::left_pressed() ? Page::cancel : Page::erase;
            draw();
        }
        return Action::none;
    }
    if(bn::keypad::b_pressed())
        return Action::back;
    if(bn::keypad::select_pressed() && occupied)
    {
        page = Page::cancel;
        draw();
    }
    else if(bn::keypad::up_pressed() || bn::keypad::down_pressed())
    {
        // Replay intro and Settings share the row below the three files.
        constexpr int row_count = files_per_campaign + 1;
        row = (row + (bn::keypad::up_pressed() ? row_count-1 : 1)) % row_count;
        sound::play(34, true);
        draw();
    }
    else if(bn::keypad::left_pressed() || bn::keypad::right_pressed())
    {
        if(row == files_per_campaign)
            settings = bn::keypad::right_pressed();
        else
        {
            expert = !expert;
            row = last_file();
        }
        sound::play(34, true);
        draw();
    }
    else if(bn::keypad::a_pressed() || bn::keypad::start_pressed())
    {
        if(row == files_per_campaign)
            return settings ? Action::settings : Action::replay;
        return Action::launch;
    }
    return Action::none;
}
}

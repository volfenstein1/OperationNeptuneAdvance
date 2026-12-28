#include "player_guide.h"
#include "progress.h"
#include "ui.h"
#include "bn_core.h"
#include "bn_keypad.h"
#include "bn_string.h"
#include "bn_regular_bg_ptr.h"
#include "bn_regular_bg_items_console.h"

namespace reef::reading
{
void paragraph(const char* body, int y, int spacing)
{
    for(auto start = body; ; ++body)
        if(!*body || *body == '\n')
        {
            ui::print(18,y,bn::string_view(start,body-start),ui::white);
            if(!*body)
                break;
            y += spacing;
            start = body+1;
        }
}

void display(int index, bool manual)
{
    const auto& page = guide[index];
    if(manual)
    {
        ui::heading(page.title);
        paragraph(page.body,32);
        ui::arrow(24,131,0,ui::cyan);
        ui::arrow(33,131,1,ui::cyan);
        bn::string<20> page_number = "Page ";
        page_number += bn::to_string<2>(index+1);
        page_number += " / ";
        page_number += bn::to_string<2>(count);
        ui::print(43,128,page_number,ui::ice);
        ui::action(157,126,"B","Close",ui::gold);
    }
    else
    {
        ui::heading("ON-BOARD COMPUTER");
        ui::print(18,31,page.title,ui::gold,1,true);
        ui::box(18,42,204,1,ui::blue);
        paragraph(page.body,46);
        ui::action(18,130,"A","Continue",ui::gold);
    }
}

static void ask_about_tips()
{
    auto bg = bn::regular_bg_items::console.create_bg(0,0);
    ui::Labels labels;
    bool yes = true;
    for(;;)
    {
        labels.clear();
        ui::begin();
        ui::heading("NEW PLAYER MESSAGES");
        paragraph(question,35,10);
        ui::frame(21,82,198,17,ui::cyan,ui::marine,ui::blue);
        ui::arrow(36,90,0,ui::gold);
        ui::arrow(203,90,1,ui::gold);
        ui::center(120,87,yes ? "Yes, show tips" : "No, skip tips",ui::gold,1,true);
        ui::center(120,107,"Change this later in Settings.",ui::ice);
        ui::action(88,125,"A","Continue",ui::gold);
        ui::finish(labels);
        do
        {
            bn::core::update();
            if(bn::keypad::a_pressed() || bn::keypad::start_pressed())
            {
                choose(yes);
                return;
            }
        }
        while(!bn::keypad::left_pressed() && !bn::keypad::right_pressed());
        yes = !yes;
    }
}

void welcome()
{
    if(restore())
        return;
    // The tips preference is shared, including when an older save is
    // present in a different file from the one about to start.
    const bool selected = expert;
    for(bool campaign : {false, true})
    {
        expert = campaign;
        for(int file = 0; file < files_per_campaign; ++file)
        {
            Mission saved;
            if(load_campaign(saved, file))
            {
                expert = selected;
                choose(false);
                return;
            }
        }
    }
    expert = selected;
    ask_about_tips();
    // Retire the prompt's background before the first room claims block 0.
    bn::core::update();
}
}

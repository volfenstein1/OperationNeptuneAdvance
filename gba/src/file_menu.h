#ifndef REEF_FILE_MENU_H
#define REEF_FILE_MENU_H

#include "ui.h"

namespace reef
{
class FileMenu
{
  public:
    enum class Action { none, back, launch, replay, settings };

    explicit FileMenu(ui::Labels& labels);
    Action update();
    void draw(bool erased = false);
    int selection() const { return row; }

  private:
    enum class Page { list, cancel, erase };
    ui::Labels& labels;
    int row;
    Page page = Page::list;
    bool occupied = false;
    bool settings = false;
};
}
#endif

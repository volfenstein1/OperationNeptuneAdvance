#ifndef REEF_SETTINGS_H
#define REEF_SETTINGS_H

#include "ui.h"

namespace reef
{
// Settings are shared by the two campaigns. Leave the calling screen
// suspended while its own score and any repeating effect keep time.
class Settings
{
  public:
    Settings();
    bool done();
    bool steering_changed = false;

  private:
    ui::Labels labels;
    int row = 0;
    int previous = -1;
    void draw();
};
}
#endif

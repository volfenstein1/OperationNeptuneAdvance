#ifndef REEF_HUD_H
#define REEF_HUD_H

#include "ui.h"

namespace reef
{
struct Mission;

// Eight 32 x 16 sprites span the bottom of the screen. The common UI
// canvas also carries a frozen copy of the instruments when paused.
class Hud
{
  public:
    static void prepare();
    bool paint(const Mission& dive, bool alert, bool fresh);

  private:
    int room = -1;
    int oxygen = -1, reserves = -1, ink = -1;
    int cargo = -1;
    bool message = false, recovered = false;
};
} // namespace reef
#endif

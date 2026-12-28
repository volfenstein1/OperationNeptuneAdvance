#ifndef REEF_STORY_H
#define REEF_STORY_H

#include "story_bin.h"

namespace reef
{
static_assert(story_bin_size == 45*288);
inline const char* story_line(int page, int line)
{
    return reinterpret_cast<const char*>(story_bin + page*288 + line*32);
}

void choose_campaign();
void ending();
}
#endif

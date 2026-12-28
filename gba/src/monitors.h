#ifndef REEF_MONITORS_H
#define REEF_MONITORS_H

namespace bn { class regular_bg_ptr; }

namespace reef
{
struct Lesson;
namespace monitors
{
    void prepare(const Lesson& lesson);
    void display(const Lesson& lesson, bn::regular_bg_ptr& bg);
}
}

#endif

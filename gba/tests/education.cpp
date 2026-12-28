// Host checks use the same cartridge selector and answer comparison as mGBA.
#include <cassert>
#include <cstring>
#include <iostream>
#include <set>
#include <utility>
#include "calculator.h"
#include "education.h"

// Feed each stored answer through the keypad, including all supported
// decimal places and mixed-number formats. The copy routine only receives
// the shape of the answer field, never its correct value.
static void check_copy(const reef::Lesson& card)
{
    int value = card.value < 0 ? -card.value : card.value;
    int place = card.limit();
    reef::Calculator calc;
    bool fraction = card.fraction();
    bool whole = !fraction || std::strchr(card.format, ' ');
    if(card.value < 0)
        calc.press('N');
    if(!whole)
        calc.press('F');
    for(auto p = card.format; *p; ++p)
    {
        if(*p == '#')
        {
            calc.press(char('0' + value / place % 10));
            place /= 10;
        }
        else if(*p != '-')
            calc.press(*p == ' ' ? 'F' : *p);
    }
    int copied = 0;
    assert(calc.copy(card.format, copied) && card.accepts(copied));
}

int main()
{
    using namespace reef::education;
    std::set<std::pair<int,int>> visited;
    std::set<const unsigned char*> locks;
    int cards = 0;
    for(const auto& card : reef::bank_lessons)
    {
        ++cards;
        assert(card.accepts(card.value));
        assert(! card.accepts(card.value+1));
        assert(card.value < 10*card.limit() && card.value > -10*card.limit());
        assert(card.fraction() == bool(std::strchr(card.format, '/')));
        if(card.fraction())
            assert(!card.accepts(0) && card.can_copy());
        if(card.can_copy())
            check_copy(card);
        if(card.weights)
        {
            assert(!card.can_copy());
            int total = 0;
            for(int i=0; i<10; ++i)
                if(card.ballast_solution() & (1<<i))
                    total += card.weight(i);
            assert(total == card.value);
        }
    }
    assert(cards == 1218);
    for(int delivery=0; delivery<30; ++delivery)
    {
        int level = difficulty(delivery);
        assert(level == (delivery<6 ? 0 : delivery<15 ? 1 : delivery<24 ? 2 : 3));
        for(int voyage=0; voyage<88; ++voyage)
        {
            for(int step=0; step<2; ++step)
            {
                auto row = lock(delivery, voyage, step);
                assert(row[64] < 12 && row[66] < 8);
                assert(*mark(row[64], row[66]));
                locks.insert(row);
            }
            for(int signal=1; signal<=61; ++signal)
            {
                const auto& q = select(delivery, voyage, signal);
                int bank = q.bank;
                int topic = (bank-40)/4;
                auto options = station_dials_bin+choices+signal*8+level*2;
                assert((bank-40)%4 == level && (topic == options[0] || topic == options[1]));
                assert(&q == &select(delivery, voyage, signal));
                visited.insert({bank, q.row});
            }
        }
    }
    assert(locks.size() == 116);
    // Bank 82 has ten rows but no entry in the DOS topic table.
    assert(visited.size() == 1208);
    int delivery, signal, bank, row, value;
    while(std::cin >> delivery >> signal >> bank >> row >> value)
    {
        if(signal)
        {
            const auto& q = select(delivery, 0, signal);
            assert(q.bank == bank && q.row == row);
            if(!q.accepts(value))
            {
                std::cerr << delivery << " signal " << signal << " expects "
                          << q.value << " got " << value << '\n';
                return 1;
            }
        }
        else
        {
            assert(lock(delivery,0,0)[66] == bank);
            assert(lock(delivery,0,1)[66] == row);
        }
    }
    std::cout << cards << " questions checked, " << visited.size()
              << " selectable rows and " << locks.size() << " lock stages reached.\n";
}

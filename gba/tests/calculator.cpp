#include "calculator.h"
#include <cassert>
#include <cstring>
#include <initializer_list>

using reef::Calculator;

static Calculator enter(const char* keys)
{
    Calculator calc;
    while(*keys)
        calc.press(*keys++);
    return calc;
}

static void check(const char* keys, const char* display)
{
    auto calc = enter(keys);
    assert(!calc.error && !std::strcmp(calc.display().text, display));
}

static void copy(const char* keys, const char* format, int expected)
{
    auto calc = enter(keys);
    int output = 0;
    assert(calc.copy(format, output) && output == expected && !calc.error);
}

static void reject(const char* keys, const char* format)
{
    auto calc = enter(keys);
    int output = 371;
    assert(!calc.copy(format, output) && output == 371 && calc.error == Calculator::no_fit);
    auto saved = calc.display();
    calc.dismiss();
    assert(!calc.error && !std::strcmp(calc.display().text, saved.text));
}

int main()
{
    check("3/5=x5000/2=", "1500");
    check("15/3x60=", "300");
    check("5-10=x3=", "-15");
    check("2+3x4=", "14");
    check("7+2x3-4/2=", "11");
    check("2+3x4/2=", "8");
    check("5x-2=", "10"); // An operator cannot replace a pending operator.
    check("5+2==", "7");
    check("4+3F3/4x4=", "19");
    check("12.3+4.67=SCC9xR=", "152.73");
    check("N2.50SCCRx3=", "-7.5");
    check("123.456BB4=", "123.44");
    check("12.50+0=", "12.5");
    check("0.00500", "0.00500");
    check("0.00500=", ".00500");
    check(".012345678901=", ".012345678");
    check("1234567890=", "123456789");
    check("1/3=x3=", ".999999999");
    check("8/3=x3=", "8.00000001");
    check("1/1024=", ".000976562");
    check("3/1024=", ".002929688");
    check("1/200000000=", ".000000005");
    check(".000000001x.000000001=", "0");
    check("999999999/999999999=", "1");
    check("N999999999/N999999999=", "1");
    check("2F1/3+F1/6=", "2 1/2");
    check("F2/4=", "2/4");
    check("F2/4+F1/4=", "3/4");
    check("F1/3x3=", "1");
    check("3F1/2xF2/3=", "2 1/3");
    check("F5/6-F7/8=", "-1/24");
    check("N2F1/3+3=", "2/3");
    check("F1/30+F1/40=", "7/120");
    check("F1/99+F1/98=", ".020305092");
    check("F2/3+0.5=", "1.16666667");
    check("F1/3+1.0=", "1.33333333");
    check("F1/3x0.5=", ".166666666");
    check("F1/3+2=", "2 1/3");
    check("F1/2B4=", "1/4");
    check("12F345/6789=", "12 34/678");
    check("9+3C2=", "11");
    check("9+3CC2=", "2");
    check("9+8S=CCR", "8");
    check("3+4S+R=", "11");
    check("F1/3SCCRx3=", "1");
    check("5SCC2SCCRxR=", "4");
    check("5SCC0SCC9+R=", "9");
    assert(!enter("4SCC0S").has_memory());
    auto calc = enter("N3F1/4SCC");
    assert(calc.has_memory() && !std::strcmp(calc.stored().text, "-3 1/4"));
    calc.press('R');
    assert(!std::strcmp(calc.display().text, "-3 1/4"));
    calc = enter("4SCC1/0=");
    assert(calc.error == Calculator::zero_divisor);
    calc.dismiss();
    calc.press('R');
    assert(!calc.error && !std::strcmp(calc.display().text, "4"));
    calc = enter("999999999+1=");
    assert(calc.error == Calculator::overflow);
    calc.dismiss();
    assert(!calc.error && !std::strcmp(calc.display().text, "0"));
    assert(enter("999999999x999999999=").error == Calculator::overflow);
    assert(enter("999999999/.000000001=").error == Calculator::overflow);
    calc = enter("2F1/0=");
    assert(calc.error == Calculator::incomplete);
    calc.dismiss();
    calc.press('4');
    calc.press('=');
    assert(!std::strcmp(calc.display().text, "2 1/4"));
    assert(enter("F5+").error == Calculator::incomplete);
    copy("65.92", "##.##", 6592);
    copy("3/4", "##/##", 304);
    copy(".75", "##/##", 304);
    copy("2F1/2", "##.#", 25);
    copy("F1/100", "##/###", 1100);
    copy("N2F1/3", "-## ##/##", -20103);
    copy("5-15", "-####", -10);
    copy("5+5", "##", 10);
    copy(".0625", "#.####", 625);
    reject("1/3", "#.####");
    reject("F1/3", "#.####");
    reject("N2", "####");
    reject("12.009", "##.##");
    reject("1.2", "####");
    reject("100", "##");
    reject("F1/100", "##/##");
    reject("100F1/2", "## ##/##");
    reject("1/3", "##/##");
    calc = {};
    assert(calc.keys[calc.cursor] == '0');
    // Every button has a reversible path in each axis, including the
    // short row above the function keys and both wraparound edges.
    for(int i = 0; i < calc.count; ++i)
        for(int d : {-1, 1})
        {
            calc.cursor = i;
            calc.move(d, 0);
            assert(calc.cursor >= 0 && calc.cursor < calc.count);
            calc.move(-d, 0);
            assert(calc.cursor == i);
            calc.move(0, d);
            assert(calc.cursor >= 0 && calc.cursor < calc.count);
            calc.move(0, -d);
            assert(calc.cursor == i);
        }
}

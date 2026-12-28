#include "calculator.h"

namespace reef
{
namespace
{
    constexpr int limit = 999999999;

    int64_t divisor(int64_t a, int64_t b)
    {
        while(b)
        {
            int64_t r = a % b;
            a = b;
            b = r;
        }
        return a;
    }

    void append(char*& p, int n, int place = 1)
    {
        while(n / place >= 10)
            place *= 10;
        do
        {
            *p++ = char('0' + n / place % 10);
            place /= 10;
        }
        while(place);
    }

    bool product(char key)
    {
        return key == 'x' || key == '/';
    }
}

int64_t Calculator::Number::signed_top() const
{
    int64_t n = int64_t(digits) * (bottom ? bottom : 1) + top;
    return negative ? -n : n;
}

Calculator::Display Calculator::Number::format(Field editing, bool typed_zero) const
{
    Display out;
    char* p = out.text;
    if(negative && !(typed_zero && editing == whole && !digits))
        *p++ = '-';
    if(digits >= unit || typed_zero)
        append(p, digits / unit);
    if(unit > 1 || editing == decimals)
    {
        if(!digits && !typed_zero && unit == 1 && !negative)
            *p++ = '0';
        *p++ = '.';
        if(unit > 1)
            append(p, digits % unit, unit / 10);
    }
    else if(bottom || editing == numerator || editing == denominator)
    {
        if(digits && (top || editing == denominator))
            *p++ = ' ';
        if(top)
            append(p, top);
        if(bottom || editing == denominator)
            *p++ = '/';
        if(bottom)
            append(p, bottom);
    }
    if(p == out.text || (negative && p == out.text + 1 && editing == numerator))
        *p = '0';
    return out;
}

Calculator::Display Calculator::display() const
{
    return value.format(field, state == editing && leading_zero);
}

Calculator::Display Calculator::stored() const
{
    return memory.format();
}

bool Calculator::has_memory() const
{
    return memory.digits || memory.top;
}

void Calculator::move(int dx, int dy)
{
    if(cursor < 16)
    {
        int x = cursor % 4, y = cursor / 4;
        if(y && (x + dx < 0 || x + dx > 3))
            cursor = 16 + (y - 1) * 2 + (dx < 0);
        else
            cursor = (x + dx + 4) % 4 + ((y + dy + 4) % 4) * 4;
    }
    else
    {
        int x = cursor % 2, y = (cursor - 16) / 2;
        if(x + dx < 0 || x + dx > 1)
            cursor = (y + 1) * 4 + (dx < 0 ? 3 : 0);
        else
            cursor = 16 + ((y + dy + 3) % 3) * 2 + x + dx;
    }
}

// Round to nine digit positions, including zeros after the decimal point.
// Long division keeps even the largest product within a 64-bit register.
// Halfway examples in DOS include 1/1024 and 3/1024 (round to even).
Calculator::Number Calculator::decimal(int64_t n, int64_t d)
{
    uint64_t mag = n < 0 ? -n : n;
    uint64_t den = d;
    uint64_t q = mag / den, rem = mag % den;
    int unit = 1;
    while(rem && q <= limit / 10 && unit < 1000000000)
    {
        rem *= 10;
        q = q * 10 + rem / den;
        rem %= den;
        unit *= 10;
    }
    if(rem * 2 > den || (rem * 2 == den && (q & 1)))
        ++q;
    while(unit > 1 && q % 10 == 0)
    {
        q /= 10;
        unit /= 10;
    }
    if(q > limit)
    {
        error = overflow;
        return {};
    }
    return {int(q), unit, 0, 0, n < 0 && q != 0};
}

Calculator::Number Calculator::calculate(Number a, char key, Number b)
{
    bool fractions = a.bottom || b.bottom;
    if(fractions && (a.unit > 1 || b.unit > 1 || a.digits > 99 || b.digits > 99))
    {
        if(a.bottom)
            a = decimal(a.signed_top(), a.bottom);
        if(b.bottom)
            b = decimal(b.signed_top(), b.bottom);
        fractions = false;
    }
    int64_t x = a.signed_top(), y = b.signed_top();
    int64_t u = a.divisor(), v = b.divisor();
    int64_t n, d;
    if(key == '/')
    {
        if(!y)
        {
            error = zero_divisor;
            return {};
        }
        n = x * v;
        d = y * u;
        if(d < 0)
        {
            n = -n;
            d = -d;
        }
    }
    else if(key == 'x')
    {
        n = x * y;
        d = u * v;
    }
    else
    {
        n = x * v + (key == '+' ? y : -y) * u;
        d = u * v;
    }
    if(fractions)
    {
        int64_t mag = n < 0 ? -n : n;
        int64_t common = divisor(mag, d);
        int64_t top = mag % d / common;
        if(mag / d <= 99 && top <= 99 && d / common <= 999)
            return {int(mag / d), 1, int(top), top ? int(d / common) : 0, n < 0};
    }
    return decimal(n, d);
}

void Calculator::clear_entry()
{
    state = editing;
    value = {};
    field = whole;
    entered = 0;
    leading_zero = false;
}

void Calculator::start_entry()
{
    if(state != editing)
        clear_entry();
}

void Calculator::digit(int n)
{
    start_entry();
    if(field == numerator || field == denominator)
    {
        int& part = field == numerator ? value.top : value.bottom;
        if(part < (field == numerator ? 10 : 100))
            part = part * 10 + n;
    }
    else if(entered < 9)
    {
        value.digits = value.digits * 10 + n;
        if(field == decimals)
            value.unit *= 10;
        else
            leading_zero = !value.digits;
        ++entered;
    }
}

void Calculator::erase()
{
    if(state != editing)
        return;
    if(field == denominator)
    {
        if(value.bottom)
            value.bottom /= 10;
        else
            field = numerator;
    }
    else if(field == numerator)
    {
        if(value.top)
            value.top /= 10;
        else
            field = whole;
    }
    else if(field == decimals && value.unit == 1)
        field = whole;
    else if(entered)
    {
        --entered;
        value.digits /= 10;
        if(value.unit > 1)
            value.unit /= 10;
        else
            leading_zero = entered && !value.digits;
    }
    else
        value.negative = false;
}

bool Calculator::complete()
{
    if(field == numerator || (field == denominator && !value.bottom))
        error = incomplete;
    return !error;
}

void Calculator::operate(char key)
{
    if(key == '/' && field == numerator)
    {
        if(value.top)
            field = denominator;
        return;
    }
    // DOS ignores another operator while waiting for the next operand.
    if(state == pending || !complete() ||
       (!op && state == editing && field == whole && !entered && key != '='))
        return;
    if(op)
    {
        // Only two precedence levels are needed. A product can temporarily
        // defer one sum. DOS displays that product's first operand immediately.
        if(product(key) && !product(op))
        {
            subtotal = left;
            addition = op;
        }
        else
        {
            value = calculate(left, op, value);
            if(addition && !product(key) && !error)
            {
                value = calculate(subtotal, addition, value);
                addition = 0;
            }
        }
    }
    if(error)
        return;
    if(!value.digits && !value.top)
        value.negative = false;
    left = value;
    field = whole;
    op = key == '=' ? 0 : key;
    state = op ? pending : result;
}

void Calculator::dismiss()
{
    if(error == overflow || error == zero_divisor)
    {
        op = addition = 0;
        clear_entry();
    }
    error = none;
}

void Calculator::press(char key)
{
    if(error)
    {
        dismiss();
        if(key != 'C')
            return;
    }
    if(key == 'C')
    {
        if(cleared)
            op = addition = 0;
        clear_entry();
        cleared = true;
        return;
    }
    cleared = false;
    if(key >= '0' && key <= '9')
        digit(key - '0');
    else if(key == 'B')
        erase();
    else if(key == 'N')
    {
        if(state == pending)
            clear_entry();
        value.negative = !value.negative;
    }
    else if(key == '.')
    {
        start_entry();
        if(field == whole && entered < 9)
            field = decimals;
    }
    else if(key == 'F')
    {
        start_entry();
        if(field == whole && entered <= 2)
        {
            leading_zero = false;
            field = numerator;
        }
    }
    else if(key == 'S')
    {
        if(complete())
        {
            memory = value;
            if(state != pending)
                state = result;
            field = whole;
        }
    }
    else if(key == 'R')
    {
        value = memory;
        field = whole;
        state = result;
    }
    else if(product(key) || key == '+' || key == '-' || key == '=')
        operate(key);
}

bool Calculator::copy(const char* format, int& output)
{
    if(error)
        return false;
    operate('=');
    if(error)
        return false;
    error = no_fit;
    if(value.negative && *format != '-')
        return false;
    int places = 1, scale = 1;
    bool mixed = false, fraction = false, point = false;
    for(auto p = format; *p; ++p)
    {
        if(*p == '#')
        {
            places *= 10;
            if(point || fraction)
                scale *= 10;
        }
        mixed |= *p == ' ';
        fraction |= *p == '/';
        point |= *p == '.';
    }
    int64_t mag = value.signed_top();
    if(mag < 0)
        mag = -mag;
    int64_t den = value.divisor(), encoded;
    if(fraction)
    {
        int64_t common = divisor(mag, den);
        mag /= common;
        den /= common;
        int64_t units = mixed ? mag / den : 0;
        int64_t top = mixed ? mag % den : mag;
        if(top > 99 || den >= scale)
            return false;
        encoded = (units * 100 + top) * scale + den;
    }
    else
    {
        if(mag * scale % den)
            return false;
        encoded = mag * scale / den;
    }
    if(encoded >= places)
        return false;
    output = value.negative ? -int(encoded) : int(encoded);
    error = none;
    return true;
}
}

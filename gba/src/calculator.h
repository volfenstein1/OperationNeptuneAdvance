#ifndef REEF_CALCULATOR_H
#define REEF_CALCULATOR_H

#include <stdint.h>

namespace reef
{
// The DOS calculator has a nine-digit decimal field and a separate fraction
// editor. Keep entered precision (including trailing zeros) until an operation
// actually produces a new number. The host tests use the same code as the GBA.
class Calculator
{
public:
    enum Error { none, zero_divisor, overflow, incomplete, no_fit };
    enum Field { whole, decimals, numerator, denominator };
    static constexpr char keys[] = "789/456x123-0.=+FNSRBC";
    static constexpr int count = sizeof(keys) - 1;
    int cursor = 12;
    char op = 0;
    Error error = none;
    Field field = whole;

    // Four columns of numbers and operators. Two additional columns of
    // function keys line up with the bottom three rows, below memory.
    void move(int dx, int dy);
    void press(char key);
    void dismiss();

    // Transfer a complete result without judging the answer. A failed
    // transfer leaves both the typed answer and the calculator value intact.
    bool copy(const char* format, int& output);

    struct Display
    {
        char text[16] = {};
    };

    [[nodiscard]] Display display() const;
    [[nodiscard]] Display stored() const;
    [[nodiscard]] bool has_memory() const;
    [[nodiscard]] bool waiting() const { return state == pending; }
    [[nodiscard]] bool needs_bottom() const { return field == denominator && !value.bottom; }
    [[nodiscard]] bool has_result() const { return state == result; }

private:
    struct Number
    {
        int digits = 0, unit = 1;   // Decimal value = digits / unit.
        int top = 0, bottom = 0;    // Fractional part of a mixed number.
        bool negative = false;

        [[nodiscard]] int64_t signed_top() const;
        [[nodiscard]] int divisor() const { return bottom ? bottom : unit; }
        [[nodiscard]] Display format(Field editing = whole, bool typed_zero = false) const;
    };

    enum State { editing, pending, result };
    State state = editing;
    bool cleared = false, leading_zero = false;
    int entered = 0;
    Number value, memory, left, subtotal;
    char addition = 0;

    void start_entry();
    void clear_entry();
    void digit(int n);
    void erase();
    void operate(char key);
    [[nodiscard]] bool complete();
    [[nodiscard]] Number decimal(int64_t n, int64_t d);
    [[nodiscard]] Number calculate(Number a, char key, Number b);
};
}
#endif

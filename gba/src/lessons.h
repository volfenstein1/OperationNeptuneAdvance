#ifndef REEF_LESSONS_H
#define REEF_LESSONS_H

namespace reef
{
struct Lesson
{
    int bank, row;
    const char* title;
    const char* prompt;
    const char* data;
    const char* hint;
    int value;                 // Signed digits, punctuation supplied by format.
    const char* format = "####";
    int weights = 0;           // Ballast panel type, 1 = small, 2 = binary, 3 = cents.

    const char* worked = "";

    int weight(int index) const
    {
        static constexpr int small[] = {1,1,1,1,5,5,10,25,25,25};
        return weights == 2 ? 1 << index : small[index];
    }

    int ballast_solution() const
    {
        int selected = 0, left = value;
        for(int i = 9; i >= 0; --i)
            if(weight(i) <= left)
            {
                left -= weight(i);
                selected |= 1 << i;
            }
        return selected;
    }

    bool fraction() const
    {
        for(auto p = format; *p; ++p)
            if(*p == '/')
                return true;
        return false;
    }

    bool can_copy() const { return !weights; }

    int limit() const
    {
        int top = 1;
        for(auto p = format; *p; ++p)
            if(*p == '#')
                top *= 10;
        return top / 10;
    }

    bool accepts(int input) const
    {
        if(input == value)
            return true;
        if((input < 0) != (value < 0))
            return false;
        for(auto p = format; *p; ++p)
            if(*p == '/')
            {
                // DOS includes hundredths expressed as fractions over 100.
                int scale = 1;
                for(++p; *p; ++p)
                    scale *= 10;
                int a = input < 0 ? -input : input;
                int b = value < 0 ? -value : value;
                int da = a%scale, db = b%scale;
                if(!da || !db)
                    return false;
                int na = a/(scale*100)*da + a/scale%100;
                int nb = b/(scale*100)*db + b/scale%100;
                return na*db == nb*da;
            }
        return false;
    }
};

}
#endif

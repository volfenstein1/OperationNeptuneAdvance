"""Decode NEP002 records into handheld question cards using exact arithmetic."""

import json
from fractions import Fraction as F
from itertools import pairwise


def rows(raw):
    if not raw[0]:
        return
    size, tail = divmod(len(raw)-1, raw[0])
    assert size and not tail
    for start in range(1, len(raw), size):
        yield raw[start:start+size]


def number(raw, i):
    # Fixed-point and mixed-number records occupy the same seven bytes.
    if raw[i] == 1:
        sign = -1 if raw[i+6] == 255 else 1
        whole, num = (int.from_bytes(raw[j:j+1], "little", signed=sign < 0) for j in (i+2,i+3))
        return F(whole) + F(num, raw[i+4])
    assert raw[i] == 0
    return F(int.from_bytes(raw[i+3:i+7], "little", signed=True), 10**raw[i+2])


def display(value, fraction=False):
    value = F(value)
    if value.denominator == 1:
        return str(value.numerator)
    if fraction:
        if value < 0:
            return "-" + display(-value, True)
        whole, rest = divmod(value.numerator, value.denominator)
        return (f"{whole} " if whole else "") + f"{rest}/{value.denominator}"
    for places in range(1, 6):
        scaled = value * 10**places
        if scaled.denominator == 1:
            digits = str(abs(int(scaled))).zfill(places+1)
            return ("-" if value < 0 else "") + digits[:-places] + "." + digits[-places:]
    raise ValueError(value)


def encode(text):
    if "/" in text:
        whole, _, frac = text.lstrip("-").rpartition(" ")
        num, den = frac.split("/")
        assert len(num) <= 2 and len(whole) <= 2 and len(den) <= 3
        width = max(2, len(den))
        sign = "-" if text.startswith("-") else ""
        return int(sign + whole + num.zfill(2) + den.zfill(width)), sign + ("## " if whole else "") + "##/" + "#"*width
    whole, _, decimals = text.lstrip("-").partition(".")
    pattern = "-" if text.startswith("-") else ""
    pattern += "#"*max(1 if decimals else 4, len(whole))
    if decimals:
        pattern += "." + "#"*len(decimals)
    return int(text.replace(".", "")), pattern


def decode(bank, r):
    topic, level = divmod(bank-40, 4)
    u = lambda i: int.from_bytes(r[i:i+2], "little")
    n = lambda i: number(r, i)
    d = lambda i: display(n(i), r[i] == 1)
    weights = 0
    if topic == 1:
        title, prompt = "CANISTER ACCESS", "What number comes next?"
        data = "Find the pattern."
        op = r[28]
        hint = ("Add ", "Subtract ", "Multiply by ", "Divide by ", "Check changing steps.")[min(op,4)]
        if op < 4:
            hint += d(29)
            a, b = n(21), n(29)
            if op == 0 and b < 0:
                hint = f"Subtract {-b}."
            assert n(36) == (a+b, a-b, a*b, a/b if b else None)[op]
        else:
            step = 1 if op == 4 else 2
            hint = f"Step grows by {step}."
            assert n(36)-n(21) == n(21)-n(14)+step
        answer = d(36)
    elif topic == 2:
        title, prompt = "SPEED LOG", "Average speed in MPH?"
        data, hint = "Use all six bars.", "Sum divided by six."
        assert n(7) == F(sum(r[:6]), 6)
        answer = d(7)
    elif topic == 3:
        title = "TRAVEL TIME"
        prompt = "Travel time in hours?" if level == 0 else "Travel time in minutes?"
        data = f"{r[0]} miles at {r[1]} MPH"
        hint = "Miles / MPH" if level == 0 else "Miles / MPH x 60"
        assert n(2) == F(r[0], r[1])
        answer = d(2 if not level else 9)
        assert F(answer) == n(2)*(60 if level else 1)
    elif topic == 4:
        title, prompt = "WATER PRESSURE", "Pressure in PSI?"
        data, hint = f"Depth {u(0)} ft", "Divide depth by 2."
        assert u(2)*2 == u(0)
        answer = str(u(2))
    elif topic == 5:
        title, prompt = "POWER SUPPLY", f"Energy at {d(0)} MPH in kJ?"
        data, hint = f"For {d(7)} " + ("hour" if n(7) == 1 else "hours"), "Multiply time by rate."
        assert n(7)*n(14) == n(21)
        answer = d(21)
    elif topic == 6:
        title, prompt = "DEPTH SOUNDER", "Distance to bottom in feet?"
        data, hint = "Read the echo time.", "Halve the round trip."
        assert n(0)*2500 == n(14)
        answer = d(14)
    elif topic == 7:
        title = "CAPSULE INVENTORY"
        prompt = ("Total mass in grams?", "Ounces to pounds?", "Grams to kilograms?", "Ounces to pounds?")[level]
        data = "Use all five pieces."
        factor = (1,16,1000,16)[level]
        hint = "Add all five masses." if factor == 1 else f"Divide sum by {factor}."
        assert sum(n(i) for i in range(0,35,7)) == factor*n(42)
        answer = d(42)
    elif topic == 8:
        title = "DEPTH CONVERSION"
        source, dest, factor = (("ft","inches",12),("ft","yards",F(1,3)),
                                ("fathoms","feet",6),("m","km",F(1,1000)),("ft","fathoms",F(1,6)))[r[0]]
        prompt, data = f"Depth in {dest}?", f"Gauge in {source}."
        hint = f"Multiply by {factor}."
        assert n(1)*factor == n(8)
        answer = d(8)
    elif topic == 9:
        title = "NAVIGATION"
        axis = "latitude" if r[0] else "longitude"
        i = 1 + 7*r[0]
        prompt, data = f"Difference in {axis}?", "Compare the two dots."
        hint = "Larger minus smaller."
        assert abs(n(i)-n(i+14)) == n(29)
        answer = d(29)
    elif topic == 10:
        title, prompt = "VOLCANO", "Seconds until eruption?"
        data, hint = "Read the heat sensor.", "Rise divided by rate."
        assert n(0)-n(7) == n(14)*n(28)
        answer = d(28)
    elif topic == 11:
        title = "RADIO SIGNALS"
        src, dest, units = {(0,0):("hour","Minutes",60), (1,1):("day","Hours",24),
                            (0,2):("hour","Seconds",3600), (2,1):("week","Hours",168)}[r[2],r[3]]
        prompt, data = f"{dest} between calls?", f"{u(0)} calls per {src}"
        hint = f"Divide {units} by {u(0)}."
        assert u(0)*u(4) == units
        answer = str(u(4))
    elif topic == 12:
        title, prompt = "REFRIGERATOR", "New temperature in ~F?"
        start, change, end = [x if x<128 else x-256 for x in r]
        assert abs(end-start) == change
        data = ("Raise" if end > start else "Lower") + f" by {change}~F"
        hint = "Check the sign."
        answer = str(end)
    elif topic == 13:
        title = "TEMPERATURE"
        src, dest = ("C","F") if r[14] else ("F","C")
        prompt, data = f"Temperature in ~{dest}?", f"Read the ~{src} scale."
        hint = "C x 9/5 + 32" if r[14] else "(F - 32) x 5/9"
        assert n(7) == (n(0)*9/5+32 if r[14] else (n(0)-32)*5/9)
        answer = d(7)
    elif topic == 14:
        title = "BARNACLE MONITOR"
        prompt = ("Fraction" if level == 1 else "Percent") + " unhealthy?"
        data, hint = "Use the color key.", "Unhealthy / total."
        assert n(2) == F(r[1],r[0])*(1 if level == 1 else 100)
        answer = d(2)
    elif topic == 15:
        title = "ROUNDING"
        unit = ("one","ten","hundred","tenth","hundredth","thousandth")[r[7]]
        prompt, data = f"Round to nearest {unit}.", "Read the mass."
        hint = "5 or more rounds up."
        scale = F(10)**(0,-1,-2,1,2,3)[r[7]]
        assert (n(0)*scale + F(1,2))//1 == n(8)*scale
        answer = d(8)
    elif topic == 16:
        title, prompt = "DISTANCE TRAVELED", "Total miles traveled?"
        data = "Read the chart."
        if u(2):
            data = "Use both rows."
            prompt = "Total miles (MPH x hours)?"
        hint = "Multiply speed by time."
        assert u(0)*n(12)+u(2)*n(19) == n(40)
        answer = d(40)
    elif topic == 17:
        title = "FOOD SUPPLY"
        percent = r[1] == 0
        prompt = ("Percent" if percent else "Fraction") + (" canned or frozen?" if level == 3 else " canned?")
        part = (F(1,3),F(1,2),F(1,4))[r[0]] if level != 3 else (F(0),F(3,4),F(1,2))[r[0]]
        data = "Use the color key."
        hint = "Subtract from one."
        if percent and r[0] == 0:
            prompt = "Canned, nearest percent?"
        assert n(1) == (round(part*100) if percent else part)
        answer = d(1)
    elif topic == 18:
        title, prompt = "OIL SUPPLY", "Gallons of oil left?"
        data, hint = "Count the lit marks.", "Multiply by fraction."
        assert F(r[0]*u(1),10) == n(10)
        answer = d(10)
    elif topic == 19:
        unit = ("inches", "inches", "cm", "mm")[r[0]]
        title, prompt = "WINDOW DAMAGE", f"Length of crack in {unit}?"
        data, hint = "Measure the black line.", "Subtract the marks."
        assert abs(n(1)-n(8)) == n(36)
        # Voyager's quarter-inch ruler stores a fraction. The recorded
        # Hammerhead 2 input uses decimal inches (2.25 for 2 1/4).
        answer = display(n(36)) if bank == 117 else d(36)
    elif topic == 20:
        title = "WATER TOXICITY"
        direction = "increase" if u(0) > u(2) else "decrease"
        prompt = ("Percent" if level else "PPM") + f" {direction}?"
        data = "Compare both bars."
        hint = "Change / old x 100" if level else "Subtract readings."
        assert u(4) == abs(u(0)-u(2))
        assert n(13) == (F(100*u(4),u(2)) if level else u(4))
        answer = d(13)
    elif topic == 21:
        title, prompt = "WATER TANK", "Days of water left?"
        if u(0):
            quantity, unit = u(0), "L"
            factor, rate, daily = (1000,2000,"ml") if level else (1,3,"L")
        else:
            quantity, unit = u(4), "gal"
            factor, rate, daily = ((1,2,"gal"),(4,8,"qt"),(8,16,"pt"),(16,48,"cups"))[level]
        data = f"Use {rate} {daily} a day."
        hint = f"{factor} {daily} per {unit}." if factor != 1 else "Supply / daily use."
        assert quantity*factor == u(12)*rate
        answer = str(u(12))
    elif topic == 22:
        title, prompt = "HEADING", "New heading in degrees?"
        turn = "right" if r[4] else "left"
        data, hint = f"Turn {u(0)}~ {turn}.", "Wrap at 360."
        assert (u(2)+(1 if r[4] else -1)*u(0))%360 == u(5)%360
        answer = str(u(5))
    elif topic == 23:
        title, prompt = "BALLAST", ("Port" if r[3] else "Starboard") + " ballast in lb?"
        data, hint = f"{r[0]}% of {u(1)} lb", "Total x percent / 100"
        assert n(11)*100 == r[0]*u(1)
        answer = d(11)
    elif topic == 24:
        title = "CLOCK"
        prompt = ("Arrival" if r[0] else "Departure") + " time in HHMM?"
        if r[0]:
            data = f"{u(9):04}, {r[0]} mi at {r[1]} MPH"
            hint = "Add distance / speed."
            assert n(2)*r[1] == r[0]
        else:
            data, hint = f"{u(9):04} now, {d(2)} h ago", "Subtract travel time."
        minutes = lambda x: x//100*60 + x%100
        assert (minutes(u(9))+(1 if r[0] else -1)*60*n(2))%1440 == minutes(u(11))%1440
        answer = str(u(11))
    elif topic == 25:
        title = "TOXICITY LEVEL"
        if not level:
            time = "1100" if r[18] else "1000"
            prompt, data = f"PPM above normal at {time}?", "Normal is 1200 PPM."
            hint = "Subtract normal."
            assert u(14)-1200 == u(16)
        else:
            prompt, hint = "Minutes above 1200 PPM?", "10 min per interval."
            series = [u(i) for i in range(0,14,2)]
            spans = [max(x,y)>1200 for x,y in pairwise(series)]
            assert sum(spans)*10 == u(16)
            data = "Read the time scale."
        answer = str(u(16))
    elif topic in (26,27):
        title, prompt = "ENGINE SPEED", "New speed in MPH?"
        change = d(1) + ("" if r[1] else "%")
        data = ("Raise" if topic == 27 else "Lower") + f" by {change}"
        hint = "Add the gain." if topic == 27 else "Subtract the loss."
        assert r[-2] == r[0]*n(1)/(1 if r[1] else 100)
        assert r[-1] == r[0]+(1 if topic == 27 else -1)*r[-2]
        answer = str(r[-1])
    elif topic in (28,29):
        title = "BALLAST"
        weights = (1,2,3,2)[level]
        answer = display(F(u(0),100)) if weights == 3 else str(u(0))
        prompt = ("Add " if topic == 28 else "Remove ") + answer + " lb."
        data, hint = "", "Try large weights first."
        assert 0 < u(0) <= (1023 if weights == 2 else 99)
        if weights == 3:
            answer = f"0.{u(0):02}"
    elif topic == 30:
        title = "FOOD STORAGE"
        volume = r[0]*r[1]*r[2]
        prompt = "One-foot cubes to fill?" if level == 2 else "One-foot cubes left?"
        data = "Count all the cubes."
        if level == 2:
            data = "Fill the empty space."
            volume = 192-volume
        if level == 3:
            volume += r[12]
        hint = "Length x width x height"
        assert volume == u(10)
        answer = str(u(10))
    elif topic == 31:
        title = "SEARCH GRID"
        kind = r[9]
        area = r[1]*r[2]
        if kind in (3,4,8,9):
            area //= 2
        data = "Each square is 1 km wide."
        if kind in (5,8,9):
            area += r[4]*r[5]
        if kind == 2:
            prompt, hint = "Perimeter in km?", "Add all four sides."
            area = 2*(r[1]+r[2])
        elif kind in (1,4,9):
            prompt, hint = "Of 100 sq km, how many left?", "100 minus area."
            area = 100-area
        else:
            prompt, hint = "Area searched in sq km?", "Half for triangles."
        assert area == r[8]
        answer = str(r[8])
    elif topic in (32,33):
        title = "SEARCH GRID"
        what = "searched"
        prompt = ("Fraction" if r[9] else "Decimal") + f" {what}?"
        data = "Use the shaded area."
        hint = "Part divided by total."
        assert n(9) == F(r[0],r[1])
        answer = d(9)
    else:
        raise ValueError(bank)

    # Keep the final step visible alongside the original operands. Show
    # mixed numbers as printed values, without digit-entry padding.
    if topic == 1:
        if op < 4:
            operator = ("+", "-", "x", "/")[op]
            term = d(29)
            if b < 0 and op == 0:
                operator, term = "-", str(-b)
            elif b < 0:
                term = f"({term})"
        else:
            operator, term = "+", str(n(36)-n(21))
        expression = f"{d(21)} {operator} {term}"
    elif topic == 2:
        expression = f"{sum(r[:6])} / 6"
    elif topic == 3:
        expression = f"{r[0]} / {r[1]}" + (" x 60" if level else "")
    elif topic == 4:
        expression = f"{u(0)} / 2"
    elif topic == 5:
        expression = f"{d(14)} x {d(7)}"
    elif topic == 6:
        expression = f"5000 x {d(0)} / 2"
    elif topic == 7:
        expression = (f"{d(35)} / {factor}" if factor != 1 else
                      " + ".join(d(i) for i in range(0,35,7)))
    elif topic == 8:
        expression = f"{d(1)} x {factor}"
    elif topic == 9:
        a,b = sorted((n(i),n(i+14)), reverse=True)
        expression = f"{display(a)} - {display(b)}"
    elif topic == 10:
        expression = f"{d(21)} / {d(14)}"
    elif topic == 11:
        expression = f"{units} / {u(0)}"
    elif topic == 12:
        expression = f"{start} {'+' if end>start else '-'} {change}"
    elif topic == 13:
        expression = f"{d(0)} x 9/5 + 32" if r[14] else f"({d(0)} - 32) x 5/9"
    elif topic == 14:
        expression = f"{r[1]} / {r[0]}" + (" x 100" if level != 1 else "")
    elif topic == 15:
        expression = f"Round {d(0)}"
    elif topic == 16:
        expression = f"{d(26)} + {d(33)}" if u(2) else f"{u(0)} x {d(12)}"
    elif topic == 17:
        expression = f"1 - {1-part}"
        if percent:
            expression = f"({expression}) x 100"
    elif topic == 18:
        expression = f"{r[0]}/10 x {u(1)}"
    elif topic == 19:
        expression = f"{d(1)} - {d(8)}" if n(1)>n(8) else f"{d(8)} - {d(1)}"
    elif topic == 20:
        expression = (f"{u(4)} / {u(2)} x 100" if level else
                      f"{max(u(0),u(2))} - {min(u(0),u(2))}")
    elif topic == 21:
        expression = f"{quantity*factor} / {rate}"
    elif topic == 22:
        expression = f"{u(2)} {'+' if r[4] else '-'} {u(0)}"
        turn = u(2)+(1 if r[4] else -1)*u(0)
        if turn != u(5):
            expression += " + 360" if turn < 0 else " - 360"
    elif topic == 23:
        expression = f"{u(1)} x {r[0]} / 100"
    elif topic == 24:
        answer = answer.zfill(4)
        expression = f"{u(9):04} {'+' if r[0] else '-'} {int(n(2)*60)} min"
    elif topic == 25:
        expression = f"{u(14)} - 1200" if not level else f"{u(14)} x 10"
    elif topic in (26,27):
        expression = f"{r[0]} {'+' if topic==27 else '-'} {r[-2]}"
    elif topic in (28,29):
        remaining = u(0)
        terms = []
        for mass in ([1<<i for i in range(10)] if weights == 2 else [1,1,1,1,5,5,10,25,25,25])[::-1]:
            if remaining >= mass:
                remaining -= mass
                terms.append(str(mass))
        assert not remaining
        expression = "+".join(terms)
        if weights == 3:
            expression = f"({expression})/100"
    elif topic == 30:
        expression = (f"192 - {u(3)}" if level == 2 else f"{u(3)} + {r[12]}" if level == 3
                      else f"{r[0]} x {r[1]} x {r[2]}")
    elif topic == 31:
        if kind in (1,4,9):
            expression = f"100 - {100-area}"
        elif kind == 2:
            expression = f"2 x ({r[1]} + {r[2]})"
        elif kind in (5,8):
            expression = f"{r[3]} + {r[6]}"
        else:
            expression = f"{r[1]} x {r[2]}" + (" / 2" if kind == 3 else "")
    else:
        expression = f"{r[0]} / {r[1]}"
    worked = f"{expression} = {answer}"
    if len(worked)>30:
        worked = f"{expression}={answer}"
    assert len(worked)<=44, worked

    value, pattern = encode(answer)
    if topic == 5 and pattern == "####" and value < 100:
        pattern = "##"
    assert len(prompt) <= 32 and len(data) <= 32 and len(hint) <= 28, (prompt, data, hint)
    return title, prompt, data, hint, value, pattern, weights, worked


def build(puzzles, destination):
    offsets, cards = [], []
    for bank in range(44,176):
        offsets.append(len(cards))
        for index, raw in enumerate(rows(puzzles[bank])):
            try:
                card = decode(bank, raw)
            except Exception as error:
                raise ValueError(f"Invalid DOS question {bank}/{index}") from error
            fields = ", ".join(json.dumps(field) for field in (bank,index,*card))
            cards.append("    {" + fields + "},")
    offsets.append(len(cards))
    content = ["// Generated from NEP002.DAT by tools/question_banks.py.",
               "namespace reef {", "inline constexpr int bank_offsets[] = {",
               "    " + ", ".join(map(str,offsets)), "};",
               "inline constexpr Lesson bank_lessons[] = {", *cards, "};", "}", ""]
    destination.write_text("\n".join(content))
    print(f"Decoded {len(cards)} questions across {len(set(offsets))-1} populated banks.")

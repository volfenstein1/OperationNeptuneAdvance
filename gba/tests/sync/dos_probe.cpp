// Test-only adapter linked into DOSBox 0.74-3. No guest memory writes.
// The release-specific offsets below are relative to the original MZ file.
#include "dosbox.h"
#include "pic.h"
#include "mem.h"
#include "regs.h"
#include "keyboard.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>

static int tick, samples;
static unsigned char inputs[3000];
static size_t length;
static unsigned step_start;
static FILE *dialog;

static FILE *open_file(const char *name, const char *mode)
{
    FILE *file = fopen(name, mode);
    if (!file)
    {
        perror(name);
        exit(2);
    }
    return file;
}

// Optional station replay. Inputs use the standard keyboard queue. The
// observer never changes DOS state, including the random selection.
static FILE *lessons, *feedback;
static unsigned game_data;
static unsigned next_press, release_at;
static int lock_stage;
static KBD_KEYS station_key;

static void event(const char *what, int a = 0, int b = 0)
{
    fprintf(lessons, "%d %u %s %d %d\n", tick - 2, unsigned(PIC_Ticks), what, a, b);
    fflush(lessons);
}

static void station_frame(const char *label)
{
    unsigned char screen[64000];
    MEM_BlockRead(0xa0000, screen, 64000);
    FILE *f = open_file(label, "wb");
    fwrite(screen, 1, sizeof screen, f);
    fclose(f);
}

static void station_timer()
{
    if (release_at && PIC_Ticks >= release_at)
    {
        KEYBOARD_AddKey(station_key, false);
        release_at = 0;
    }
    if (next_press && PIC_Ticks >= next_press)
    {
        if (lock_stage == 1)
            station_frame("station.vga");
        if (lock_stage == 4)
            station_frame("delivery.vga");
        station_key = lock_stage == 2 || lock_stage == 3 ? KBD_space : KBD_enter;
        event("press", lock_stage, station_key == KBD_space);
        KEYBOARD_AddKey(station_key, true);
        release_at = PIC_Ticks + 40;
        next_press = lock_stage == 4 ? PIC_Ticks + 2000 : 0;
    }
}

static void observe_lesson(unsigned off, unsigned data)
{
    if (off == 0xfc92)
    {
        event("lesson", mem_readb(data + 0xa87b) * 256 + mem_readw(SegPhys(ss) + reg_bp + 4), reg_si);
    }
    if (off == 0x156fb && !lock_stage)
    {
        unsigned row = 16 * mem_readw(data + 0xab32) + mem_readw(data + 0xab30);
        unsigned char record[47];
        MEM_BlockRead(row, record, sizeof record);
        FILE *f = open_file("station.bin", "wb");
        fwrite(record, 1, sizeof record, f);
        fclose(f);
        event("station", record[0], mem_readb(data + 0xa87b));
        lock_stage = 1;
        next_press = PIC_Ticks + 1200;
    }
    if (off == 0x15cfb && (lock_stage == 1 || lock_stage == 2) && !next_press)
    {
        int wanted = mem_readw(SegPhys(ss) + reg_bp - 6);
        int actual = mem_readb(data + 0xab2f);
        if (actual == wanted && lock_stage == 1 + mem_readw(SegPhys(ss) + reg_bp + 4))
        {
            event("dial", actual, wanted);
            station_frame(lock_stage == 1 ? "lock1.vga" : "lock2.vga");
            ++lock_stage;
            next_press = PIC_Ticks + 12;
        }
    }
    if (off == 0x1574c)
        event("accepted", 1);
    if (off == 0x1578c && lock_stage == 3)
    {
        event("accepted", 2);
        lock_stage = 4;
        next_press = PIC_Ticks + 10000;
    }
}

static KBD_KEYS dialog_key(char key)
{
    if (key >= '1' && key <= '9')
        return KBD_KEYS(KBD_1 + key - '1');
    switch (key)
    {
    case '0': return KBD_0;
    case 'e': return KBD_enter;
    case 'x': return KBD_esc;
    case 's': return KBD_space;
    case 'l': return KBD_left;
    case 'r': return KBD_right;
    case 'u': return KBD_up;
    case 'd': return KBD_down;
    case 'H': return KBD_f;
    case 'w': return KBD_period;
    case 'p': return KBD_minus;
    case 'n': return KBD_n;
    case '/': return KBD_slash;
    case '+': return KBD_kpplus;
    case '*': return KBD_kpmultiply;
    case '=': return KBD_equals;
    case 'C': return KBD_c;
    case 'S': return KBD_s;
    case 'R': return KBD_r;
    case 'b': return KBD_backspace;
    default: fprintf(stderr, "Unknown dialog key %c\n", key); exit(5);
    }
}

// Times are relative to the last completed swimming step. Dialogs keep
// running at the DOS timer rate while swimming and patrols are frozen.
static void dialog_timer()
{
    static int at, count;
    static unsigned start, pressed;
    static char keys[80], label[48];
    if (!count)
    {
        if (fscanf(dialog, "%d %u %79s %47s", &at, &start, keys, label) != 4)
            return;
        count = strlen(keys);
    }
    if (!pressed)
    {
        if (at < tick - 2)
        {
            fprintf(stderr, "Missed dialog %s at tick %d\n", label, at);
            exit(5);
        }
        if (at > tick - 2 || PIC_Ticks < step_start + start)
            return;
        // A tutorial can close mid-step. Key-up still belongs to this
        // physical press even if the next swimming tick has already begun.
        pressed = PIC_Ticks;
        static FILE *log = open_file("dos.events", "w"), *menus = open_file("dos.menus", "wb");
        static unsigned char screen[64000];
        MEM_BlockRead(0xa0000, screen, 64000);
        fwrite(screen, 1, sizeof screen, menus);
        fprintf(log, "%d %s %u %d %s\n", at, label, unsigned(PIC_Ticks), samples, keys);
        fflush(log);
        if (feedback)
        {
            fprintf(feedback, "%d %u %s %d %d %d\n", at, start, label,
                    int(mem_readb(game_data + 0x59e3)), int(mem_readb(game_data + 0x59eb)),
                    int(mem_readb(game_data + 0xab2f)));
            fflush(feedback);
            fflush(menus);
        }
    }
    unsigned ms = PIC_Ticks - pressed;
    if (keys[0] == '.')
    {
        pressed = 0;
        count = 0;
        return;
    }
    if (ms % 130 == 0 || ms % 130 == 45)
        KEYBOARD_AddKey(dialog_key(keys[ms / 130]), ms % 130 == 0);
    if (ms == 130u * (count - 1) + 80)
    {
        // Ballast controls can release an arrow that is still needed for
        // the next thrust. Press it again before returning to the sea.
        if (strpbrk(keys, "lrud"))
        {
            const KBD_KEYS arrows[] = {KBD_right, KBD_left, KBD_up, KBD_down};
            for (int i = 0; i < 4; ++i)
                if (inputs[at] & (16 << i))
                    KEYBOARD_AddKey(arrows[i], true);
        }
        pressed = 0;
        count = 0;
    }
}

// Fresh local player. Skip the introduction, type ABC, choose Voyager,
// and acknowledge the instructions. /P selects the sector on launch.
void compare_timer()
{
    // Opt-in presentation trace. Sample the unmodified VGA framebuffer at 25 Hz.
    static const char *scene = getenv("NEPTUNE_SCENE");
    if (scene)
    {
        unsigned now = PIC_Ticks;
        unsigned start = atoi(scene);
        if (now >= start && now % 40 == 0)
        {
            static FILE *out = open_file("scene.vga", "wb");
            unsigned char pixels[64000];
            MEM_BlockRead(0xa0000, pixels, sizeof pixels);
            fwrite(pixels, 1, sizeof pixels, out);
        }
        // Leave Enter alone during the Expert recovery. After the crew
        // assembles it would dismiss the scene before the music loops.
        static const bool recovery = getenv("NEPTUNE_RECOVERY") != nullptr;
        if (now >= start + (recovery ? 64000 : start ? 40000 : 125000))
            exit(0);
        if (!start)
            return;
        if (!recovery && now > start + 9000 && (now % 3000 == 0 || now % 3000 == 60))
            KEYBOARD_AddKey(KBD_enter, now % 3000 == 0);
    }
    static const struct
    {
        unsigned time;
        KBD_KEYS key;
    } menu[] = {{1300, KBD_esc},   {2200, KBD_a},     {2360, KBD_b},    {2520, KBD_c},
                {2680, KBD_enter}, {3700, KBD_enter}, {8100, KBD_enter}};
    for (auto event : menu)
    {
        if (PIC_Ticks == event.time)
            KEYBOARD_AddKey(event.key, true);
        if (PIC_Ticks == event.time + 60)
            KEYBOARD_AddKey(event.key, false);
    }
    if (lessons)
        station_timer();
    if (dialog && tick >= 2)
        dialog_timer();
    if (PIC_Ticks > (dialog ? 460000u : 54000u))
    {
        fprintf(stderr, "DOS did not finish the input script (tick %d)\n", tick);
        exit(3);
    }
}

void compare_audio(const void *buf, unsigned n)
{
    static FILE *audio = open_file("dos.pcm", "wb");
    fwrite(buf, 4, n, audio);
    samples += n;
}

static void controller(int t)
{
    static int prior;
    const KBD_KEYS keys[] = {KBD_space, KBD_NONE, KBD_NONE, KBD_NONE,
                             KBD_right, KBD_left, KBD_up,   KBD_down};
    int next = inputs[t];
    for (int i = 0; i < 8; ++i)
        if ((prior ^ next) & (1 << i))
            KEYBOARD_AddKey(keys[i], next & (1 << i));
    prior = next;
}

void compare_cpu(unsigned pc, unsigned data)
{
    unsigned off = pc + 0x26a30 - data;
    if (off >= 0x72dc && off <= 0x7902)
    {
        // Sound wrappers in the English MZ. Filter unrelated code using the
        // prologue of the one-shot wrapper. Observe arguments before calls.
        static bool audio = getenv("NEPTUNE_AUDIO") != nullptr;
        if (audio && (off == 0x72dc || off == 0x730b || off == 0x752a ||
                      off == 0x73c2 || off == 0x770c || off == 0x774a ||
                      off == 0x733b || off == 0x775b || off == 0x784c || off == 0x7902) &&
            mem_readd(data - 0x26a30 + 0x72dc) == 0x80ec8b55)
        {
            static FILE *log = open_file("dos.sound", "w");
            unsigned room = mem_readb(data + 0x9b23), row = data + 0x592b + 9 * room;
            unsigned arg = mem_readw(SegPhys(ss) + reg_sp + (off == 0x730b ? 6 : 4));
            unsigned mask = mem_readw(row + 2), period = mem_readw(row + 7);
            const char *event;
            switch (off)
            {
            case 0x72dc: event = "fx"; break;
            case 0x730b: event = "repeat"; break;
            case 0x733b: event = "cancel"; arg = reg_bx; break;
            case 0x752a: event = arg ? "launch" : "room"; break;
            case 0x73c2: event = "phrase"; arg = 0; break;
            case 0x770c: event = "play"; break;
            case 0x784c:
            case 0x7902:
                event = "orchestration";
                arg = off == 0x7902 ? 0 : (mem_readw(data + 0x58b5) + 1) % 9;
                mask = mem_readw(data + mem_readw(data + 0x5927) + 2 * arg);
                period = mem_readw(data + 0xa28 + 2 * mem_readw(data + 0x5923));
                break;
            default: event = "stop"; arg = mem_readw(data + 0x8fc); break;
            }
            fprintf(log, "%u %d %d %s %u %u %u %d %u %u\n", unsigned(PIC_Ticks),
                    samples, tick - 2, event, arg, room, mask,
                    int((signed char)mem_readb(row + 6)), mem_readw(data + 0x5921),
                    period);
        }
    }
    if (lessons && off >= 0xfc92 && off <= 0x15cfb)
        observe_lesson(off, data);
    // Queue the next keys after thrust is consumed so diagonals have time
    // to reach both interrupt handlers, even across a room load.
    if (off == 0xc6fb && tick > 0)
        controller(tick - 1);
    if (off == 0xc56b && tick > 1)
    {
        // Record the actual keyboard state at the DOS thrust calculation.
        // A diagonal can arrive over two keyboard interrupts. Space is the
        // buffered key read at 0xc36c. Replay what the game really received.
        static FILE *keys = open_file("keys.bin", "wb");
        int k = mem_readw(SegPhys(ss) + reg_bp - 0x14) == 32;
        if (mem_readw(data + 0xac))
            k |= 16;
        if (mem_readw(data + 0xaa))
            k |= 32;
        if (mem_readw(data + 0xa6))
            k |= 64;
        if (mem_readw(data + 0xa8))
            k |= 128;
        fputc(k, keys);
    }
    if (off != 0xc34c || mem_readd(pc) != 0x06b8d233)
        return;
    step_start = PIC_Ticks;
    if (!tick++)
    {
        if (FILE *flag = fopen("station.flag", "r"))
        {
            fclose(flag);
            lessons = open_file("lessons.log", "w");
        }
        if (FILE *flag = fopen("feedback.flag", "r"))
        {
            fclose(flag);
            feedback = open_file("feedback.log", "w");
            game_data = data;
        }
        dialog = fopen("dos.inputs", "r");
        FILE *f = open_file("request.bin", "rb");
        length = fread(inputs, 1, sizeof inputs, f);
        fclose(f);
        if (!length || length >= sizeof inputs)
            exit(4);
        return; // The first iteration displays the instructions.
    }
    static FILE *out = open_file("dos.log", "w"), *frames = open_file("dos.vga", "wb");
    static FILE *actors = open_file("dos.actors", "wb");
    fprintf(out, "%u %d %d", unsigned(PIC_Ticks), tick - 2, samples);
    auto w = [data](unsigned o) { return int(short(mem_readw(data + o))); };
    auto b = [data](unsigned o) { return int(mem_readb(data + o)); };
    for (int v : {b(0xa879), b(0x9b23), w(0xa800) + 16, w(0xa802) - 3, w(0xa806), w(0xa80a),
                  w(0xa808), w(0xa812), w(0xa80e),      b(0x59e3),     b(0x59eb), w(0xa7bc),
                  w(0x1450), w(0xa804), b(0xa81e),      w(0xa816),     w(0xa81a), b(0xa814),
                  w(0xa818), w(0xa81c), b(0xa815),      w(0x144c),     b(0xa81f), b(0xa820),
                  int(mem_readw(data + 0x144e))}) // Patrol flags, including finale recovery.
        fprintf(out, " %d", v);
    fputc('\n', out);
    unsigned char a[34 * 29 + 1];
    MEM_BlockRead(data + 0x9c04, a, sizeof a);
    fwrite(a, 1, sizeof a, actors);
    static unsigned char screen[64000];
    MEM_BlockRead(0xa0000, screen, sizeof screen);
    fwrite(screen, 1, sizeof screen, frames);
    if (dialog)
        fflush(NULL);
    if (tick - 2 == int(length) && !getenv("NEPTUNE_SCENE"))
        exit(0);
}

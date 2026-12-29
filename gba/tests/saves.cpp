// Exercise the cartridge's decoder with disposable byte-addressed SRAM.
#include "progress.h"
#include "bn_sram.h"
#include <cassert>
#include <cstdio>
#include <cstring>

using namespace reef;
static_assert(sizeof(Save) == 12);

static void single_copy_failure()
{
    Mission before, after;
    after.passed = true;
    after.collected = 0x32e;
    assert(after.halfway());
    after.ink = 19;
    after.oxygen = 0;
    Save next = after.encode();
    int lost = 0;
    for(unsigned cut = 0; cut <= sizeof(Save); ++cut)
    {
        Save torn = before.encode();
        std::memcpy(&torn, &next, cut);
        Mission loaded;
        if(!loaded.restore(torn))
            ++lost;
    }
    assert(lost);
    std::printf("Single-copy midpoint rescue lost the checkpoint at %d of 13 write boundaries.\n", lost);
}

using namespace bn::sram;
static int cuts, retries, faults;

static void put(Image& image, int offset, Save record)
{
    std::memcpy(image.data() + offset, &record, sizeof(record));
}

static bool equal(Save a, Save b)
{
    return a.data == b.data && a.supplies == b.supplies && a.check == b.check;
}

static void check_write(const Image& initial, const Mission& next, bool retry)
{
    bytes = initial;
    const int slot = 80 * last_file() + (expert ? 16 : 0);
    Mission old;
    bool had_save = load_campaign(old);
    int length = 0;
    for(int cut = 0; cut <= length; ++cut)
    {
        bytes = initial;
        limit = cut;
        writes = 0;
        save_campaign(next);
        if(!cut)
            length = writes;
        assert(length == writes && (length == 28 || length == 42));
        for(int i = 0; i < int(bytes.size()); ++i)
            if(!(i >= slot && i < slot+12) && !(i >= slot+48 && i < slot+60))
                assert(bytes[i] == initial[i]);

        Mission boot;
        bool found = load_campaign(boot);
        // The primary's tag is committed exactly 14 writes before the end.
        bool committed = cut >= length-14;
        assert(found == (committed || had_save));
        if(found)
            assert(equal(boot.encode(), committed ? next.encode() : old.encode()));
        if(cut == length)
        {
            Image expected = initial;
            put(expected, slot, next.encode());
            put(expected, slot+48, next.encode());
            assert(bytes == expected);
        }
        if(retry)
        {
            ++cuts;
            Image reboot = bytes;
            Mission further = next;
            further.ink = (next.ink+3)%22;
            check_write(reboot, further, false);
        }
        else
            ++retries;
    }
}

static void cases()
{
    int slot = expert ? 16 : 0;
    Mission midpoint;
    midpoint.passed = midpoint.tank_taken = true;
    midpoint.collected = expert ? 31 : 0x32e;
    assert(midpoint.halfway());
    midpoint.oxygen = 0;
    midpoint.ink = 19;
    midpoint.reserves = 3;
    Mission rescued = midpoint;
    rescued.launch();
    assert(rescued.number() == 6 && rescued.oxygen == 4 && rescued.reserves == 2);

    Image image;
    image.fill(0xff);
    check_write(image, midpoint, true);
    image.fill(0);
    check_write(image, midpoint, true);
    image[32] = expert;
    image[33] = 3;
    image[34] = 1;
    image[35] = 0xa1;
    image[36] = 0x35;
    put(image, 16-slot, Mission{}.encode());
    put(image, 64-slot, Mission{}.encode());
    if(!expert)
    {
        put(image, slot, {0x4f4e6001, 0xffffffff, 0xffffffff});
        check_write(image, midpoint, true);
    }
    put(image, slot, midpoint.encode());
    check_write(image, rescued, true);
    put(image, slot+48, midpoint.encode());
    check_write(image, rescued, true);
    for(int byte = 0; byte < 12; ++byte)
        for(int bit = 1; bit <= 128; bit <<= 1)
            for(int damage : {1, 2, 3})
            {
                bytes = image;
                if(damage & 1)
                    bytes[slot+byte] ^= bit;
                if(damage & 2)
                    bytes[slot+48+byte] ^= bit;
                Mission boot;
                assert(load_campaign(boot) == (damage != 3));
                if(damage != 3)
                    assert(equal(boot.encode(), midpoint.encode()));
                ++faults;
            }
    for(int level = 0; level < sectors; ++level)
    {
        Mission dock;
        dock.spawn(level, false);
        dock.dive = level;
        dock.collected = dock.current().mask();
        dock.passed = dock.recorded = dock.docked = true;
        check_write(image, dock, true);
        put(image, slot, dock.encode());
        put(image, slot+48, dock.encode());
        dock.launch();
        check_write(image, dock, true);
    }
}

// Exercise the extra seed writes, including recovery with one damaged
// copy. A committed checkpoint and its seed must always appear together.
static void seed_writes()
{
    expert = false;
    Image blank;
    blank.fill(0xff);
    Mission fresh;
    fresh.question_seed = 0xb24a;
    for(int cut = 0; cut <= 36; ++cut)
    {
        bytes = blank;
        writes = 0;
        limit = cut;
        save_campaign(fresh);
        Mission loaded;
        assert(writes == 36 && load_campaign(loaded) == (cut >= 18));
        if(cut >= 18)
            assert(loaded.question_seed == fresh.question_seed);
    }
    const Image good = bytes;
    for(int damaged : {12, 60})
        for(int byte = 0; byte < 4; ++byte)
        {
            Image broken = good;
            broken[damaged+byte] ^= 1;
            Mission next = fresh;
            --next.ink;
            for(int cut = 0; cut <= 46; ++cut)
            {
                bytes = broken;
                limit = cut;
                writes = 0;
                save_campaign(next);
                Mission loaded;
                assert(load_campaign(loaded) && loaded.question_seed == fresh.question_seed);
                assert(loaded.ink == fresh.ink || loaded.ink == next.ink);
            }
            for(int copy : {0, 48})
                assert(!std::memcmp(bytes.data()+copy+12, good.data()+12, 4));
        }
    std::puts("Seed initialization, interrupted writes and recovery of either seed copy passed.");
}

static void files()
{
    // Fill all six files with distinguishable records, including mirrors.
    bytes.fill(0xff);
    limit = 10000;
    writes = 0;
    for(bool mode : {false, true})
    {
        expert = mode;
        assert(last_file() == 0);
        for(int file = 0; file < files_per_campaign; ++file)
        {
            Mission fresh;
            fresh.ink = 10 * int(mode) + file;
            select_file(file);
            save_campaign(fresh);
        }
    }
    Image all = bytes;
    for(bool mode : {false, true})
    {
        expert = mode;
        for(int file = 0; file < files_per_campaign; ++file)
        {
            bytes = all;
            limit = 1000;
            writes = 0;
            assert(last_file() == 2);
            select_file(file);
            Mission loaded;
            assert(last_file() == file && load_campaign(loaded));
            assert(loaded.ink == 10 * int(mode) + file);
            const int offset = 80*file + 16*int(mode);
            Image before = bytes;
            check_write(before, Mission{}, true);
            // A stale backup must never become the active save during erase.
            Mission stale;
            stale.ink = 20;
            put(before, offset+48, stale.encode());
            for(int cut = 0; cut <= 35; ++cut)
            {
                bytes = before;
                writes = 0;
                limit = cut;
                erase_file(file);
                Mission test;
                assert(load_campaign(test, file) == (cut < 2));
                if(cut < 2)
                    assert(test.ink == loaded.ink);
                for(int i = 0; i < int(bytes.size()); ++i)
                {
                    if((i >= offset && i < offset+16) || (i >= offset+48 && i < offset+64))
                        assert(cut < 34 || !bytes[i]);
                    else if(i != 37 + int(mode))
                        assert(bytes[i] == before[i]);
                }
            }
            assert(last_file() == (file ? 0 : 1));
            bytes = all;
            writes = 0;
            limit = 1000;
            erase_file(file);
            assert(last_file() == (file == 2 ? 0 : 2));
        }
    }
    std::puts("All six files passed independent writes, recovery and interrupted erases.");
}

int main()
{
    single_copy_failure();
    seed_writes();
    for(bool mode : {false, true})
    {
        expert = mode;
        cases();
    }
    files();
    std::printf("Recovery passed %d initial cuts, %d second cuts, %d corruption cases.\n", cuts, retries, faults);
}

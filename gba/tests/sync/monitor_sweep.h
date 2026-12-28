#include <string.h>
// Included only by monitor_check.py. Reuse the normal v06 startup and the
// shipped ROM. Snapshot the open transmission in room 80. From there substitute
// one lesson pointer at a time and use controller presses for every screen.
static void tap_monitor(int mask, int expected)
{
    step(mask);
    for (int i = 0; i < 5; ++i)
        step(0);
    if (byte_field(screen) != expected) {
        fprintf(stderr, "Button %d reached screen %d instead of %d\n",
                mask, byte_field(screen), expected);
        abort();
    }
}

// Keep the three text colors only, in the same rectangle as the
// independent guide renderer. Capture both pages of every bank row.
static void guide_pixels(FILE *file)
{
    unsigned char mask[76][212];
    for (int y = 48; y < 124; ++y)
        for (int x = 14; x < 226; ++x) {
            unsigned rgb = pixels[y*240+x] & 0xf8f8f8;
            mask[y-48][x-14] = rgb == 0xf8f8f8 ? 1 :   // white
                               rgb == 0x30d0f8 ? 2 :   // gold
                               rgb == 0xe0c090 ? 3 : 0; // ice
        }
    assert(fwrite(mask, sizeof(mask), 1, file) == 1);
}

static void check_ballast(void)
{
    // Walk both columns and exercise the in-place toggle and running
    // total. Reopening the message forces an independent full paint.
    static mColor rendered[240 * 160];
    for (int i = 0; i < 10; ++i) {
        assert(field(weight_cursor) == i);
        tap_monitor(2, 3);
        assert(field(weights) == (1 << (i+1))-1);
        memcpy(rendered, pixels, sizeof rendered);
        tap_monitor(512, 15);
        tap_monitor(1, 3);
        assert(!memcmp(rendered, pixels, sizeof rendered));
        tap_monitor(128, 3);
        if (i % 5 == 4)
            tap_monitor(16, 3);
    }
    assert(!field(weight_cursor));
    for (int i = 0; i < 10; ++i) {
        tap_monitor(2, 3);
        tap_monitor(128, 3);
        if (i % 5 == 4)
            tap_monitor(16, 3);
    }
    assert(!field(weights) && !field(answer) && !field(weight_cursor));
}

static void sweep_monitors(void)
{
    assert(byte_field(screen) == 15 && field(room) == 80);
    // The route arrives with two bars. Give the isolated fixture enough
    // oxygen for both mistakes to open a solution instead of a rescue.
    core->busWrite32(core, base + offset_oxygen, 4);
    void *state = malloc(core->stateSize(core));
    assert(state && core->saveState(core, state));
    FILE *in = fopen("sweep.txt", "r");
    FILE *guides = fopen("guide_pixels.bin", "wb");
    assert(in && guides);
    int bank, row, zero;
    unsigned ptr;
    while (fscanf(in, "%x %d %d %d", &ptr, &bank, &row, &zero) == 4) {
        fprintf(stderr, "Testing %d/%d\n", bank, row);
        assert(core->loadState(core, state));
        assert(read_int(ptr + offset_bank) == bank && read_int(ptr + offset_row) == row);
        core->busWrite32(core, base + offset_lesson, ptr);
        for (int i = 0; i < 6; ++i)
            step(0);
        tap_monitor(1, 3);  // Open the instrument.
        assert(fwrite(pixels, sizeof(*pixels), 240 * 160, menus) == 240 * 160);
        if (bank >= 152 && bank < 160)
            check_ballast();
        tap_monitor(4, 14); // Share VRAM with the calculator, then return.
        tap_monitor(2, 3);
        if (zero)
            tap_monitor(64, 3);
        tap_monitor(1, 16); // First error and full hint.
        guide_pixels(guides);
        tap_monitor(1, 3);  // Retry.
        if (zero)
            tap_monitor(64, 3);
        tap_monitor(1, 4);  // Second error and worked solution.
        guide_pixels(guides);
        tap_monitor(2, 17); // Return to the same diagram.
        assert(field(oxygen) == 2 && field(mistakes) == 2);
        assert(fwrite(pixels, sizeof(*pixels), 240 * 160, menus) == 240 * 160);
    }
    assert(!fclose(guides));
    fclose(in);
    free(state);
}

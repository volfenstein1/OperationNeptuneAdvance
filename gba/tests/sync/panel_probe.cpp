// Asset importer only. Keep the unmodified replay observer in its own binary.
// Run the English DOS renderer once per record, from the same first signal.
// Only the selection in the child's guest RAM changes. Never save a game.
#include <unistd.h>
#include <sys/wait.h>
#define compare_cpu observe_cpu
#include "observer.inc"
#undef compare_cpu

static int bank, row;
static bool selected;

static void select_panel()
{
    FILE* jobs = open_file("panels.txt", "r");
    while(fscanf(jobs, "%d%d", &bank, &row) == 2)
    {
        pid_t child = fork();
        if(child == 0)
            return;
        int status;
        if(child < 0 || waitpid(child, &status, 0) != child ||
           !WIFEXITED(status) || WEXITSTATUS(status))
        {
            fprintf(stderr, "Failed to render bank %d row %d\n", bank, row);
            _exit(1);
        }
    }
    _exit(0);
}

void compare_cpu(unsigned pc, unsigned data)
{
    unsigned off = pc + 0x26a30 - data;
    if(!bank && off == 0xf83b && tick == 84 && mem_readd(pc) == 0xc033f08b)
    {
        select_panel();
        reg_ax = (bank - 40) / 4;
        mem_writeb(data + 0xa87b, bank % 4);
    }
    if(bank && off == 0xfc92)
    {
        if(reg_bx <= row || mem_readw(SegPhys(ss) + reg_bp + 4) != unsigned((bank - 40) / 4))
            _exit(2);
        reg_si = row;
        selected = true;
    }
    if(selected && off == 0xf9f2)
    {
        char name[64];
        snprintf(name, sizeof name, "%d_%d.vga", bank, row);
        station_frame(name);
        _exit(0);
    }
    observe_cpu(pc, data);
}

#include "progress.h"
#include "bn_sram.h"

namespace reef
{
namespace
{
static_assert(sizeof(Save) == 12);
constexpr int backup_distance = 48;
constexpr int file_stride = 80;
constexpr int selection_offset = 37;
// Neither erased SRAM nor an RC1 setting selects a new file.
constexpr uint8_t file_tags[files_per_campaign] = {0xA5, 0x5A, 0x96};

int primary(int file)
{
    // File 1 retains both RC1 records, including the legacy Voyager format.
    return file * file_stride + (expert ? 16 : 0);
}

Save read_record(int offset)
{
    Save record;
    bn::sram::read_offset(record, offset);
    return record;
}

// Each 12-byte checkpoint already has a four-byte gap before the next
// record. Keep the original payload/checksum readable by earlier ROMs.
uint16_t read_seed(int offset)
{
    uint32_t word;
    bn::sram::read_offset(word, offset + 12);
    return uint16_t(word >> 16) == uint16_t(~word) ? uint16_t(word) : 0;
}

bool same(Save a, Save b)
{
    return a.data == b.data && a.supplies == b.supplies && a.check == b.check;
}

// On the little-endian GBA, byte 3 holds the format tag for both formats.
// Zero cannot be valid. Keep it zero even during the bulk copy so no prefix
// of a write can be mistaken for a committed save, even with a matching XOR.
void commit(int offset, Save record, uint16_t seed)
{
    const auto tag = uint8_t(record.data >> 24);
    record.data &= 0x00ffffff;
    bn::sram::write_offset(uint8_t(0), offset + 3);
    bn::sram::write_offset(record, offset);
    if(read_seed(offset) != seed)
        bn::sram::write_offset(unsigned(seed) | (unsigned(~seed) << 16), offset + 12);
    bn::sram::write_offset(tag, offset + 3);
}
}

int last_file()
{
    uint8_t tag;
    bn::sram::read_offset(tag, selection_offset + int(expert));
    for(int file = 1; file < files_per_campaign; ++file)
        if(tag == file_tags[file])
            return file;
    return 0;
}

void select_file(int file)
{
    if(file != last_file())
        bn::sram::write_offset(file_tags[file], selection_offset + int(expert));
}

bool load_campaign(Mission& mission, int file)
{
    const int slot = primary(file), backup = slot + backup_distance;
    const Save first = read_record(slot);
    if(mission.restore(first))
    {
        mission.question_seed = read_seed(slot);
        if(!mission.question_seed && same(first, read_record(backup)))
            mission.question_seed = read_seed(backup);
        return true;
    }
    if(!mission.restore(read_record(backup)))
        return false;
    mission.question_seed = read_seed(backup);
    return true;
}

void erase_file(int file)
{
    const int slot = primary(file);
    // Retire the mirror first. A power cut must never expose an older
    // checkpoint after the primary is gone. Then clear both payloads.
    bn::sram::write_offset(uint8_t(0), slot + backup_distance + 3);
    bn::sram::write_offset(uint8_t(0), slot + 3);
    bn::sram::write_offset(Save{}, slot + backup_distance);
    bn::sram::write_offset(Save{}, slot);
    bn::sram::write_offset(uint32_t(0), slot + backup_distance + 12);
    bn::sram::write_offset(uint32_t(0), slot + 12);
    if(last_file() == file)
    {
        Mission other;
        for(int next = 0; next < files_per_campaign; ++next)
            if(load_campaign(other, next))
            {
                select_file(next);
                return;
            }
        select_file(0);
    }
}

void save_campaign(const Mission& mission)
{
    const int slot = primary(last_file()), backup = slot + backup_distance;
    const Save old = read_record(slot), mirror = read_record(backup);
    // A legacy save or interrupted mirror refresh can leave just the primary
    // current. Protect it first. Never replace a good mirror with a torn save.
    const uint16_t old_seed = read_seed(slot);
    if(!same(old, mirror) || (old_seed && old_seed != read_seed(backup)))
    {
        Mission previous;
        if(previous.restore(old))
            commit(backup, old, old_seed);
    }
    const Save next = mission.encode();
    commit(slot, next, mission.question_seed);
    commit(backup, next, mission.question_seed);
}
}

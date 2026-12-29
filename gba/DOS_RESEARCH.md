# Operation Neptune DOS research

The English DOS ZIP and Windows 3.x CD in this workspace share the opening room layouts and movement data. The GBA port imports all 185 Voyager and 191 Expert rooms and their sprites with [dos_assets.py](tools/dos_assets.py). These checks leave the ROM and build inputs alone.

Run from the workspace root with Python 3. The first command needs only the DOS ZIP. The second also reads the local Windows CD image using `tools/disc.py`. Neither command exports assets.

```sh
python3 -B gba/tools/inspect_dos.py
python3 -B gba/tools/inspect_dos.py --compare-windows
```

## Evidence and sources

The most useful lead was the [Ancient Empires research project's notes on archives and graphics](https://github.com/missingno7/ancient-empires-reverse-engineered/blob/main/docs/reverse_engineering_notes.md). They describe another Learning Company DOS game's compression flags, graphics records and 38 × 18 grid. Its 1,000-byte rooms differ from Neptune's. The [OpenGizmos palette notes](https://github.com/sp00nznet/OpenGizmos/blob/main/docs/PALETTE_RESEARCH.md) concern the Windows resources. They do not establish a DOS palette.

The measurements below come from the two local releases. All indices are zero-based except Windows resource IDs.

## DOS archive checks

| Bank | Records | Bytes after removing record headers and decoding |
| --- | ---: | ---: |
| NEP000.DAT | 39 | 231,357 |
| NEP001.DAT | 181 | 730,081 |
| NEP002.DAT | 235 | 635,178 |

Each bank begins with little-endian 32-bit offsets. The first offset equals the directory length and the last equals the file length. Each record begins with a type and a flags byte. All 455 records parse. There are 168 plain, 2 run-length only, 125 pair-coded only and 160 with both stages. These are structural checks. They do not identify the meaning of every payload.

* Flag 2 runs first. A little-endian 16-bit size gives the output length of this stage. Codes start at nine bits, most significant bit first. Code 256 increases the width by one bit. Dictionary entry 257 joins the first two data tokens, entry 258 joins the next two, and so on. All 285 streams reach their declared sizes with zero padding under one byte.
* Flag 1 expands literal spans and repeated bytes. Tags 1–127 copy that many bytes. Tags 128–255 repeat the next byte 257 minus the tag times. The inspected data contained no zero tag.

## Cross-check against the Windows CD

The inspector compares each DOS payload with the matching type `0xff03` resource in `ONWINCD/NEP.DLL`. All 81 comparisons pass. Any bytes following the DOS payload must be zero.

| DOS bank | DOS indices | Windows IDs | Observed use |
| --- | --- | --- | --- |
| NEP000 | 28–30, 35–37 | 10015–10020 | Two sets of dimensions and hit boxes |
| NEP001 | 3–14, 16–18 | 10021–10035 | First zone |
| NEP001 | 24–35, 37–39 | 10036–10050 | Second zone |
| NEP001 | 43–54, 56–58 | 10051–10065 | Third zone |
| NEP001 | 62–73, 75–77 | 10066–10080 | Fourth zone |
| NEP001 | 81–92, 94–96 | 10081–10095 | Fifth zone |

Each zone has six 15,474-byte layouts, six 3,000-byte movement programs and three dimension or hit tables in that order. The skipped index contains a separate graphics bank. The executable tables below establish the order for all five zones.

The layout size fits a 114-byte header and twelve 1,280-byte room slots. The first three 684-byte terrain grids in NEP001[3] at offsets 114, 1394 and 2674 match `gba/data/room_grid.bin` exactly. That file is the earlier CD import. The active build reads `gba/generated/data/` instead. A 38 × 18 grid with 8 × 8 tiles implies 304 × 144 pixels. The GBA rooms now use the same 38 × 18 grid.

A separate in-memory test passed NEP001[9] to `foe_track` in [reef_rooms.py](tools/reef_rooms.py) with hit tables NEP000[37] and NEP001[18]. Applying the older importer's Windows coordinate conversion reproduced the cached 56 track bytes and 2,136 pose bytes for rooms 0–2. That covers seven tracks and 178 poses. It establishes consistency with that importer. The first-room timing checks below cover the opening patrol. The [paired recordings](#synchronized-gameplay) below now test room transitions and patrol execution on both systems.

## Voyager progression

Room numbers in this section start at 1 to match the cartridge. Binary offsets and indices start at zero.

### First-sector layout and collection

NEP001[3] holds a 114-byte header followed by twelve 1,280-byte room records. The first 684 bytes per room are the 38 × 18 terrain grid. Bit 6 blocks the hull, including cells where the low six bits are zero and nothing is drawn. Three counted scenery lists follow. The last one draws in front of the sub. The following 22-byte animation records use repeated one-based frame numbers. The importer collapses one coincident duplicate in room 2 and splits wide foreground objects across 32 × 64 sprites. ON.EXE 0xEDBA reads byte 4 as the current position in the sequence. On reaching zero, 0xEE15 draws the first index without decrementing it, then the sequence begins again on the next update. The importer appends that wrap frame and the cartridge tracks the time spent in each room.

| Header offset | Interpretation in this layout |
| --- | --- |
| 4 | Ten active pickup slots |
| 6, 17, 39 | Parallel arrays with capacity 11 for zero-based room, little-endian x and little-endian y |
| 61 | Final room index 11 |
| 66, 78, 90, 102 | Twelve destinations each for left, right, up and down. Zero blocks travel. Other values are one-based. |

All 22 links have a reverse link. The outbound route is right × 3, down × 3, right × 3, up, right. The hull may span a boundary only where terrain on both sides is clear. The camera changes rooms when the sub's center crosses a boundary.

| Room | Pickup top-left in DOS pixels |
| --- | --- |
| 1 | (112, 136) |
| 2 | (136, 72) |
| 4 | (272, 112) |
| 5 | (264, 144) |
| 6 | (168, 96) |
| 7 | (160, 128) |
| 9 | (48, 120) |
| 10 | (88, 128) and (288, 72) |
| 11 | (56, 144) |

### Sector and log order

All file offsets below refer to the unmodified English ON.EXE from the local DOS ZIP. The sector loader at 0xBDA2 indexes parallel word tables at 0x27D26 and 0x27D66. The backdrop table at 0x27DA6 uses the sector index modulo 15 during the main game. The high nibble selects the DAT bank and the low twelve bits select a record. The first three layout words are 0x1003, 0x1004 and 0x1005. [The importer](tools/dos_assets.py) reads and checks these tables at build time.

| Voyager sector | NEP001 layout / program / backdrop | Actors | Cargo | Canister room | Room 7 restart center | Log |
| --- | --- | ---: | ---: | ---: | --- | --- |
| 1 | 3 / 9 / 2 | 21 | 10 | 10 | (50, 30) | 1.04 |
| 2 | 4 / 10 / 2 | 13 | 11 | 8 | (252, 115) | 1.03 |
| 3 | 5 / 11 / 2 | 21 | 8 | 4 | (30, 45) | 1.07 |
| 4 | 24 / 30 / 21 | 15 | 11 | 11 | (36, 68) | 1.01 |
| 5 | 25 / 31 / 22 | 17 | 10 | 11 | (72, 17) | 1.11 |
| 6 | 26 / 32 / 23 | 11 | 10 | 12 | (54, 40) | 1.02 |
| 7 | 43 / 49 / 42 | 29 | 7 | 10 | (232, 118) | 1.05 |
| 8 | 44 / 50 / 42 | 27 | 10 | 12 | (40, 37) | 1.12 |
| 9 | 45 / 51 / 42 | 25 | 9 | 12 | (78, 126) | 1.06 |
| 10 | 62 / 68 / 61 | 21 | 9 | 11 | (236, 25) | 1.09 |
| 11 | 63 / 69 / 61 | 23 | 11 | 12 | (58, 64) | 1.10 |
| 12 | 64 / 70 / 61 | 16 | 9 | 12 | (50, 25) | 1.08 |
| 13 | 81 / 87 / 80 | 18 | 10 | 10 | (122, 23) | 1.15 |
| 14 | 82 / 88 / 80 | 16 | 8 | 10 | (108, 30) | 1.14 |
| 15 | 83 / 89 / 80 | 28 | 9 | 11 | (260, 34) | 1.13 |

[DDJ’s walkthrough](https://gamefaqs.gamespot.com/pc/938880-super-solvers-operation-neptune/faqs/57093) supplies the zone names and describes the five-room escape. The DOS records establish the cargo, actors, log numbers and map geometry. Sector 12 has zero at header byte 61 despite the station wall in room 12. Sector 14 places three items in the same room. The GBA accounts for both.

The room headers include 15 extra directional entries that are either nonreciprocal or physically blocked. The importer tests both sides of each seam for a gap large enough for the current hull. Horizontal travel needs two clear tile rows and three columns of clearance on each side. Vertical travel needs five clear columns across the adjoining rows. A separate host sweep verifies the resulting 346 directed links from the respective starting docks. The HUD searches those links for the nearest room containing cargo, then the dock.

The table at 0x2960D begins with 4, 3, 7, 1, 11, 2, 5, 12, 6, 9, 10, 8, 15, 14, 13. The loader at 0x1E0A8 selects NEP002[208] for Voyager and [209] for Expert. The routine at 0x1E3F4 copies the recovered prefix of the corresponding order table, remembers the newest number, sorts the prefix and locates the newest page again. The GBA reads the full text of all 30 entries across both campaigns, reflows it to nine lines or fewer, opens the newest entry and browses in sorted order. An earlier prototype assumed sequential log numbers.

The DOS roster packs the sector and checkpoint into one byte. At 0xEB2E the sector is the quotient on division by two. At 0xEB6B the checkpoint is the remainder. At 0xEB88 the code recombines them. Advancing at 0xEBA0 clears the checkpoint and adds two for an ordinary sector transition. A zone spans six packed values, with the zone boundary checked at 0xEB40. In the DOS game the next Voyager layout after Dragon Reef is NEP001[24].

### Cargo, rescue and supplies

The collection loop at 0xC266 filters by room and tests one bit per slot. It passes a one-based object number to the renderer. At 0xC51F the game sets the corresponding bit. At 0xC542 it singles out object number one for the canister sequence. This confirms slot zero. The first-room object also matches a DOS capture. The GBA uses red frames 3–4 from NEP000[31] for the canister and frames 0–2 for debris. The DOS routine at 0xEC72 compares inclusive bounds using horizontal units of two pixels. These pickup bounds extend beyond the smaller terrain hull. At 0xECCA a 16-step counter advances when a pickup is present. Cargo shows frames 1, 2, 1, then 13 copies of frame 0. The canister uses bit one of the incremented counter. For both the canister and loose debris the DOS check at 0xC50A uses the position before thrust. Checking after movement picked up cargo a tick early. The GBA draws cargo behind the hull and uses the earlier position in DOS steering. The short runs check 23 loose pickups. The [full dives](#full-dives-and-rescues) include every regular pickup and all 30 canister prompts.

On entering zero-based room 6, the DOS loop marks the midpoint visited. The check at 0xD2C3 also requires every item assigned to rooms 0–5 to be collected. The routine at 0xC2D4 resumes in room 7 using the first two header words as the sub's top-left coordinates. Convert to the GBA center by adding 16 to x and subtracting 3 from y. The station calls the missing-item count at 0xD30D before starting the lock. The GBA assembles the station from NEP000[32] along the invisible wall at column 27. The matching capture places the top at y = 56. The last panel is a reflection of the middle one. The next scenery layer overlaps the lower rail in some sectors. The DOS door check at 0xC3D3 requires pose 6–8, x at least 172 and y in 85–117. The GBA center must therefore reach x at least 188 and y in 82–114. Assisted steering retains the earlier door trigger.

The new-player initialization at 0x1F17B sets the oxygen byte to 14 and ink to 21. The load and save paths at 0x1F52E and 0xEA84 use five times the reserves plus active oxygen. The oxygen handler at 0x94F9 refills four active units or adds a reserve up to six when collecting a tank. The station restores at least two reserves and four active units. The caller at 0x599B distinguishes a rescue that spends a reserve from a restart that clears the current cargo and checkpoint. A successful delivery clears the current cargo before the next sector. The GBA uses these supply and recovery rules with its own checked SRAM record. It autosaves pickups, supply changes and checkpoint and station transitions. The DOS player roster and its on-disk format are separate.

The GBA stores the low two sector bits at bits 11–12 in the first save word. Bits 17–18 in the supplies word hold the two higher bits. This preserves the old checkpoint and delivery flags and the existing checksum. The six-sector save format already used bit 17. A completed sixth sector now continues into Limestone Ridge.

### Steering and water currents

ON.EXE 0xC56B–0xC705 updates signed velocity in eighths of a pixel. Each pressed axis adds six units in the requested direction. Release moves velocity three units toward zero. Horizontal speed is limited to ±64 and vertical speed to ±48 both before and after adding current. Three arithmetic right shifts round negative movement down. The collision probe uses the full signed displacement, including an odd horizontal step. Only after that check does 0xC792 clear the low bit of x. A one-pixel move into a wall can cancel thrust even if rounding would leave x unchanged. The [regression test](tests/sector.cpp) reproduces this in Expert finale room 3. [The motion check](tests/motion.cpp) reproduces the measured +50 and −64 pixel trajectories below, including the coast after release.

The terrain lookup at 0xCE5A uses the DOS anchor plus (16, −2), or the GBA center plus (0, 1). The GBA clamps the row at the bottom seam. Bit 7 enables a current. Bits 3–5 give a strength of twice the stored value plus two. The low three bits select NW, N, NE, W, E, SW, S or SE. The exported grids use strengths 2, 4, 6 and 8. Voyager has no current tiles. Expert has 21 rooms with currents in delivery sectors 4, 8, 9, 12, 13 and 15 plus one in the automatic recovery chamber.

The sub uses nine poses. Left, right, down, up and neutral pitch transitions start at DS offsets 0x13BC, 0x13CE, 0x13E0, 0x13F2 and 0x1404 in this executable (DS begins at file offset 0x26A30). When a key is released, the preceding velocity sign selects the transition. At 0xCBAC the game mirrors poses below 4 and indexes the 18 words at DS:0x1398 by pose and animation phase. [The GBA sub](src/sector.h) uses all eight imported NEP000[26] images. SRAM byte 34 selects assisted steering only when it equals 1. Bytes 32 and 33 retain campaign and audio settings.

### Movement programs

[The cartridge interpreter](src/patrol.h) runs all 32 sector and finale programs of 3,000 bytes each directly. Each starts with an actor count and 34-byte records. The dispatcher at 0xD44C uses a handler table at file offset 0x27E83. Record bytes 0 and 1 independently control execution and visibility. Byte 15 is the signed contact effect. Frame rectangles come from NEP000[37] for shared frames, NEP001[18, 39, 58, 77, 96] for the five zones respectively and NEP002[219] for the finale.

Fossil Trench uses NEP001[19] for terrain tiles, [20] for local scenery and [36] for nine local creature frames. Indices 35–39 identify the Snapper and 40–43 the Lanternfish. The 80-pixel open mouth exceeds the GBA object width. Two adjacent 64 × 32 objects share a center and exchange sides when flipped. Collision still uses one DOS rectangle. In sector 4 the first actor starts at frame zero with a range of 17–20, so it changes sprite groups on the first movement step.

The interpreter handles the calls, returns, nested loops, frame ranges, movement, visibility and actor activation used here. Commands 17–20 compare one-byte thresholds with the sub's DOS coordinates and can skip the next instruction. For example, the first dolphin wait loop tests x against twice 25. The following byte is a jump opcode. The earlier importer incorrectly combined those two bytes into 281. In sector 3, command 9 starts a paused projectile and command 13 positions it. Command 8 pauses it again. In DOS steering, record offsets 11 and 13 supply the contact and ink routines. The interpreter saves the interrupted patrol address, position, pose and facing. Command 3 restores them on return. Reactions keep running when the sub leaves the room. Command 7 selects a sound effect by its DOS index.

### Final mission

Table index 30 follows the 15 Voyager and 15 Expert sectors. The two IDs 0x20D4 and 0x20D6 select NEP002[212] and [214]. Only five of the twelve room slots are in use. The 14 actor records include the container in room 5, its shots, the transforming fish and the mutants in room 4. Local art comes from NEP002[216]. The backdrop and terrain reuse NEP001[80] and [78]. The final layout contains zero conventional cargo slots.

In the paired Voyager finale, contact with Substance X occurs on tick 108. The container remains visible for that frame, disappears on 109 and sets patrol flag 15 on 110. Both systems show the same sequence. The GBA stores progress in the ship-message save bit at contact, so a reset between contact and the flag still preserves the pickup. A reload with X resumes in room 5. The recording follows the ascent back into room 4. The complete mGBA run continues into room 3 and through the flight animation, three messages and completion panel. Lethal contact empties the oxygen gauge and a retry resets this mission without spending a reserve.

### Expert and the story

The second set of fifteen sector entries points to the next three layouts and programs of each zone. Expert adds 325 actors and 133 pickups. An independent sweep finds 372 reachable directed exits. The apparent vertical seam between rooms 8 and 12 of the last Hammerhead sector connects two pockets that cannot be reached from the start. It is excluded from guidance. Dragon Reef also needs projectile frame 45 from NEP001[15], which overlaps the frame numbering used for a different creature in Fossil Trench.

Final entry 31 uses NEP002[213, 215] with graphics [221] and hit rectangles [224]. The dock has a blinking inventory marker at VGA (8, 144). The importer restores the local scenery beneath its 12 × 10 rectangle and draws the four-step blink without adding cargo. The actual target is the artifact actor in room 11.

The recording crosses all eleven rooms. In DOS steering, seven invisible solid cells remain at the top of room 11. The sub enters on tick 392. With the D-pad released from the next tick, currents carry the sub into the beam on 401 and the artifact on 428. On 429 the center is (116, 98) and both patrol programs set flag 15. ON.EXE tests that bit at 0xC9B4 before the next actor update. The GBA follows that test to start recovery. Assisted steering uses a guided pull and lets its continuous hull sweep pass those seven cells.

Five sharks receive eleven ink hits in this crossing. Each hit holds the shark pose for three ticks, then plays frames 32, 33, 34 and 30 in order. A new hit can land on the seventh tick after the first, even if the saved patrol address never visibly clears. The measured reaction lasts about 0.58 seconds. Assisted steering keeps its twelve-tick stun.

[Mission conversion](tools/mission_data.py) imports the radar and ship graphics from NEP000[8–13], six alerts from [14], the three briefing paragraphs from [15], thirty station messages from NEP002[211] and the two recovery sequences from [220, 225]. The title, radar and surface scenes use a separate palette and nearest-neighbor scaling where necessary. Flight log order comes from the two consecutive fifteen-byte tables at 0x2960D. Expert opens with log 2.02. SRAM offsets 0 and 16 hold separate twelve-byte records. Byte 32 selects the last campaign and 33 stores the two mute flags.

### DOS sound and timing

ON.EXE programs PIT channel 0 with a divisor of 16,384 at 0x5ACA. The interrupt at 0x5B2B advances the counter and calls the sound driver at 0x20794. The swim loop starts a six-interrupt wait at 0xC34E and finishes it at 0xCADC. Using a 1,193,182 Hz PIT and 280,896 cycles per GBA frame at 16,777,216 Hz gives 872,812,633 / 2^32 simulation steps per frame. The cartridge uses unsigned carry and the host test checks one million frames. This models the nominal cadence. A slow frame or DOS processing overrun can still delay input.

[The audio converter](tools/dos_audio.py) reads the supplied DOS archive. ON.EXE 0x735A and 0x7379 select a score and room table using AdLib device index 2. NEP001[99, 103, 107, 111, 115, 119, 123] hold the seven scores. Each nine-byte room record supplies a voice mask at offset 2 and signed transposition at 6. The combinations give 152 distinct room mixes. NEP000[6] contains 48 effect slots. NEP000[19] contains three AdLib sequences for the opening. Its second record, after the two-byte sound header, equals NEP002[229], the Voyager ending. NEP002[233] is the Expert score.

The converter follows the AdLib event reader at 0x203F9, patch loader at 0x1FBB6 and pitch tables used by 0x1FC84. [PyOPL](https://pypi.org/project/PyOPL/) renders the register writes offline. The cartridge uses 13,379 Hz mono samples and Maxmod priority mixing. The [score clock](src/reef_audio.h) uses 16.16 DOS timer ticks and the duration in each room record. It carries the fractional time across loops, so the ten-tick PCM release tail cannot lengthen the phrase. The [GBA mixer adapter](src/score.c) seeks the current mix when the arrangement changes or music resumes. Repeating effects have a separate sample cursor so a player can mute either sound class during a movie. Actor cues, firing, impact, empty ink, pickup and title cues use DOS indices. Some interface sounds and timing are approximations. The port queues up to three distinct patrol cues per step. Higher-priority actions can replace a patrol cue. Muting effects stops active effect voices without interrupting the score. [The audio test](tests/check_audio.py) compares the generated assignment table with the DOS records and validates the format and duration of every clip, including the ten-tick release tail. The test checks signal levels with the two sound classes isolated and with both muted. The paired audio measurements below use the raw DOSBox and mGBA mixer outputs.

### Verified arithmetic

The converter checks each result before writing the cartridge tables. These checks establish internally consistent interpretations of the first problem banks. They do not establish which row a particular DOS session would select.

* **Station lock.** NEP002[40] starts with a count of 15. Each 47-byte row has a dial family followed by two 23-byte combinations. Relative offsets 0, 2 and 4 are operand indices, 1 and 3 hold operators (1 adds, 2 subtracts), 6 selects the answer slot and 12 gives the intermediate result. All 30 combinations agree with both the intermediate value and the answer slot using the table below. The first pair gives 7 + 9 − 5 = 11 and 6 − 2 + 8 = 12.
* **Canister.** NEP002[44] contains 31 rows of 43 bytes after a count. Little-endian values at 3, 10, 17 and 24 give the four terms. Offset 28 selects addition, subtraction or multiplication. The step or factor is at 32 and the answer at 39. All four transitions check out in every row. Answers reach 3,125.
* **Ship message.** NEP002[8] gives the average-speed prompt and hint. NEP002[49] has nine 14-byte rows following a count. Six one-byte MPH readings precede a 32-bit sum and mean. Every sum equals six times the stored mean.
* **Travel time.** NEP002[9] supplies the prompt. Tables [52] and [53] have 15 and 14 rows of 16 bytes. Distance in miles occupies byte 0. Speed and hours are little-endian 32-bit values at 1 and 5. All distances equal speed times hours. In [53] the word at offset 12 equals 60 times the hours.
* **Sonar.** NEP002[12] describes a 5,000 ft/s echo. Each of the ten 21-byte rows in [65] gives the time fraction at bytes 3 and 4. The 32-bit values at offsets 10 and 17 are the round trip and one-way distance in feet. All ten satisfy both the time and distance checks.

| Family | Operand values in index order | Answer values in slot order |
| --- | --- | --- |
| 0 | 2 through 9 | 11 through 18 |
| 1 | 20 through 90 by tens | 20 through 90 by tens |
| 2 | 25, 50, 75, 25, 50, 75, 25, 50 | 50 through 225 by 25 |

NEP002[41] supplies 30 additional lock stages with two or four operands, checked against the stored answer slots and intermediate results. [45] supplies 30 Expert sequences, including division and reduced fractions. The converter scales each fractional sequence to one common denominator and checks every transition.

The added ship banks cover pressure [56, 57], decimal echo time [66], temperature [88], toxicity [120], heading [129, 130], ballast [134, 135] and changes of speed [145, 146, 149, 150]. All 168 answers are checked against the corresponding arithmetic. Together with the original 48 questions this gives 216 ship problems. Voyager Dragon Reef 1 follows the measured opening questions in DOS steering. The general GBA selection rotates through four topics early in Voyager and eight in later sectors and Expert. The row advances on each new voyage. Ship questions open automatically in DOS steering and remain optional in Assisted steering. The station checks the full cargo mask, and the lock advances one slot every 30 video frames. The two-error assistance threshold and save format are GBA choices. The [prompt index](build/voyage/prompts.csv) records when each question opens. The later [calculator comparison](#calculator-behavior) covers the updated keypad and arithmetic.

## Graphics records

Selected type 1 bundles start with little-endian 16-bit offsets. In the sampled nested graphics, bytes 0–1 are `47 00`, byte 34 is the row size in bytes and byte 35 is the height. The data from byte 36 fits two pixels per byte. The five terrain banks at NEP001 indices 0, 19, 40, 59 and 78 each contain 62 records with 8 × 8 dimensions.

| Likely frame | DOS bank and indices | Stored pixels | Nonzero extent | Windows counterpart |
| --- | --- | ---: | ---: | --- |
| Submarine | NEP000[26][2–3] | 48 × 27 | 48 × 23 | 1061–1062 |
| Pufferfish | NEP000[34][9] | 40 × 24 | 40 × 15 | 1170 |
| Clam | NEP000[34][3] | 36 × 30 | 36 × 16 | 1164 |
| Vent | NEP000[34][6] | 14 × 61 | 14 × 12 | 1167 |

The first three identities above were checked against live VGA output. The vent identification still rests on Windows bundle order and dimensions. The nonzero extent is a drawing measurement. Collision uses separate data.

## Live VGA checks

I ran the English DOS copy in DOSBox 0.74-3 in VGA mode, with sound devices disabled and no frames skipped. The tests used a temporary player in the first Voyager room of Dragon Reef. The DOS copy ran in an isolated directory. There were two runs, at 12,000 and 6,000 fixed emulator cycles. These settings are emulator parameters, not estimates of the original CPU clock.

**The playfield starts at (8, 16) and ends at (311, 159), inclusive.** That gives 304 × 144 active pixels in a 320 × 200 framebuffer. The 16 rows above it and the 40 below include menu, border and instrument art. The pixel comparison excludes those rows and both side borders.

The first 768 bytes starting at file offset `0x26B6C` in this copy of `ON.EXE` hold 256 RGB triples. Each channel is six bits. The conversion `(v << 2) | (v >> 4)` matches every byte of the captured VGA palette. This offset is release-specific. The executable SHA-256 is `b9f05bedaae7efb5dee504887c11e38cb07448c4c5eb09a734206b20abbd66f8`.

A sampled graphic uses its own 16-entry map at bytes 18–33 of the nested record, including its two-byte prefix. Read the high nibble first. Local index zero leaves the background visible. A nonzero local index can map to VGA entry zero and draw opaque black. The first gameplay sample used 151 distinct indices in the playfield alone. The GBA importer resolves these mappings before building separate indexed palettes for the backgrounds and sprites.

The opening backdrop repeats a 76 × 72 image four times across and twice vertically. The first room contains three scenery lists of 13, 31 and 2 objects. The final two plants draw over the submarine. At the starting position (48, 101), the plant obscures 43 of 756 covered submarine pixels. Including the separate dock door, collectible and foreground produced exact matches at 14 sampled poses. One sample faces left, several cross the plants, and five show the collectible gone.

[check_dos_vga.py](tools/check_dos_vga.py) checks the DOS ZIP against the captured palette digest and [14 playfield digests](tools/dos_vga_samples.csv). The CSV records observed top-left positions, frame numbers and SHA-256 hashes of the 43,776 row-major palette indices in each crop. A negative item frame means absent. These checks test drawing at measured poses. They do not predict the poses from controller input.

```sh
python3 -B gba/tools/check_dos_vga.py
```

## Timing measurements

I measured time in native DOSBox video frames at 70.086304 frames/s. The puffer program in NEP001[9] has eight initial poses followed by a 30-update loop. Its lowest pose occurs once per loop at (146, 58), frame 12 of NEP000[34]. I counted the first full match on each visit, ignoring partial refreshes. Repeated full matches on consecutive frames count as one visit.

| Fixed cycles | Capture | First matching video frames | Updates per second |
| ---: | --- | --- | ---: |
| 12,000 | on_000 | 655, 828, 1001 | 12.154 |
| 12,000 | on_001 | 147, 321, 494 | 12.119 |
| 6,000 | on_002 | 64, 237, 410, 583, 757, 930, 1103, 1276 | 12.144 |

Each loop lasted 173 or 174 recorded frames, about 2.47 seconds. Across 11 loops the estimate is **12.14 updates/s**, about 82 milliseconds per update. The one-frame measurement uncertainty is larger than the difference between CPU settings. The results do not establish an exact timer divisor or the timing of every game mode.

For an independent measurement, record at least ten seconds of uninterrupted first-room play in DOSBox with the puffer visible. Use a native 320 × 200 indexed AVI and leave the fish unstunned. The optional command needs FFmpeg, ffprobe and Pillow for the existing movement module. The captures in the ignored build directory are local evidence and can disappear on a clean build. The default check above requires only Python and the DOS ZIP.

```sh
python3 -B gba/tools/check_dos_vga.py --idle gba/build/dos-check/caps/on_002.avi
```

### Movement and ink

* In on_002 a roughly 0.6-second Up press sent the sub from y = 101 to 37. Consecutive vertical displacements began at 1, 2, 3, 3, 4, 5 and 6 pixels, then tapered back to 1. In on_001 a longer Up press produced repeated 6-pixel steps. Six pixels per update corresponds to about 73 pixels/s. The key timings came from the host and are approximate.
* Two roughly 0.65-second Right presses at different heights and CPU settings each moved the sub from x = 48 to 98. In on_002 the 16 changes spanned video frames 1230–1317, about 1.24 seconds between the first and last change. The sub continued moving after release. Eight ticks of rightward thrust and the subsequent coast reproduce this distance.
* NEP000[27][0] matched all 47 covered pixels of the 8 × 8 ink pellet. In on_003 its x positions at video frames 59, 65, 71, 76, 82, 88, 94 and 99 were 80, 92, 104, 116, 128, 140, 152 and 164. That is 12 pixels per update, about 146 pixels/s.
* In two hits the first expanding ink effect and first fully visible resumed fish pose occurred at frames 105–480 and 91–466. Both intervals were 375 video frames, about 5.35 seconds or 65 updates. This measures visible recovery. It does not establish the exact duration of damage immunity.

## GBA checks

The active build uses a 240 × 144 view and 16-pixel instrument strip with 64 pixels of horizontal travel. It converts VGA colors to the GBA's five bits per channel. The source palette lookup happens before packing, keeping transparent pixels distinct from opaque black. The 376 rooms share a 224-slot background palette and a 224-slot sprite palette, including padding. Only exact five-bit color matches are merged. Sea Forest has up to 13 foreground sprites in one room. Short scenery uses 32 × 32 objects and taller scenery uses 32 × 64. Actors switch to cloud graphics during scripted reactions. Splashes and damage flashes use separate objects when the 32 KiB object tile bank has space.

The assisted mGBA test compares the opening playfield against the left 240 × 144 crop of DOSBox capture `on_015`. The RGB channels are compared after truncation to five bits. All 34,560 pixels match in that pose. The other 14-pose check above concerns the full DOS playfield in Python. A turn in clear water matches 2,423 opaque pixels across four poses in NEP000[26]. The test also compares 9,728 opaque pixels in 17 mGBA poses against NEP001[36, 55, 74, 93] and NEP002[216, 221]. These include both directions of the Snapper, the seam between its two objects, a mutant, Substance X, three sharks, the Alien Artifact and its beam. The synchronized captures below also include the 80-pixel mouth animation in motion. The pixel comparison excludes the 16-pixel instrument strip. The long and short recordings together reach every room.

In DOS steering, [terrain checks](src/sector.h) follow ON.EXE 0xCF71. Both leading edges are checked before either coordinate changes. The probes span x − 20 through x + 19 and y − 8 through y + 7. The horizontal center wraps between 0 and 302 and the vertical center between −1 and 142. Assisted steering retains the earlier per-pixel hull sweep.

The native check sweeps reachable hull positions from each starting dock, reaches 275 pickups, 30 checkpoint positions and 30 station doors, and runs the patrols in each room for 1,500 ticks. It checks guidance from every room to each possible last pickup or exit. The [native reaction test](tests/sector.cpp) separately runs both handlers for 489 initially visible and running actors. Of the 978 cases, 378 show cloud frames and two trigger the final missions’ special sequences. The mGBA replay completes both campaigns under each steering mode using button input and cartridge resets. It tests all 60 lock stages, a calculator transfer, each delivery and reload, rescues, both final missions, log browsing, changing campaigns and a new voyage. Separate runs leave a piece behind and exhaust oxygen in Voyager sector 2. This campaign replay tests completion and progression. The separate paired replays below measure visual and timing differences.

## Synchronized gameplay

[Video with two audio tracks](build/comparison/comparison.mp4) · [Per-tick CSV](build/comparison/timeline.csv) · [Results by run](build/comparison/results.json) · [Reproduction steps](README.md#compare-dos-and-gba-gameplay)

**All 4,373 short replay pairs match at GBA color depth.** The [twelve focused tests](tests/sync/scenarios.py) and [32 sector and finale dives](tests/sync/dives.txt) contain 4,329 swimming updates and 44 starting frames. Across 78 distinct rooms, the comparison checks 151,130,880 pixel pairs, 51 room crossings and 23 loose cargo pickups. One differing pixel in the 240 × 144 camera crop fails the run. The original captures supply the pixels for this check before video encoding.

| Area | Voyager rooms | Voyager frames | Expert rooms | Expert frames |
| --- | ---: | ---: | ---: | ---: |
| Dragon Reef | 7 | 1,195 | 4 | 228 |
| Fossil Trench | 8 | 305 | 4 | 221 |
| Limestone Ridge | 7 | 301 | 9 | 349 |
| Sea Forest | 7 | 303 | 5 | 236 |
| Hammerhead | 6 | 348 | 5 | 303 |
| Final mission | 5 | 154 | 11 | 430 |
| **Total** | **40** | **2,606** | **38** | **1,767** |

Room counts distinguish campaign and sector. A repeat visit counts once. The 12 focused tests add frames to Voyager Dragon Reef and Expert Limestone Ridge. Each additional dive starts at its own dock. These samples establish agreement along their recorded paths, including every finale room. The separate controller tests cover full campaign progression.

The [comparison](tests/sync/compare.py) checks the room, sub center, signed velocity, pose, sub image, cargo, oxygen, protection timer, ink supply and both active shot slots. It compares all 87,549 actor states across the loaded sector programs, including 7,259 in the sub’s room and 297 reactions still running outside that room. The [reader](tests/sync/capture.py) checks position, image, facing, visibility, pause state, frame range, contact effect, instruction and return addresses, loop counters and saved pose. Patrol flags match on every tick.

| Recording | Observed on both systems |
| --- | --- |
| Thrust and coast | Seven Up steps give a 64-pixel rise after coasting. Eight Right steps give 50 pixels. |
| Reverse thrust | Both axes reverse and coast with matching velocities and poses. |
| Rock contact | The sub stops at x = 28 on tick 30. |
| Room crossing and return | The sub exits right on tick 56 and returns on tick 81. |
| Expert downcurrent | The sub enters the next room at y = −1 on tick 43 and turns with the current. |
| Repeat enemy contact | Oxygen falls on ticks 40 and 70. Protection lasts 30 ticks. |
| Ink hit and recovery | The pellet reaches (94, 49) on tick 19. The puffer reacts on 24 and resumes its patrol on 89. |
| Rapid fire and turning | Both slots are busy on tick 10. Rising fire moves (+12, −3). A bow-on shot bursts in place on tick 62. Six shots cost six ink. |
| Downward fire | The projectile moves (+12, +3) each step until the reef stops it. |
| Left-facing fire | The sub fires from poses 5, 3, 1 and 0. The last two shots move (−12, −3) and (−12, +3). |
| Two shots at one target | The second pellet crosses the first splash on tick 25 and passes through the reacting puffer. |
| Music and idle patrols | The clam repeats after 19 steps and the puffer after 30. Both match throughout the 103 samples. |
| Voyager Fossil Trench 3 | On ticks 85–89 the Snapper turns and shows frames 37, 38, 39, 38, 37. The open mouth spans two GBA objects. |
| Expert Fossil Trench 1 | The Snapper hits on tick 96. Its mouth opens over the damage flash on tick 100. |
| Expert Sea Forest 1 | The moving hull clears parts of a swaying plant in room 2. |
| Voyager finale | Both mutants, the container’s red shots and the pickup match. The script sets the recovery flag on tick 110. |
| Expert finale | Seven of the eleven shark hits occur in room 7. Both systems set the recovery flag on tick 429. |

### Full dives and rescues

[Dragon Reef 1 replay](build/voyage/dragon-reef-1.mp4) · [Full results](build/voyage/results.json) · [Swimming timeline](build/voyage/timeline.csv) · [Reproduction steps](README.md#full-dives-and-checkpoint-replay)

**All 28,592 paired playfields and 579,119 patrol states match.** The 30 regular dives collect all 275 items. Together with a separate rescue they cover 360 rooms, 524 room changes and six rescues. Of those changes, 188 return to a room visited earlier in the same run. The short suite adds all 16 finale rooms for a combined 376. The [dated route table](verification/2026-12-27-routes.csv) includes each regular sector, the rescue branch and both finale runs.

The [full replay runner](tests/sync/voyage.py) starts each regular sector separately and checks every swimming update through the room 12 door. The two [campaign routes](tests/dos_controls.py) supply the same direction and fire inputs to each emulator. The [DOS dialog scripts](tests/sync/dialogs/) specify the last swimming tick, delay in emulated milliseconds, keys and an event label. GBA inputs use video frames. This lets the two interfaces take different lengths of time while keeping the next swimming input aligned. The comparison uses the original captured pixels before video compression.

The [ship signal logic](src/signals.h) uses the room triggers from DOS routine `0xF620`. The heading table at `DS:19CA` selects which coordinates to test. Bit 5 permits another alert on re-entry. The warning counts down over 35 swimming steps. The marker uses the pose offsets at `DS:1428` and disappears during a hull blink. The [prompt index](build/voyage/prompts.csv) preserves the raw DOS keys, since fractions and calculator operations can require several keystrokes. The [educational replay](tests/sync/education_report.py) also compares the actual selected bank and row against DOS and checks submitted digits against the independent answers.

In Voyager Fossil Trench 2 the sub runs out of oxygen in room 6. At tick 384 DOS returns to the starting dock with six cargo pieces. The [patrol program](src/patrol.h) runs for 29 departure steps. A fresh launch has an additional step under the instructions. A midpoint rescue opens on an empty room instead. Both rescues preserve the shared pickup animation counter.

The contact handler at `0xCA60` skips oxygen changes while the damage protection timer runs, including contact with Zoom’s tank. In Voyager Fossil Trench 2 a hit on tick 588 leaves one bar. The tank in room 8 restores four bars on tick 619. In the separate Dragon Reef 1 rescue, DOS and the GBA resume in room 7 at (50, 30) on tick 474 with cargo mask `0x32E` and 19 pellets. The GBA also reloads its temporary save at zero oxygen and spends one reserve.

The Dragon Reef 1 replay continues through both locks and delivery. Both emulators enter Dragon Reef 2 at (64, 98) with empty cargo, four oxygen bars and 21 pellets. The [station probe](tests/sync/stations.py) records the other lock stages and next launches separately from the swimming comparison. It uses regular keyboard events for both stops. The [handoff](HANDOFF.md) tracks the paired outcomes and identifies the tested ROM.

### Why the same sprites looked different

The dock departure advances the patrols 29 times. One more update runs under the instructions before steering begins. Starting the patrol scripts at the first player input put the clam and puffer on different frames. The sub renderer at `0xCB91` also uses the current animation phase before toggling it. DOS steering now applies both rules. The foreground and pickup counters advance independently. The damage flash sits behind the attacking actor, and the second shot draws above the first when they overlap.

The [foreground renderer](src/reef_view.h) draws overlapping records in file order. One Sea Forest frond narrows from 24 pixels to 20. Five rows can retain pixels from its previous image. DOS restores a 48 × 29 rectangle under the previous hull at `0xCAF4` and writes 48 × 27 at the new position at `0xCB91` when the hull is visible. Actors can clear individual rows too. The [importer](tools/dos_assets.py) prepares all 32 combinations. This resolves the residual pixels in Voyager Sea Forest 3 room 2 and Expert Sea Forest 2 room 11. The last protection blink uses the display phase from before the timer expires.

[Ink handling](src/ink.h) follows the nine muzzle positions and seven directions at `0xD8A5`. Each step moves a flying shot in three four-pixel increments. [Patrols](src/patrol.h) move first, then test the hull and the previous pellet positions. A new shot can hit terrain on its launch step and an enemy on the next. The three splash images occupy the shot slot until the following update. Enemy scripts select the larger ink clouds from NEP000[27]. Assisted steering keeps horizontal aim and its earlier damage and stun timing.

### What the audio establishes

The dock accounts for 174 timer interrupts before control begins. The converter identifies the next enabled note for each sector to avoid starting halfway through a decaying sound. The first left-channel sample above 512 in absolute value arrives at 109.1 ms in DOSBox and 101.4 ms in mGBA. The score continues at the same point on room changes. In the Expert downcurrent run the nine new percussion attacks in room two arrive 18.0–19.0 ms later on GBA. These times use the first controllable frame on each system as zero.

#### Changes of instrumentation

In the English executable, the entry routine at 0x752a starts a fresh score on launch. On a room change the AdLib path at 0x7672 enables and disables voices immediately. It sets the pending flag at 0x76df. The next callback at 0x73c1 applies the new transposition and clears that flag at 0x74f9. In the downcurrent trace, room two enables mask 0x410 instead of 0x010. The pending key goes from −3 to −1 semitones. The callback follows 2,046 ms later. The GBA holds the key from the beginning of the phrase through any subsequent crossings where that mix exists.

The [converter](tools/dos_audio.py) first reuses a room mix with the required score, destination voice mask and held key. It keeps the original 38 full-length transition arrangements. Those cover every launch exit and prioritize other combinations by directed exits per sample. A [profile of the 30 dives and rescue](tools/bridge_usage.csv) adds 148 arrangements. For each new mix the converter drops only the samples before the earliest measured use minus a lead-in of 2,048 samples, with 256 more for each repeat visit. It rounds the starting offset down to a multiple of 256. It renders, normalizes and fades the entire source before trimming. This saves 4,672,256 bytes of PCM.

The [GBA player](src/reef_audio.h) subtracts the stored offset from the current phrase position when seeking. On an unrepresented route or earlier arrival it chooses the destination arrangement at the same phrase position. That choice lasts through mute and resume. A [timing test](tests/sync/bridge_check.py) varies the arrival in Voyager Dragon Reef 2 with three different pauses. The [recorded routes](verification/2026-12-27-storage-crossings.csv) exercise 157 native mixes, 132 full transition clips and 231 trimmed clips, counting repeat visits. Four reserve launches are separate. The [report](tests/sync/audio_report.py) checks both the active mixer pointer and its sample cursor against the expected phrase phase.

#### Effects and movies

The [DOSBox observer](tests/sync/dos_probe.cpp) reads requests for one-shot effects at 0x72dc, repeats at 0x730b and cancellations at 0x733b. It traces score starts at 0x770c, stops at 0x774a, and the Expert voice tables at 0x7902 and 0x784c. The [mGBA observer](tests/sync/mixer_trace.h) reads active Maxmod source addresses and 20.12 playback cursors after each video frame. The test uses the matching release ELF and the ROM sample table. It writes no instrumentation into the cartridge.

The first regular delivery stops the swimming score before the lock. The AdLib driver calls effect 38 for each of four movements spaced nine PIT ticks apart, then waits 73 ticks. Effect 39 ends each number setup. Effect 32 indicates success, 33 indicates a mistake, and 28 accompanies the text. The GBA preserves the selectable stops, compresses the number setup into one clunk per stage and schedules the four clicks at display frames 0, 7, 15 and 22. A press can end a group early.

During the opening, effect 41 follows the 21 plotted positions. The ship approach repeats 42 while voices 7 and 10 are disabled. The score continues with those voices enabled as the ship appears. The three logo accents use the third opening record. The title menu uses the opening score. The GBA briefing allows early advance and skips the PC sign-in.

Voyager repeats a 350-tick phrase, starts 44 on surfacing and repeats 45 until the flyover finishes. The Expert score changes every 466 ticks. The AdLib table starts at DS offset 0xa54. Its nine phrases use six distinct voice masks. The [converter](tools/dos_audio.py) reads their order from the supplied executable and shares identical arrangements. The [audio report](tests/sync/audio_report.py) compares the driver and mixer events, plus 20 ms RMS windows through 10.3 seconds of Voyager and 57.5 seconds of Expert. All eight [Expert changes](verification/2026-12-28-readiness-timings.csv) land within 16.4 ms of their DOS counterparts relative to the first phrase.

For the Expert [capture](tests/sync/scenes.py), setting `NEPTUNE_RECOVERY=1` prevents the probe from pressing Enter during the ending. With no key presses the 64-second trace reaches the next score cycle. In a separate trace, pressing Enter after the crew arrived took DOS back to sign-in. The [importer](tests/sync/import_scenes.py) takes frames 140 through 1579 at 25 Hz, with the same central 240 × 144 crop as Voyager. The last movement in that crop occurs at source frame 1322, or 47.28 seconds into the clip. The antenna to the right of the crop keeps moving on DOS. The GBA shows an A prompt during the final hold and returns to the saved completion panel at the end of the cycle. [Native capture](verification/2026-12-28-expert-deck.png)

#### Recorded output

The [audio analysis](tests/sync/audio_sync.py) compares normalized spectral magnitudes in 32 ms windows, searching ±1 second in 10 ms steps. The shot-free passage includes ambient effects. Both measured windows put the GBA about 20 ms ahead of DOS. These measurements include emulator buffering.

| Passage | Previous best offset | Current best offset | Similarity at zero offset | Similarity after alignment |
| --- | ---: | ---: | ---: | ---: |
| 1.0–3.6 s | GBA 620 ms late | GBA 20 ms early | 0.919 | 0.969 |
| 5.0–7.2 s | GBA 200 ms late | GBA 20 ms early | 0.904 | 0.957 |

Subtracting the shot-free capture from the matching firing run isolates the first differences above 1,024 sample units near launch and impact. From tick zero these occur at 1,496.0 and 1,908.1 ms on DOS, versus 1,558.0 and 1,976.7 ms on GBA. The shot-to-impact intervals are 412.1 and 418.7 ms, a difference of 6.6 ms. The previous cartridge measured 335.0 ms on GBA.

### How the recordings line up

The [DOSBox probe](tests/sync/dos_probe.cpp) runs the supplied English executable unmodified with fixed 6,000 cycles and OPL2. It queues keyboard events at `0xC6FB` to allow both keys of a diagonal to arrive, checks the actual thrust and buffered Space input at `0xC56B`, then records state, actors and VGA memory at `0xC34C`. Tick zero is the first controllable frame. The [recorder](tests/sync/record.py) selects DOS sectors with the original `/P` option. Voyager uses even codes 0–28, Expert uses 30–58, and the finales use 60 and 62. The first Voyager sector is the default. For later stages mGBA launches from a temporary in-memory save at the preceding station. The [mGBA probe](tests/sync/gba_probe.c) reads field offsets from the matching ELF and captures the release ROM two video frames after each simulation update to include its display transfer.

The [comparison](tests/sync/compare.py) verifies the complete input stream, compares ticks without shifting either run, crops the DOS playfield at the GBA camera position and compares all 34,560 pixels per pair at GBA color depth. The CSV uses sector-local room numbers starting at one, center coordinates, velocities in eighths of a pixel per tick, DOS current components and the GBA button bit mask. It also records the cargo mask, DOS contact code and both patrol flag words. The video’s “secured” label follows bit 15 of each game’s patrol flags. The JSON lists DOS first and GBA second for paired measurements. Stun intervals exclude the resume tick.

The video plays each step at the nominal DOS timer rate of 1,193,182 / 98,304 Hz. Each chapter starts its two mono audio tracks at the corresponding emulator sample counters and retains their native speed, trimming or padding the tail. Individual room loads can shift native sound by about one tick relative to this fixed-rate video. Use the raw sample timestamps for timing work.

## Educational gameplay on DOS steering

The supplied English `ON.EXE` uses a 0x3600-byte MZ header. File offsets below include that header. Its data segment starts at file offset `0x26A30`.

| DOS location | Observation | Handheld implementation |
| --- | --- | --- |
| `0x594B`, `DS:0094` | Ten zone entries give Voyager levels 0, 0, 1, 1, 1 and Expert levels 2, 2, 2, 3, 3. | [Table extraction](tools/education.py) checks these values against the supplied executable. |
| `0xF812`, `DS:1AD9` | Signal × 8 plus level × 2 selects a pair of topics. A random draw chooses the member. | [Selection](src/education.h) indexes the same 62 records. Signal 0 selects a lock and signal 1 a canister. |
| `0xF92C`, `0xFC79` | Bank number equals 40 + 4 × topic + level. The next draw modulo the first record byte selects a row. At `0xFC92`, SI holds the chosen row. | [Card generation](tools/question_banks.py) decodes mixed numbers and signed fixed-point values using rational arithmetic. The ten rows of bank 82 have no entry in the selector. |
| `0x5989`, `0x26896` | DOS seeds a 32-bit generator from the timer. Each draw multiplies by `0x015A4E35`, adds one and returns bits 16–30. Other routines consume draws too. | After RC4, new files use the GBA timer, campaign and slot to choose a persistent seed. The selector combines it with the voyage, delivery and signal before the two DOS draws. The same encounter survives resets and rescues. A live DOS session can draw a different sequence. |
| `0x156FB`, `DS:AB30` | The station record is 47 bytes. Its first byte names the dial family and two 23-byte equations follow. | The [capture check](tests/sync/selection.py) compares the 47 bytes in memory with the source file. The generator evaluates all 116 equations left to right and verifies their answers against the outer marks. |
| `0x15B75`, `0x15CEE` | The outer dial advances four delays of nine timer ticks each before each 73-tick dwell. The second equation continues from the first position. | DOS steering displays a horizontal window over the eight labels. Each advance takes about 90 GBA frames. The calculator pauses the dial. |
| `0x15D49`–`0x15E35` | A wrong stop or missing the correct mark twice loses one oxygen bar. With oxygen left, the ship supplies the solution. | The cartridge shows the final calculation and waits for A. Assisted steering preserves its existing dial behavior. |

The [recorded route](tools/first_voyage.csv) has 80 distinct ship encounters. At 66 of them the two eligible topics differ. At the other 14 both entries select the same topic. On seeded files the GBA avoids drawing the identical bank and row for the same signal in consecutive sectors of one difficulty. This extra rule applies to the complete pair at a station. Files without a seed retain the earlier selections until their next voyage, which also lets the paired DOS tests replay the original route.

The [feedback capture](tests/sync/feedback.py) records the oxygen byte at `DS:59E3` and the actual DOS screen before each scripted key. The [mGBA tests](tests/sync/mistakes.py) cover retry, help, equivalent inputs, calculator use, a missed lock and rescue after an incorrect signed answer. The [paired report](tests/sync/feedback_report.py) compares oxygen counts and places the two layouts side by side for review. The handheld shows the full transmission before the instrument. Swimming comparisons exclude the menus, which have [separate pixel checks](tests/sync/monitor_check.py).

### Rendering the question instruments

The [asset probe](tests/sync/panel_probe.cpp) runs a disposable copy of the English game as far as the first ship question of Voyager sector 3. A child process starts at `0xF83B` with the requested topic in AX and level in `DS:A87B`. The normal resource loader reads the corresponding bank. At `0xFC92`, the importer supplies a valid zero-based row in SI. At `0xF9F2`, the DOS drawing routines have finished. The importer takes the 160 × 144 region at (7, 16) from the indexed VGA display. These forced selections only supply artwork. All comparisons of DOS selection and gameplay still use the read-only observer.

The DOS pie chart can permute the food names independently of the slice sizes. The handheld question templates ask for canned food alone or canned and frozen together. On the half-pie variant, the [converter](tools/instruments.py) uses the legend from the recorded 109/1 question so those names describe the intended portions. It preserves the original slice pixels. All 88 first-voyage instrument crops agree after resolving that variation.

The [GBA renderer](src/monitors.cpp) uses the same bank order as the compiled lessons. Each topic provides a base 20 × 18 map, tile descriptions and a record index. The [compiler](tools/instruments.py) stores a palette index and a short list of changes per question. Each change packs a six-bit distance and ten-bit tile index. Distance 63 sets an absolute cell position. Tiles use a shared dictionary of scanline pairs. The renderer reads just the selected record and expands only the visible tiles. This removes the earlier 40,456-byte topic buffer. Reopening a message or using the calculator keeps the same lesson. See the [import and verification instructions](HANDOFF.md#dynamic-math-instruments).

### Calculator behavior

The English DOS game describes calculator controls in NEP002 record 0, entries 10 through 14. Record 2 holds the new-player messages. Record 5 supplies the three calculator errors. The [reader builder](tools/readers.py) preserves the errors, replaces the DOS slash glyph with / and wraps them for the handheld. The fourth warning covers a handheld transfer that cannot fit the answer field.

The [keyboard replay](tests/sync/calculator_check.py) starts on the first Expert Sea Forest 2 speed question (e10, tick 65). The ordinary [DOS observer](tests/sync/dos_probe.cpp) presses real keyboard keys. Each sample captures the indexed display before the next key. The test reads VGA color 10 at the display, including the decimal points between digit cells and the separate operator, M and F indicators. It compares these readings against the actual glyph pixels on the release ROM. The three recorded DOS alert frames are identified by hash. Their GBA text is checked against the source messages. The speed answer is submitted before the next question at tick 344, where Recall returns zero.

A second replay starts on Voyager Dragon Reef 2 (v01, tick 172). Store 400, submit it and acknowledge the hint. Oxygen drops from three bars to two. The calculator shows zero with no M indicator, and Recall still shows zero. The retry accepts 500. The [replay](tests/sync/calculator_check.py) checks these states on the GBA and compares the display with the DOS recording.

| Input | Observed behavior |
| --- | --- |
| 2 + 3 × 4 = | 14. Multiplication and division take precedence. Another operator while waiting for a number is ignored. |
| 1 ÷ 3 = × 3 = | .999999999. The nine-digit decimal result feeds the next calculation. |
| Frac 1 / 3 × 3 = | 1. Fractions stay exact through multiplication by a small integer. |
| 1 ÷ 1024 and 3 ÷ 1024 | .000976562 and .002929688. These two ties round to even. |
| 2 Frac 1 / 3 + Frac 1 / 6 = | 2 1/2. The calculator reduces computed fractions, including the fractional part of a mixed result. |
| 9 + 3 Clear 2 = | 11. A second Clear before entering 2 cancels addition and gives 2. |
| 12.3 + 4.67 = Store Clear Clear 9 × Recall = | 152.73. Recall supplies the right operand and leaves 16.97 in memory. |

The [arithmetic implementation](src/calculator.cpp) keeps decimal digits and their scale separately from the numerator and denominator. It uses integer intermediates and rounds decimal results to the space left in the nine-digit field. Mixed-number entry accepts two whole digits, two numerator digits and three denominator digits. Calculations that exceed the fraction fields fall back to decimal output. The [comparison table](verification/ui-review/calculator.csv) records each tested sequence. These examples establish the observed behavior on those inputs. They do not exhaust every possible sequence.

The DOS calculator sits within the problem and the Enter key sends the answer. On the GBA, Select opens a full panel and Start copies an exactly representable value. A separate Start press on the problem submits the answer. RC4 used A for that last step. The handheld keeps the optional calculator during ballast selection and station locks. Neither screen accepts a numeric transfer. The dial stays paused. Closing the calculator preserves its entry and memory during an attempt. A retry, new question or new lock stage starts with an empty calculator. Calculator state uses no SRAM.

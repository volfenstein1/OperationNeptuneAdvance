# Operation Neptune Advance · Software verification

28 December 2026 · [Working ROM](../OperationNeptuneAdvance.gba) · [DOS and GBA comparisons](2026-12-28-readiness-screens.png) · [Handoff](../HANDOFF.md)

The hardware readiness and DOS fidelity checks passed on the host and in mGBA. The player’s physical GBA, screen, speaker and cartridge remain untested. The archived RC3 package predates this work.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| OperationNeptuneAdvance.gba | 33,536,092 | `66fd59f0bd3718b03959f93ef733808fca607e442d657bea12cfacd0baf0c372` |
| OperationNeptuneAdvance.elf | 42,437,504 | `5875996c43b56f2815ccb66aec572f8fa53465610884dec3f7c91f5661ad46a4` |

The ROM has 18,340 bytes free within 32 MiB. The six-file save layout is unchanged. All tests used disposable SRAM. The player's existing save and the RC1, RC2 and RC3 packages retained their original hashes.

## Performance and stability

[Costs by action](2026-12-28-readiness-actions.csv) · [Costs by room](2026-12-28-readiness-rooms.csv) · [RC2 baseline](2026-12-28-rc2-actions.csv)

The last full timing baseline was RC2. The new run covered the same 44 short routes, 30 complete dives and one rescue branch. The title and Files are now separate screens, so the number of boot and menu updates changed.

| Measurement | RC2 | Working build |
| --- | ---: | ---: |
| Transfers longer than VBlank | 485 | 0 |
| Longest transfer as a share of VBlank | 131.78% | 88.62% |
| Missed swimming frames | 0 | 0 |
| Highest CPU cost during swimming | 84.48% | 92.98% |
| Missed frames while preparing diagrams | 90 | 0 |
| Missed frames redrawing answers | 327 | 0 |
| Missed frames opening an answer from a transmission | 224 | 214 |
| Missed frames opening a lock from a transmission | 90 | 60 |
| Missed frames across the full suite | 1,550 | 1,467 |

The [room loader](../src/room_art.cpp) stages up to 256 tiles in unused background memory during active display. It switches maps and transfers at most 384 more tiles in VBlank. The next update returns the staged tiles to the regular map. This trades some swimming CPU time for shorter transfers. The largest room temporarily uses every background block.

The [timer](../tests/sync/frame_trace.h) counts 64 CPU cycles per tick. The budgets are 4,389 ticks per video frame and 1,309 per VBlank. Across 191,677 updates, all 162,284 swimming updates met their frame budget. Both displayed playfields agreed at all 575 room changes, including four rescue relocations. All 30 departures matched independent launches. The profiled replays matched the uninstrumented captures for playfield, actors, state, audio and applicable menus.

- **Transfer peak** — Voyager Limestone Ridge 1, room 8 to 9 at tick 534, used 1,160 ticks. The former worst case, Expert Limestone Ridge 2 room 2, now peaks at 1,158 ticks.
- **CPU peak** — Voyager Sea Forest 1, room 2 down to 5 at tick 357, took 4,081 ticks. Check this crossing on hardware for stutter or an audio break.
- **Stress tests** — Sixteen immediate reversals matched DOS. Two simultaneous ink shots worked in Voyager Sea Forest 2 room 11 under both steering modes. Peak VBlank in the separate stress runs was 1,165 ticks, or 89.0%. Fifty calculator round trips and fifty solution and diagram round trips retained their screens and resource counts. Each transition took one or two extra frames.
- **Remaining delays** — All recorded misses occurred during boot, loads or screen changes. The longest was three consecutive extra frames, about 50 ms, during boot, station loading or completion of a lock.
- **Endurance** — One 178,346-frame session ran for 49 minutes 46 seconds of game time. Both campaigns finished with five reserve rescues and eight station or results reloads. Both second voyages started. A further 100 alternating reloads and a final cold reset preserved progress. Repeated loads within each campaign had identical peak costs and stable resource counts.

## Story and math

[Full dives](2026-12-28-readiness-dives.csv) · [Selected questions](2026-12-28-readiness-selections.csv) · [Instruments](2026-12-28-readiness-instruments.csv) · [Station stops](2026-12-28-readiness-stations.csv)

- The [story check](../tests/sync/story_check.py) accounted for 45 pages from six radar alerts, three briefings split into six pages, 30 dispatches and three Voyager closing messages. All dispatches, 30 flight logs and the incomplete-cargo warning matched their expected glyphs.
- All 111 first-voyage prompts matched their recorded DOS selections across 68 banks and all four difficulty levels. The [text check](../tests/sync/transmission_check.py) also verified 81 ship replies and 30 station briefings. All 60 dial stops and the subsequent launches matched.
- The [instrument sweep](../tests/sync/monitor_check.py) loaded each of the 1,218 stored rows into an isolated copy of a large room and operated the screens with controller input. This includes ten rows outside the normal selection pool. It matched all 1,139 entry and solution diagrams and their side text. For the other 79 rows it exercised all ten ballast toggles and checked the running total and selections against a fresh redraw.
- All **1,218 hints and 1,218 worked solutions** matched independent text masks after the first and second incorrect entries. The [table check](../tests/sync/explanation_check.py) also matched the stored text and final values for codes, alerts, Assisted questions and both sets of locks. Twelve error and retry scenarios passed. Nine hint or assistance screens were compared with five DOS recordings.
- The [second-voyage test](../tests/sync/repeat.py) used the game’s normal selector at four signals, two per campaign. Each accepted the independently calculated answer. Separate incorrect attempts preserved the original message on L, the hint on R and the retry screen after both. Three reached the worked answer and solved diagram. Voyager sector 7 arrived with two oxygen bars, so the test stopped before the second error would cause a rescue. The full sweep checks that lesson with enough oxygen. Repeat selections use a stable seed and may differ from a live DOS session.
- The calculator matched after 342 keys across 29 calculations. Five valid copies and five rejected copies passed. Both choices on a fresh cartridge, all seven tip triggers and all 21 Pilot Guide pages passed. These tests caught and verified fixes for a background allocation failure after the tips prompt and a sprite overflow when closing the guide.
- On all 360 regular rooms, pausing, checking cargo, entering Settings and resuming preserved the playfields and actors. Oxygen and ink matched on 28,101 swimming frames. Oxygen also matched on 312 math screens.

## Ending and sound

[Expert deck in mGBA](2026-12-28-expert-deck.png) · [29 cue measurements](2026-12-28-readiness-timings.csv) · [524 room changes](2026-12-28-readiness-crossings.csv)

RC3 stopped 18.8 seconds into the Expert recovery. A fresh recording of the supplied DOS version with automated Enter disabled showed the crew still boarding. The GBA now uses 1,440 source frames at 25 Hz. The final movement inside the crop occurs at 47.28 seconds. The A prompt then appears. With no input the GBA returns to results after one 57.6-second music cycle. DOS can keep looping until dismissed. This automatic return is a handheld choice.

The [frame comparison](../tests/sync/presentation_check.py) checked 2,252 opening, 621 Voyager and 3,440 Expert display intervals. Each starts with one black transfer interval. Every subsequent interval matched the reference at GBA color depth. The opening comparison excludes the PC instruction strip and covers 240 × 117 pixels. Both endings cover 240 × 144. The [controls check](../tests/sync/scene_controls.py) exercised normal playback, A, Start and late exits. Results, saves and active audio agreed. The Assisted playthrough also checked boarding, the final deck, results and a power cycle.

The supplied Expert score uses nine phrases with six distinct voice combinations. All eight changes were within 16.4 ms of their DOS driver times relative to the start. Amplitude similarity across the first 57.5 seconds was 0.980 at zero offset. All 396 stored PCM clips passed inspection. The 520 ordinary crossings retained the expected key and playback position, with 363 transition mixes and 157 room mixes. Four additional changes were rescues. Muting, resuming across a phrase change and skipping passed. Unrecorded routes can still change key early if the needed mix or the beginning of a clip is unavailable.

**Timing differences retained after review**

- Measured from the start of control, the shot and impact became audible 62.0 and 68.6 ms later on GBA. The travel interval was 418.7 ms versus 412.1 ms on DOS. The cue CSV measures channel activation, which precedes audible output. The swimming clock was left unchanged to preserve the matched input and impact frames.
- The first two lock stops produced 14 and 22 clicks versus 16 and 24 on DOS. The first five clicks lined up within 20 ms. The shorter setup and early stop on input put the confirmations 253.6 and 267.3 ms earlier relative to the first playable click. The selectable stops stayed the same.
- The opening ship effect was 11.2 ms early. The three logo accents were 29.7 to 49.1 ms early. Voyager surfaced 4.5 ms late. Its flyover started 20.8 ms early and stopped 24.8 ms early. Listen on the physical GBA before adjusting these cues.

## Regression and reproduction

Both campaigns completed using DOS and Assisted steering. The DOS comparisons covered all 376 rooms and 32,965 swimming frame pairs with no playfield or actor differences. Save checks included all six files, 361 byte boundaries in mGBA, 24 damaged images, legacy migration, interrupted writes and erases, and independent file reuse.

Use the matching ROM and ELF. The [gameplay and education commands](../HANDOFF.md#reproduce-and-update), [audio captures](../HANDOFF.md#reproduce-the-audio-checks), [presentation checks](../HANDOFF.md#reproduce-the-presentation-checks) and [timing checks](../HANDOFF.md#repeat-the-timing-checks) cover this pass. Rebuild the DOSBox probe before refreshing the Expert reference. The uninterrupted 1,601-frame source trace has SHA-256 `8d6e0bf202dc714c08fdbf0ab6c2b0ab6fd1568ad73d66a0d3cd0d90e5f21738`. The paired replays reused matching DOS inputs and recaptured the GBA side. The [hardware checklist](../HANDOFF.md#hardware-checklist) lists the remaining physical checks.

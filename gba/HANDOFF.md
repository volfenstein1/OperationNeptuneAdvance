# Operation Neptune Advance handoff

**29 December 2026 · Release candidate 5** · [GitHub release](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.5) · [Software verification](verification/2026-12-29-rc5.md) · [Hardware checklist](verification/RC5-hardware.md)

**Next step** — Test RC5 on a physical GBA and record the ROM hash on the checklist. Keep a backup of any existing save. Use a disposable copy for erase and recovery checks. The ROM has 16,152 bytes free on a 32 MiB cartridge.

| RC5 file | SHA-256 | Bytes |
| --- | --- | ---: |
| [OperationNeptuneAdvance.gba in the release ZIP](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/download/v1.0.0-rc.5/Operation-Neptune-Advance-RC5.zip) | `c798829574910ac88570d01a971d289f1756e94e636e36d7d08a7641007316c9` | 33,538,280 |
| Matching probe ELF, archived locally under `build/verified-rc5/` | `755cfa5d888c2ceeaeedfef2d7508b2ef4ace07dc39b3669236b06c36f9d9d00` | 42,451,036 |

**Location** — The [HUD](../docs/screenshots/dragon-reef.png) now names the zone and sector. The [route guide](README.md#voyager-route-guide) uses the same labels. Both final missions show the current room. The [HUD checks](verification/ui-review/hud-location-tests.txt) cover all 376 rooms and the return from a ship alert.

**Control hints** — A gold triangle marks messages waiting for A. The [first tip](../docs/screenshots/tip.png) introduces it. Settings and math entry rely on the highlighted row or digit. The [calculator](../docs/screenshots/calculator.png) shows Copy once, and the station briefing distinguishes starting a timed lock from resuming one. The [control hint checks](verification/ui-review/control-hints-tests.txt) cover the new layouts and replay timing.

**Question variety** — Each new file draws from the original DOS topic pairs for its difficulty. The [question selection checks](verification/ui-review/question-variety-tests.txt) cover first dives, reloading, rescues and both steering modes. The retry screen keeps the operands visible next to the instrument. See the [player guide](README.md#supplies-and-puzzles) for the behavior on an older file.

The [save code](src/save_slots.cpp) stores a nonzero 16-bit seed and its complement in the four unused bytes after each 12-byte record. Both copies use the original commit tag. Existing files keep their questions until **New voyage**. A new file samples the timer after the opening and tips prompt. Erasing a file clears both copies of its seed. Back up saves before testing on hardware.

**Math controls** — Start submits answers. A changes signs and toggles ballast weights. Stop the timed dial with A or Start. In the calculator, Start copies and returns to the question for review. Submitting requires a fresh Start press. Scoring is unchanged. The [mGBA checks](verification/ui-review/math-controls-tests.txt) cover both campaigns, calculator transfers and simultaneous button presses.

**28 December 2026 · Release candidate 4** · [GitHub release](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.4) · [Software verification](verification/2026-12-28-readiness.md) · [Hardware checklist](verification/RC4-hardware.md)

**RC4 baseline** — The [readiness and fidelity pass](#hardware-readiness-and-dos-fidelity) covers the 75 replays, extended play, the full Expert recovery and the story and math checks. The ROM uses the six-file save layout from RC2.

| RC4 file | SHA-256 | Bytes |
| --- | --- | ---: |
| [OperationNeptuneAdvance.gba in the release ZIP](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/download/v1.0.0-rc.4/Operation-Neptune-Advance-RC4.zip) | `66fd59f0bd3718b03959f93ef733808fca607e442d657bea12cfacd0baf0c372` | 33,536,092 |
| Matching probe ELF, archived locally under `build/verified-rc4/` | `5875996c43b56f2815ccb66aec572f8fa53465610884dec3f7c91f5661ad46a4` | 42,437,504 |

The new filenames preserve the verified ROM and ELF contents, including cartridge header `DRAGON REEF` / `ONRE`. Older packages retain their original filenames. See [save migration](README.md#saves-and-rescue) before switching builds.

**Archived RC3** · [ZIP](releases/Operation-Neptune-Advance-RC3.zip) · [ZIP checksum](releases/Operation-Neptune-Advance-RC3.zip.sha256) · [Release notes](releases/RC3/RELEASE.md) · [RC3 software results](verification/2026-12-28-rc3-tests.txt). Its ROM starts with hash `0821fd2d` and predates the following changes.

**[Title and file selection](#title-and-file-selection)** · [Final layout](verification/ui-review/start-final.png) · [Navigation and erasing](verification/2026-12-28-rc3-files.png) · [Opening and first dive](verification/2026-12-28-rc3-opening.png)

**[Quick resume and the opening](#quick-resume-and-the-opening)** · [Six files and erase confirmation](verification/2026-12-28-rc2-files.png) · [New game through first dive](verification/2026-12-28-rc2-opening.png) · [Frame costs](verification/2026-12-28-rc2-actions.csv) · [Rooms](verification/2026-12-28-rc2-rooms.csv)

**[Performance and stability](#performance-and-stability)** · [Results](verification/2026-12-28-m6-tests.txt) · [Frame costs by action](verification/2026-12-28-m6-actions.csv) · [Room details](verification/2026-12-28-m6-rooms.csv)

**[ROM storage and room music](#rom-storage-and-room-music)** · Historical build `32df6051` · [Verification](verification/2026-12-27-storage-tests.txt) · [Crossings](verification/2026-12-27-storage-crossings.csv) · [Listen before and after](build/storage/room-9-before-after.wav)

**[Calculator fidelity](#calculator-fidelity)** · Historical build `2e20bfa1` · [Worked speed problem](verification/ui-review/calculator.png) · [DOS and GBA](verification/ui-review/calculator-dos.png) · [Verification](verification/ui-review/calculator-tests.txt)

**[Dynamic math instruments](#dynamic-math-instruments)** · Historical build `6577934a` · [Twelve screens](verification/ui-review/monitors.png) · [Second voyage before and after](verification/ui-review/repeat-instruments.png) · [Verification](verification/ui-review/monitor-tests.txt)

**Educational and narrative fidelity** · Historical build `a9101464` · [Hint and retry flow](verification/ui-review/learning.png) · [First dive and story](verification/ui-review/story.png) · [Verification](verification/ui-review/fidelity-tests.txt)

**Full transmissions** · Historical build `55cdc092` · [Ship questions](verification/ui-review/transmissions.png) · [Canister, ballast and lock](verification/ui-review/alerts.png) · [Verification](verification/ui-review/transmission-tests.txt)

**HUD and checkpoints** · Historical build `5c5d4d3e` · [Screenshots](verification/ui-review/polish.png) · [Math feedback](verification/ui-review/feedback.png) · [Controls and implementation](#handheld-ui) · [Test summary](verification/ui-review/hud-tests.txt)

**Handheld UI** · Historical build `a6f072c1` · [Screenshots](verification/ui-review/screens.png) · [Test summary](verification/ui-review/tests.txt)

**Milestone 4 · Audio fidelity** · Historical build `aaf118e6` · [Listen to five comparisons](build/audio4/listen.mp4) · [Timing measurements](verification/2026-12-27-m4-timings.csv) · [Room changes](verification/2026-12-27-m4-crossings.csv) · [Test summary](verification/2026-12-27-m4-tests.txt)

**Milestone 3 · Presentation** · Historical build `c66c3f03` · [Paired screens](verification/2026-12-27-m3-screens.png) · [Checklist](#presentation-checklist) · [Test summary](verification/2026-12-27-m3-tests.txt)

**Milestone 2 verified on 2026-12-27** · historical build `57827872` · [Test summary](verification/2026-12-27-m2-tests.txt) · [Dragon Reef 1 comparison](build/voyage/dragon-reef-1.mp4)

| Check | Verified result | Evidence |
| --- | --- | --- |
| Question selection | All 111 regular prompts matched the observed DOS tick, bank and row. They span 68 banks and all four difficulty levels. | [Selections and submitted answers](verification/2026-12-27-m2-selections.csv) |
| Stations | Both stops and the next launch agree in all 30 sectors, including both transitions into the finales. | [Dial and launch states](verification/2026-12-27-m2-stations.csv) |
| Incorrect entries | Nine paired hint and solution screens have matching oxygen counts. A question gets one retry. A wrong station stop sends the calculation directly to the ship. | [Penalty observations](verification/2026-12-27-m2-penalties.csv) |
| Regression | Both campaigns pass in both steering modes. All 32,965 compared swimming frames match. | [Full dives and rescue](verification/2026-12-27-m2-education.csv) and [short comparisons](build/comparison/results.json) |

**Scope of the recorded comparisons.** The reference files use observed selections for recorded signals on the first voyage. The host tests cover all stored rows. The paired tests cover the recorded cases. New games after RC4 use the [seeded selector](src/education.h). The [campaign replay](tests/check_rom.py) reads the seed from each newly created checkpoint, then [computes the controller inputs](tests/varied.py) from the DOS records. The milestone 2 menu comparisons covered outcomes. The presentation checks below add screen placement and timing.

Keep **DOS steering** as the default and preserve **Assisted steering**. Use DOS steering for direct comparisons and run both modes through the campaign tests.

## Milestones

| Priority | Milestone | Status | Completion criteria |
| --- | --- | --- | --- |
| 1 | Full gameplay fidelity | Complete on recorded routes | Compare full dives in both campaigns, covering all 376 rooms. Check backtracking, midpoint rescues, retained cargo, docking and departure. Record any unresolved differences by room and tick. |
| 2 | Educational gameplay | Complete on recorded routes | Inventory and port the remaining DOS problem banks. Verify question selection, difficulty progression, answers, hints, penalties and station locks against recorded sessions. |
| 3 | Presentation | Complete on recorded screens | Compare the title, briefing, instrument panel, calculator, stations and both endings with DOS. Fix artwork, placement and timing discrepancies. Document deliberate changes for the GBA screen and controls. |
| 4 | Audio fidelity | Verified on recorded routes with [known differences](#remaining-audio-differences) | Check music transitions, instrument changes and effect triggers against DOS at room boundaries, stations and endings. Record timing differences and retest muting and resuming. |
| 5 | [Save reliability](#save-reliability) | Verified on host and mGBA | Both campaigns recover the last complete checkpoint. Older saves remain readable. |
| 6 | [Performance and stability](#performance-and-stability) | Verified in mGBA | All 376 rooms measured. Check the longest transfers on the physical GBA. |
| 7 | [Final presentation and RC1](#final-presentation-and-rc1) | Verified on host and mGBA | [RC1 report](verification/2026-12-28-rc1-tests.txt) and local package identify the tested ROM. |
| 7a | [Quick resume and the opening](#quick-resume-and-the-opening) | Verified on host and mGBA | [RC2 report](verification/2026-12-28-rc2-tests.txt) covers six files, compatibility, confirmation, erasing and reusing files, and starting or replaying the opening. |
| 7b | [Title and file selection](#title-and-file-selection) | Verified on host and mGBA | [RC3 report](verification/2026-12-28-rc3-tests.txt) covers the Start prompt, campaign switching, D-pad menu, replay and Settings. |
| 7c | [Hardware readiness and DOS fidelity](#hardware-readiness-and-dos-fidelity) | Verified on host and mGBA | Check room transfers, math input, endurance, recovery animation and sound, plus story and educational text on both voyages. |
| 8 | [Physical GBA validation](#hardware-checklist) | Open · player | Record the exact ROM hash, console and cartridge, then review findings before release. |

## Hardware readiness and DOS fidelity

The [new report](verification/2026-12-28-readiness.md) identifies build `66fd59f0`. It links the [costs by action](verification/2026-12-28-readiness-actions.csv), [costs by room](verification/2026-12-28-readiness-rooms.csv), [29 cue timings](verification/2026-12-28-readiness-timings.csv) and [524 crossings](verification/2026-12-28-readiness-crossings.csv).

- [x] **Room transfers.** The [loader](src/room_art.cpp) stages up to 256 tiles outside the visible room. The map and remaining tiles change during VBlank. All 575 changes and 30 departures matched, with zero VBlank overruns and zero missed swimming frames. The heaviest swimming update now uses 92.98% of a frame. Check that crossing on hardware.
- [x] **Math and menus.** Read the selected diagram directly from ROM, update ballast cells in place and reuse the canvas sprites. The first-dive prompt retires its background before the first room loads. Closing the guide rebuilds the paused HUD. The 49-minute session finished both campaigns and 100 alternating reloads.
- [x] **Expert recovery.** The [last shot](verification/2026-12-28-expert-deck.png) now includes the assembled crew. All nine phrases of the supplied score play across 57.6 seconds. A and Start leave the movie early. Without input the game returns to results after one cycle.
- [x] **Text and diagrams.** All 45 story pages, 30 logs, 111 first-voyage prompts and 1,218 pairs of rendered hints and worked answers passed. Four second-voyage checks exercised the normal selector, full message, retry, hint and accepted answer. Three also reached the worked solution before running out of oxygen.

## Title and file selection

**RC3 · 28 December 2026.** The [file screen](verification/ui-review/start-final.png) combines the single campaign heading from B with the two selectable buttons from A in the [comparison](verification/ui-review/start-files.png). The [title](src/title.cpp) adds a hand-lettered gold Advance wordmark to the original ocean and logo. A centered 74 × 7 white PRESS START prompt sits below it. [Native capture](verification/2026-12-28-rc3-title.png) · [3× view](verification/ui-review/advance-title.png). A or Start opens Files on the last campaign and file. Holding the button never launches a file. A second press plays the highlighted file.

- **Browse.** Up and Down move between the three files and the bottom row. Left and Right change campaigns on a file. B goes back to the title. The game remembers a different campaign or file only once launched.
- **Replay intro and Settings.** Up from File 1 or Down from File 3 reaches these [two buttons](src/file_menu.cpp). Left and Right select one. A or Start opens it. The [screen controller](src/story.cpp) restores the same focus when either closes. Select only acts on an occupied file.
- **Review.** The [mGBA captures](verification/2026-12-28-rc3-files.png) show a resumed checkpoint, empty and completed files, the buttons and the erase flow. The [opening](verification/2026-12-28-rc3-opening.png) shows the new-game path. Tests cover held buttons and separate presses at the title, file picker and opening. The comparison probe waits for the file list to clear and verifies the first visible playfield at simulation tick zero.

## Quick resume and the opening

[RC2](releases/Operation-Neptune-Advance-RC2.zip) introduced three independent files per campaign and the automatic opening. RC3 keeps all six files in place. To resume, press Start at the title, release it and press Start again. The first dive saves Room 1 immediately.

**Erase.** In Files, Select on an occupied row shows the campaign, file number and checkpoint with Cancel highlighted. Right and then A permanently erase just that file. B cancels even when Erase is highlighted. Removing the selected file switches quick resume to the first occupied file in that campaign or to empty File 1. Erasing a file preserves settings and seen tips.

**Opening.** The [story player](src/story.cpp) uses the same six alerts, ship and logo animation and six briefing pages for each new file and for Replay intro. A on the sixth alert now enters the movie. A during the movie opens the briefing. Start skips the remainder. New games continue to the one-time tips question when applicable, then the dive. Replays return to Files. Neither browsing nor replay alone creates a file.

**Verification.** Run `python3 -B tests/check_files.py` from `gba/` with mGBA development files installed. It exercises all six files on disposable SRAM, including switching between a dive and a station, erasing the last file, reusing files, restoring an RC1 backup, holding launch buttons and comparing the two opening paths. The [RC2 file screens](verification/2026-12-28-rc2-files.png) and [RC2 opening](verification/2026-12-28-rc2-opening.png) preserve the previous layout. Timed swimming comparisons begin at a prepared Room 1 checkpoint or the previous station. Full controller runs start with empty campaign records.

**Performance.** The same 75 replays on RC2 produced 190,385 updates. All 162,283 swimming updates met their frame budget. The busiest crossing took 84.48% of a frame. The longest background transfer remained at 131.78% of VBlank. The continuous test ran 177,014 frames and included 100 alternating reloads. The [23 cue measurements](verification/2026-12-28-rc2-timings.csv) and [524 crossings](verification/2026-12-28-rc2-crossings.csv) identify the same ROM. RC1 and its historical evidence remain available below.

## Save reliability

The [previous single-copy build](verification/2026-12-27-storage-tests.txt) could lose progress during a room 7 rescue. [RC1](verification/2026-12-27-saves-tests.txt) added recovery copies. RC2 preserves both File 1 records in place. To try it on an older save, back up the original first. RC1 can only access File 1.

| SRAM bytes | Contents |
| --- | --- |
| 32–36 | Campaign, audio, steering, tip preference and seen tips, shared across all files |
| 37 and 38 | Last selected file for Voyager and Expert. The tags are `A5`, `5A` and `96` in hexadecimal. Unrecognized or erased bytes select File 1. |
| Base + 0–11 and + 16–27 | Voyager and Expert primary records. File bases are 0, 80 and 160. |
| Base + 48–59 and + 64–75 | Corresponding backup records. The last record ends at byte 235. |

- [x] Confirmed erasure invalidates the backup tag before the primary tag, then clears both payloads. Tests interrupt each erase at 28 points and check that an older backup never resurfaces. Other files and preferences must remain byte-identical.
- [x] The [writer](src/save_slots.cpp) protects a valid primary before replacing it, clears the tag at byte 3 of the target, writes the payload and restores the tag last. It refreshes the backup after committing the primary. A valid primary is always current. If it fails validation, the backup takes over.
- [x] [Gameplay](src/main.cpp), the [file list](src/file_menu.cpp) and [first-dive tips](src/player_guide.cpp) share one loader. With neither copy valid, the file shows **New game**. If none of the six files has progress and the tip preference is unset, the player gets the first-dive question. Valid older records load directly. The next save adds redundancy.
- [x] The [host test](tests/saves.cpp) interrupts writes twice in succession, checks both campaigns through every station and finale, and corrupts each bit in either or both copies. The [mGBA test](tests/check_saves.py) reboots from each prefix of the ROM's actual byte writes and compares the file list and the screen after launch.
- [x] Six alternating saves and reloads verify independent cargo, supplies, checkpoints, settings and tips. The player's save hash stayed unchanged.

Run `python3 -B tests/check_rom.py` from `gba/` for the host, recovery and campaign checks. Run `python3 -B tests/check_saves.py` for just the mGBA recovery cases. Physical power loss and flashcart persistence remain for [hardware validation](#hardware-checklist).

## Performance and stability

**Milestone 6 passed on the unchanged ROM `4fc771fc` in mGBA.** The [report](verification/2026-12-28-m6-tests.txt) explains the timer, workload and limits. The [action table](verification/2026-12-28-m6-actions.csv) and [room table](verification/2026-12-28-m6-rooms.csv) identify the replay and video frame for each CPU peak.

- [x] **Frame timing.** The [observer](tests/sync/frame_trace.h) measured 190,383 updates on the 75 baseline replays. None of the 162,283 swimming updates missed a frame. The peak was 84.58% of a frame in Expert Sea Forest 1, crossing from room 9 to room 8. Boot, loads, screen changes, instrument preparation and answer redraws accounted for 1,552 missed frames, at most three in succession.
- [x] **Coverage.** All 376 rooms and 32,965 paired swimming frames passed. The first and following playfields agreed on all 575 room changes. All 30 departures matched independent launches. Sixteen rapid reversals matched DOS. Fifty calculator round trips and fifty solution and diagram round trips retained the expected screens and resource counts.
- [x] **Sea Forest.** Voyager Sea Forest 2 room 11 matched DOS through tick 929 with shots fired at ticks 920 and 922. The Assisted run kept both shots flying for 54 video frames. Neither run lost graphics or sound in the room.
- [x] **Extended play.** A 49-minute session finished both campaigns, including five reserve rescues and eight station or result reloads. It started both second voyages, alternated 100 more reloads and survived a final reset. Repeated loads varied by at most one timer tick per campaign.

**Historical baseline.** The milestone 6 and RC2 measurements found 485 transfers beyond VBlank. The longest took 131.78% of VBlank in Expert Limestone Ridge 2. The [current measurements](verification/2026-12-28-readiness.md#performance-and-stability) include that crossing and supersede those figures for hardware testing.

### Repeat the timing checks

Use the [short and full recordings](#reproduce-and-update) for the same ROM and ELF. Run from `gba/`. The [profile runner](tests/sync/performance.py) checks its captures against the originals. The [stress tests](tests/sync/pressure.py) require the DOSBox probe and create two extra recordings. On later runs with unchanged DOS inputs use `--reuse-dos` on that command.

```sh
python3 -B tests/sync/performance.py -j 4
python3 -B tests/sync/pressure.py
python3 -B tests/sync/endurance.py
python3 -B tests/sync/timing_report.py
```

The [extended playthrough](tests/sync/endurance.py) starts with empty in-memory SRAM. The [report](tests/sync/timing_report.py) checks the evidence and writes `build/perf/rooms.csv` and `build/perf/actions.csv`. Keep the dated reports in `verification/` before replacing local captures.

## Remaining development milestones

### Final presentation and RC1

Milestone 7 is complete for the local candidate. The [dated verification record](verification/2026-12-28-rc1-tests.txt) describes the checks, coverage limits and original DOS references.

- [x] **Native display review.** Inspect the [menus and HUD](verification/2026-12-28-rc1-menus.png), [math and help](verification/2026-12-28-rc1-math.png), [long prompts](verification/2026-12-28-rc1-long.png) and [story](verification/2026-12-28-rc1-story.png) at 100%. Each individual capture is 240 × 160. Retain the [approved controls and layouts](#handheld-ui).
- [x] **Story and sound.** Compare the DOS text, animation timing and audio events. The [scene control test](tests/sync/scene_controls.py) checks A and Start, both campaign records, destination screens and active mixer channels. Run `python3 -B tests/sync/scene_controls.py` from `gba/` with the matching ROM and ELF.
- [x] **Regression.** Rebuild all game source files. Check both campaigns in both steering modes, checkpoint recovery, storage, short and full routes, questions, calculator, guidance, audio, frame timing and extended play. See [reproduction instructions](#reproduce-and-update).
- [x] **Package.** Extract the [local ZIP](releases/Operation-Neptune-Advance-RC1.zip), check the internal SHA-256 manifest, compare the extracted ROM with the tested file and boot it with disposable SRAM. The ZIP contains no personal save, DOS archive or development files.

**Differences and omissions.** The [release notes](releases/RC1/RELEASE.md) separate handheld layout and control changes from omitted PC interfaces and the shorter Expert sequence. The [audio notes](#remaining-audio-differences) explain the [23 cue timings](verification/2026-12-28-rc1-timings.csv) and [524 crossings](verification/2026-12-28-rc1-crossings.csv), including four rescues. Keep DOS steering as the default and retain Assisted. Defer audio adjustments until the player reports what they hear. Revisit compression only if a change requires more space.

### Release decision

| Owner | Remaining work | Evidence required |
| --- | --- | --- |
| Player | [ ] Run [milestone 8](#hardware-checklist) on the physical GBA. | Record the tested hash, hardware, passes, failures and untested items for the new candidate. |
| Maintainer | [ ] Triage findings and repeat affected checks. | Log the campaign, sector, room, controls and symptom. For a changed ROM, issue a new candidate, hash and report. Preserve all earlier candidate records. |
| Player and maintainer | [ ] Review results and decide on final release. | Record retests, outstanding limits, accepted ROM hash and date in the [progress log](#progress-log). Leave the release open if a blocker or required check remains. |

## ROM storage and room music

| Measure | Calculator build | Storage build `32df6051` |
| --- | ---: | ---: |
| Room images, maps and palettes | 13,732,096 bytes | 4,907,620 bytes |
| Additional room music clips | 38 | 186 |
| Early changes of key in 520 recorded crossings | 245 | 0 |
| Space free | 124,136 bytes | 418,200 bytes |

The [room converter](tools/room_art.py) shares tiles and groups of four pixels across the Voyager and Expert rooms in each zone. The [loader](src/room_art.cpp) builds the next background between swimming updates. Two buffers occupy 90,112 bytes of work RAM. The station uploads the next background while the dock is visible. On the Assisted Sea Forest 1 route, the first movement now occurs one frame earlier. The [replay](tests/voyage.txt) moves its first turn and shot forward with it.

The [audio converter](tools/dos_audio.py) retains the existing 38 complete arrangements. The new bank contains 45 full clips and 141 clips that begin partway through a phrase. It preserves the sample rate, pitch, gain and release of each full render. The [profile](tools/bridge_usage.csv) records the earliest playback position and use count for each additional mix heard on the routes. The [playback code](src/reef_audio.h) keeps the phrase's original key across multiple room changes. See the [driver notes](DOS_RESEARCH.md#changes-of-instrumentation) for the fallback on other routes.

The [listening example](build/storage/room-9-before-after.wav) plays four seconds from each build, separated by half a second. In Voyager Dragon Reef 1 at tick 458, the sub enters room 9 while the music still has room 7's key. The old build changes key at the crossing. The second take waits until the next phrase. The [timing report](verification/2026-12-27-storage-timings.csv) records the other measured cues.

### Repeat the checks

From `gba/`, build the ROM and ELF and run the [audio checklist](#audio-checklist). After the mixer captures, run the following commands.

```sh
python3 -B tests/check_storage.py
python3 -B tests/sync/bridge_check.py
python3 -B tests/sync/bridge_profile.py > build/bridge-profile.csv
cmp tools/bridge_usage.csv build/bridge-profile.csv
python3 -B tests/check_rom.py
```

The [storage test](tests/check_storage.py) reads the cartridge at the linked addresses and checks every visible tile and all 396 PCM clips in the working build. The [crossing test](tests/sync/audio_report.py) checks the mix and exact playback offset at every ordinary crossing. The [alternate timing test](tests/sync/bridge_check.py) pauses the game for different lengths of time and toggles music. The [test summary](verification/2026-12-27-storage-tests.txt) gives the scope and limitations.

## Calculator fidelity

- [x] **DOS arithmetic.** The [calculator](src/calculator.cpp) supports mixed numbers, signs, decimal entry and the DOS order of operations. Multiplication and division take precedence. Use Frac to preserve an exact third through multiplication by three. Entering 1 / 3 = first produces a nine-digit decimal. [Research notes](DOS_RESEARCH.md#calculator-behavior) cover rounding and input limits.
- [x] **Memory and editing.** Store replaces the number in memory. Recall reuses it, including after Clear. One Clear removes the entry and two cancel pending operations. Reopening the calculator keeps the same work. A retry, new problem or new lock stage clears the calculator and its memory. The three DOS error messages, calculator tip and Pilot Guide pages come from the [reader builder](tools/readers.py).
- [x] **Handheld controls.** Press Select to open the keypad. Start copies an exact result into the answer fields, including compatible fractions. After returning to the problem, release Start and press it again to submit. B or Select returns without copying. The calculator remains available on ballast and timed locks for reference. The [control guide](README.md#calculator) covers the extra keys.
- [x] **Timing.** Pre-render the 16 large numeric and operator legends in the [keypad background](tools/presentation.py). Drawing them all on each button press cost one frame. The Assisted Voyager script checks 5 + 5, the four-frame Start transfer and an identical screen after rereading the message.
- [x] **Evidence.** The [paired replay](tests/sync/calculator_check.py) compares 342 keys across [29 calculations](verification/ui-review/calculator.csv) and checks memory on the next question. A second replay checks that a wrong answer clears stored memory on retry. The [host test](tests/education.cpp) copies the answers for all 1,139 numeric questions through the keypad. [Verification details](verification/ui-review/calculator-tests.txt) distinguish the live replays from the table checks.

### Repeat the calculator comparison

Run from `gba/` with a matching ROM and ELF. The [comparison setup](README.md#compare-dos-and-gba-gameplay) lists the Linux dependencies. Rebuild the ordinary probe if it predates the calculator keyboard mappings. Use the supplied local English DOS archive.

```sh
python3 -B tests/sync/build_probe.py build/sync/dosbox.tar.gz -j 4
python3 -B tests/sync/calculator_check.py
python3 -B tests/sync/calculator_gallery.py
python3 -B tests/check_education.py
python3 -B tests/check_rom.py
```

The two replays create isolated captures and a CSV in `build/education/calculator/`. On later ROM builds, `calculator_check.py --reuse-dos` verifies the recorded script before comparing the new GBA screens. The [gallery](tests/sync/calculator_gallery.py) requires the matching ROM hash.

## Dynamic math instruments

- [x] **Coverage.** All 1,208 selectable rows in DOS steering have a visual instrument. The 88 previously pictured rows and 1,041 newly covered rows use the original 160 × 144 display. The 79 weight-selection problems use the interactive ballast panel. The ten unselected rows in bank 82 have diagrams too. The separate Assisted exercises and station dials retain their controls.
- [x] **Reading the instrument.** The [short prompts](tools/question_banks.py) keep quantities the player needs, such as speed and duration, while leaving the player to read bar heights, endpoints and shaded areas. L reopens the full transmission. R reviews the hint after a mistake. B switches between the worked steps and the same diagram after the second mistake.
- [x] **Cartridge space.** The [compiler](tools/instruments.py) shares scanlines, pairs of scanlines, palettes and maps. The [renderer](src/monitors.cpp) expands only the tiles needed by the selected question. The new data occupies 264,744 ROM bytes, up from 169,728, and removes a 40,456-byte decompression buffer. Keep the console map and tiles allocated while swapping panels.
- [x] **Verification.** The [mGBA sweep](tests/sync/monitor_check.py) tests the linked cartridge in room 80 with all 1,218 rows. This test controls which record is loaded. The [repeat-voyage tests](tests/sync/repeat.py) independently check the normal selector, input and accepted answers at each difficulty. All 111 first-voyage appearances also pass the recorded comparisons. [Results and scope](verification/ui-review/monitor-tests.txt)

### Regenerate the monitor source

Normal builds use `presentation/instruments.xz` and the supplied DOS archive. To re-extract the source, use the local DOSBox 0.74-3 tarball and the Linux dependencies from the [comparison instructions](README.md#compare-dos-and-gba-gameplay). Run these commands from `gba/` after building the ordinary assets.

```sh
python3 -B tests/sync/build_probe.py --panels build/sync/dosbox.tar.gz -j 4
python3 -B tests/sync/import_panels.py -j 4
make -j6
python3 -B tests/sync/monitor_check.py
```

The [importer](tests/sync/import_panels.py) uses a separate `dosbox-panels` executable to choose a bank and row in isolated guest memory. Keep the independent `dosbox-probe` executable for gameplay comparisons. The import checks the recorded crops and binds the indexed source to the English executable and NEP002 data.

## Handheld UI

The [earlier handheld screens](verification/ui-review/polish.png) use [HUD A](verification/ui-review/hud.png) and [checkpoint B](verification/ui-review/checkpoint.png). They keep the single-campaign layout from [title B](verification/ui-review/title.png), the separate Settings screen and the large answer digits beside the diagram from [math B](verification/ui-review/math.png).

- [x] **Full transmissions, option A.** [The importer](tools/transmissions.py) fills the original DOS question templates from the selected row, wraps at word boundaries and rejects overflow. Each message fits on one screen. A opens the instrument or starts the lock. L reopens the same message and freezes the current inputs and timer. The existing result screen includes the ship’s reply. [Review a recorded example](verification/ui-review/transmissions.png) or inspect [all 111 comparisons](build/voyage/prompts.csv).
- [x] **Text verification.** [The replay check](tests/sync/transmission_check.py) compares the DOS text with the resolved prompts, checks the GBA pixels for every recorded prompt, reply and lock briefing, and compares all 30 flight log bodies with the archive and their rendered pages. Expert entry 2.02 retains the degree sign. [Controller tests](tests/sync/mistakes.py) reopen messages during edits, retries, worked solutions and both dial stages.
- [x] **Hints, option A.** [DOS templates](tools/explanations.py) supply full hints and solutions. The first mistake opens the hint. A returns to the instrument, R rereads the hint and L opens the original message. A second mistake opens the steps. B switches to the diagram when one is available. Zero oxygen still takes priority. A failed DOS lock sends the calculation straight to the ship. [ROM and screen checks](tests/sync/explanation_check.py) cover the compiled tables and selected rendered examples.
- [x] **New player messages, option A.** A fresh cartridge asks once before the first dive. Existing progress in any file skips the question and leaves tips off. [The reader](src/player_guide.cpp) shows each of the seven tips when needed. The choice and acknowledged tips occupy SRAM bytes 35 and 36. Turning tips back on resets the seen flags. R from Pause opens the 21-page Pilot Guide regardless of preference. [The onboarding replay](tests/sync/guidance_check.py) checks both choices, a legacy checkpoint, a reset and the seven triggers.
- [x] **Story continuity.** [The story check](tests/sync/story_check.py) accounts for all 45 packed pages, including all 30 station dispatches. The completion screen shows each dispatch automatically. A opens the station report. An incomplete delivery shows the DOS magnetometer warning and the room grid together. The Voyager closing pages restore the surface ship heading, with A in place of Enter. The rescue and Expert recovery sequences retain their existing staging.
- [x] **Instruments.** The navy strip spans the bottom 16 lines. Eight 32 × 16 sprites leave the full 240 × 144 swimming area visible. [Hud](src/hud.cpp) caches the launch gauges and redraws changed fields. The left field shows the zone and sector during deliveries and the room number in both finales. B MSG temporarily replaces it. The other fields show oxygen bars, reserve tanks, ink pellets and count, and cargo progress. A gold target marks a local pickup. A cyan arrow points to the next exit. DOCK appears when the hold is full.
- [x] **Cargo and Pause.** Select and the incomplete delivery screen show the same 12-room grid. Cyan marks the current room, gold marks missing pieces and red marks the canister. Pause keeps the gauges visible and shows the room even during an alert.
- [x] **Saved checkpoints.** Files reads the selected slot with the same restore logic used on launch. It names the sector and checkpoint room or shows the delivery, rescue or completion state. The campaign test switches slots after a room 7 save, switches back and resets. All three file list captures must match. The title stays identical for saved and empty files.
- [x] **Math feedback.** Answer entry, ballast and station locks show the same oxygen bars as the HUD. The existing ship acknowledgment shows the result and labels it Correct or Ship's answer according to who solved it. Release hidden plant tiles when opening the question so the answer fits in sprite memory. Voyager Sea Forest 1 and 2 exercise this transition at ticks 559 and 930 respectively.

- [x] **Title and Settings.** Start opens Files. Left and Right switch campaigns on a file. The bottom row contains Replay intro and Settings. Down also works from Pause, the briefing and movies. Up and Down select a row. Left and Right change its value. B returns to the calling screen. A and Start also return. Steering, music and effects retain the existing SRAM layout. Select and the shoulders no longer toggle settings.
- [x] **Questions and stations.** Keep the 160 × 144 diagram visible. Highlight the active digit in gold and put the button guide below the diagram. Use the same focus color for ballast and calculator keys. Redraw only the moving numbers during a dial turn and reuse the panel between stops to preserve the click timing.
- [x] **Pause and resume.** Suspend the plant graphics while the menus use the sprite tiles. Restore each plant at the same animation frame. After capturing the current ROM with `tests/sync/voyage.py`, run `python3 -B tests/sync/settings.py -j 3` from `gba/`. The [test](tests/sync/settings.py) checks every regular swimming tick against the oxygen and ink counts, plus oxygen on questions and both lock stops. It checks the cargo marks against the pickup table and opens Pause and Settings in every regular room. The pause screen must return unchanged. All resumed playfield pixels and actor records must match the uninterrupted replays.

## Audio checklist

**ROM SHA-256** `aaf118e63c17e2cc8f032d0057a4110300ffeabf227de486217733859bd21849`

The milestone 4 cartridge was 33,297,860 bytes, leaving 256,572 bytes before the 32 MiB limit. The [listening copy](build/audio4/listen.mp4) has separate DOSBox and mGBA audio tracks. Switch tracks in the player to compare the shot, the Limestone Ridge room change, the first Dragon Reef lock and both endings. The waveforms use individual peak scales. The [23 timing measurements](verification/2026-12-27-m4-timings.csv) use the original emulator sample counters. A positive difference means the GBA event occurred later.

- [x] **Opening.** Convert all three AdLib records from NEP000[19]. The 21 radar pings now follow the target positions. The ship approach repeats effect 42. The ship effect and three logo accents follow the DOS sequence.
- [x] **Room changes in the milestone 4 build.** Check the sample actually playing in mGBA at the [524 recorded transitions](verification/2026-12-27-m4-crossings.csv). Of these, 157 reuse a room mix with the required instrumentation and key, 118 use one of 38 additional mixes, 245 take the destination key early, and four are reserve launches. The first room’s exits have matching mixes in every sector. The converter prioritizes other combinations by the number of directed exits each clip serves per byte.
- [x] **Stations and signals.** Stop swimming music for a question or lock and start a fresh phrase on returning to the dive. Check the ship alert, canister signal, number entry, both successful stops and departure on Voyager Dragon Reef 1. The lock uses the DOS movement, setup, confirmation and text effects. Both answer windows and the two steering modes retain their existing controls.
- [x] **Endings.** Voyager’s score repeats through the flyover and messages. The current [measurements](verification/2026-12-28-readiness-timings.csv) put the surface cue 4.5 ms late and the flyover start 20.8 ms early. All eight changes between the nine Expert phrases are within 16.4 ms of DOS. The [driver notes](DOS_RESEARCH.md#effects-and-movies) identify the voice table and timing sources.
- [x] **Mute, resume and skip.** Check silent output and the exact resumed sample during a paused dive, the opening and both finales. Mute Expert across an instrument change. Toggle effects independently during approach and flyover. Skip each ending and check for lingering mixer voices and audio. Test both settings across reset with in-memory SRAM.
- [x] **Regression.** Both campaigns pass in DOS and Assisted steering. All 32,965 paired swimming frames agree at GBA color depth. The [test summary](verification/2026-12-27-m4-tests.txt) includes the 111 prompts, 60 station stops, 30 launches, incorrect answers, repeated voyages, timing of the three movies and save checks. The player’s save was unchanged.

### Remaining audio differences

| Where | Observed difference | Follow-up |
| --- | --- | --- |
| Room boundaries | All 520 [recorded swimming crossings](verification/2026-12-28-readiness-crossings.csv) hold the phrase key. Other routes can still change key early when a combination is absent or the player arrives before the stored audio begins. | Replay unusual backtracking and pause timings. The [alternate timing test](tests/sync/bridge_check.py) demonstrates the fallback in Dragon Reef 2. |
| Swimming effects | The shot and impact become audible 62.0 and 68.6 ms later than DOS in the paired recordings. Travel time differs by 6.6 ms. The nine added percussion attacks in Expert Limestone Ridge 2 are 18.0–19.0 ms later. | Compare the raw output with hardware before changing the display or audio clock. The timing CSV records driver requests and channel activation. These can precede audible output. |
| Station | The handheld compresses number setup. A press during the last four-click movement cuts it short. The two recorded stops have 14 and 22 playable clicks versus 16 and 24 in DOS. Confirmation comes 253.6 and 267.3 ms earlier from the first playable click. | Keep the verified answer windows. Check the end of the click sequence and confirmation through the GBA speaker. |
| Movies and menus | Music is rendered as mono PCM. The menu uses the opening score. Text can advance early. Expert returns to results after one full music cycle. | Check clarity and clipping through the speaker and headphones. The movie timings refer to the handheld scenes. |

### Reproduce the audio checks

Build the ROM and the [DOSBox probe](README.md#compare-dos-and-gba-gameplay). The commands below run from `gba/`. The first two capture suites supply the cached DOS inputs for the long routes and the shot-free recording. Run them once if those inputs are missing, or recapture after changing the DOS inputs or settings. With unchanged DOS inputs, add `--reuse-dos` to both recording commands and to `audio_cues.py` after its first run.

```sh
python3 -B tests/sync/record.py -j 3
python3 -B tests/sync/compare.py
python3 -B tests/sync/voyage.py -j 3
python3 -B tests/check_audio.py
python3 -B tests/sync/audio_sync.py
python3 -B tests/sync/audio_cues.py --voyages
python3 -B tests/sync/audio_report.py
python3 -B tests/sync/audio_listen.py
```

The [capture script](tests/sync/audio_cues.py) runs six paired cases and four additional mute tests. The `--voyages` option adds mixer traces to the 30 long dives and the rescue replay using the existing DOS inputs. The [report](tests/sync/audio_report.py) checks that each capture belongs to the current cartridge. The local traces, timing CSV, crossing CSV and listening copy are under `build/audio4/`. Keep dated CSVs and test summaries under `verification/`. The listening copy requires FFmpeg with libx264 and fontconfig.

## Hardware checklist

**Milestone 8 is open.** The [RC5 worksheet](verification/RC5-hardware.md) covers cold boot, file selection, erasing test files, old saves, tips, steering, HUD and math readability, calculator controls, station locks, audio, opening and endings. The priority locations below come from RC4 timing measurements. Record results against the RC5 hash and leave untested items visible.

| Priority location | Why it matters | What to watch |
| --- | --- | --- |
| Voyager Limestone Ridge 1, room 8 right to 9 | Highest transfer across the 75 replays, 88.62% of VBlank | Flashing or incomplete tiles along the top edge |
| Expert Limestone Ridge 2, room 1 down to 2 and back | Previous peak of 131.78% now reaches 88.46% of VBlank | Top-edge flash on entry and reversal |
| Voyager Sea Forest 1, room 2 down to 5 | Highest swimming CPU cost, 92.98% of a frame | Stutter, missing sprites or a break in the score |
| Voyager Sea Forest 2, room 11 | Previous sprite allocation failure near tick 922 | Fire both shots during a patrol and watch for missing sprites or effects |

Back up the save before testing. Follow the cartridge's normal shutdown procedure and power-cycle after saves finish. Compare separate Voyager and Expert checkpoints. Attach findings to the exact ROM tested and follow the [release decision](#release-decision).

## Presentation checklist

**ROM SHA-256** `c66c3f03921ff427207cb42a202ba4c38ca70f344c48eff6812f570ca2e2a4ed`

- [x] **Title and briefing.** The [comparison sheet](verification/2026-12-27-m3-screens.png) pairs ten DOS and mGBA views. The menu uses the original logo over the ocean. New games and Replay intro start the six alerts. The red trail follows 21 observed points. The alert changes use the recorded DOS intervals. A or the last alert timeout starts the ship and title animation. During the movie A advances to the briefing. Start skips the remaining sequence.
- [x] **Instruments and calculator.** Preserve the entire 240 × 144 swimming area. The lower 16 lines show sector, room, oxygen, reserves, purple ink pellets, shot count and cargo guidance. Each field uses two 32 × 16 sprites so the hidden pixels of a 64 × 32 sprite consume no tile space. This fixed a sprite allocation failure in Voyager Sea Forest 2 at tick 922. The calculator uses beveled keys, yellow legends, D-pad focus and a separate transfer command. The calculator test enters 5 + 5, copies the result and submits it.
- [x] **Question screens.** [All 111 recorded prompts](verification/2026-12-27-m3-instruments.csv) were checked against their bank and row. For 100 appearances, the complete left 160 × 144 instrument matches its converted asset at GBA color depth. These include graphs, rulers, search grids and sequence cards. For 11 ballast appearances, the test samples button backgrounds and the controller tests check selection and totals. [View 16 examples](verification/2026-12-27-m3-examples.png) or [browse the paired screens](build/voyage/prompts.csv).
- [x] **Stations.** Both stops in all 30 deliveries use a circular lock. The test checks the title, arrow and inner ring against the family from the DOS station record. The educational replay separately checks the selected outer values and the next launch. All 12 dial families use terms read from the supplied executable.
- [x] **Endings.** Voyager surfaces, flies over the reef and receives three messages. Expert follows the cable from the seabed to the ship. The [frame comparison](tests/sync/presentation_check.py) uses the original 25 Hz samples and the actual mGBA video rate. It checks 2,252 opening, 621 Voyager and 3,440 Expert display intervals in the working build. The first interval of each is a blank transfer. The next interval must show the correct first picture. The comparison covers the upper 240 × 117 of the ship introduction, excluding the PC key legend, and all 240 × 144 pixels of both ending viewports.
- [x] **Regression.** [Test results](verification/2026-12-27-m3-tests.txt) include both steering modes, the full and short replays, education, error paths, audio and saves. The Assisted recordings allow one more frame on the first Voyager descent and after Expert room 9, press A inside the first station’s dwell windows, and wait for the longer endings. Their expected saves are unchanged.

### Handheld differences

The DOS game uses a 320 × 200 screen. The cartridge opens on the logo and a Start prompt. Start opens the last campaign’s file list. The PC sign-in and menu bar are omitted. Radar messages sit below the map, and the briefing divides each paragraph into two readable pages. The title and briefing use scaled art. The end scenes use the central 240 pixels of the DOS playfield. Expert shows the crew on deck and returns to the completion panel after a full cycle of the score. Start skips the movie. A advances to the next screen.

Question diagrams use 15 opaque colors plus transparency to share background memory with the room. The right column holds the question and answer digits. The bottom strip shows the controls. Repeat draws now use the [same instrument layout](#dynamic-math-instruments) as the first voyage. Ballast selections remain interactive. Select expands the DOS calculator into a full-screen keypad and pauses the wheel. The dial advances one slot per stop. Its center shows the stage, and long expressions use the lower strip. The GBA keeps one answer cursor. The [calculator](#calculator-fidelity) has separate keys for decimals, fractions, sign and memory.

### Reproduce the presentation checks

The [asset importer](tests/sync/import_scenes.py) reads local DOS captures. Ordinary builds use the saved inputs under `presentation/`. To regenerate them, build the DOSBox probe with the current hooks, run the educational capture steps below, then run the following commands from `gba/`. The capture program extracts the supplied DOS files to separate drives under `build/presentation/`. Rebuild after importing, then rerun the educational checks on that ROM before producing the screen report.

```sh
python3 -B tests/sync/scenes.py
python3 -B tests/sync/import_scenes.py
make -j6
python3 -B tests/check_rom.py
python3 -B tests/sync/voyage.py --reuse-dos -j 3
python3 -B tests/sync/education_report.py
python3 -B tests/sync/prompts.py
python3 -B tests/sync/transmission_check.py
python3 -B tests/sync/presentation_check.py
python3 -B tests/sync/screen_report.py
```

The screen report writes `screens.png`, `examples.png` and `instruments.csv` to `build/presentation/`. Preserve earlier dated reports when copying a new result to `verification/`.

## Dragon Reef 1 checklist

- [x] Establish the short paired reference. The `v00` run covers rooms 1–3, two pickups and 101 paired frames.
- [x] Identify the full GBA route. The first sector line in [dos_voyager.txt](tests/dos_voyager.txt) now contains 694 swimming inputs, two `?` ship messages and one `!` for the canister. [dos_controls.py](tests/dos_controls.py) supplies the answer and lock inputs.
- [x] Add a separate [full-sector scenario](tests/sync/voyage.py). The [short reference](tests/sync/dives.txt) and the full route diverge at input 9. Both start at launch. Keep `v00` in the short suite.
- [x] Extend the [DOSBox probe](tests/sync/dos_probe.cpp) and [mGBA probe](tests/sync/gba_probe.c) to record prompts, station screens and [menu inputs](tests/sync/dialogs/v00.txt) separately from swimming.
- [x] Compare every swimming tick through room 12. Check the playfield, movement, patrols, shots, supplies and all ten cargo bits, including the canister in room 10. Log the first mismatch with the input, room, tick and both frames.
- [x] Compare the canister question, answer, two lock results, delivery and launch into S2. Check game state and outcomes where the handheld interface differs. Add a separate rescue and reload test around the room 7 checkpoint.
- [x] Reproduce the run from clean temporary saves. Link the results and video, update the room counts below and record the next sector in the progress log.

### Dragon Reef 1 evidence

| Replay | What matched | Where to check |
| --- | --- | --- |
| Voyager S1 | 695 swimming frames from launch through room 12. All ten cargo bits set on arrival. | [Per-tick positions and supplies](build/voyage/timeline.csv) |
| Questions | Travel time 5 at tick 418, canister code 9 at 506, log 104 and 76 unsearched squares at 618. | [DOS inputs](tests/sync/dialogs/v00.txt) and [GBA outcomes](build/voyage/v00/gba.events) |
| Delivery | Arrival at tick 694. Both locks accept 150 and 200. S2 starts at (64, 98) with four oxygen bars, 21 ink pellets and empty cargo. | [DOS departure](build/voyage/v00/departure.log) and [side-by-side replay](build/voyage/dragon-reef-1.mp4) |
| Rescue | 491 paired frames. At tick 474 both relaunch in room 7 at (50, 30) with six items, 19 pellets and full oxygen. The GBA also survives a reset at zero oxygen and spends one of two reserves. | [Reset and relaunch](build/voyage/rescue/gba.events) |

Menu screens are compared by outcome. Only the 240 × 144 swimming area is compared pixel by pixel. DOS relaunches directly in the rescue test. The extra reset is on the GBA.

## Gameplay coverage

**All 376 rooms appear in paired DOSBox and mGBA recordings.** Every measured swimming frame on these routes matches at GBA color depth. The [milestone 1 route table](verification/2026-12-27-routes.csv) retains the counts, event ticks and ROM hash outside the build directory. Each room counts once per campaign and sector, even after a return or rescue.

| Area | Original short replays | Voyager coverage | Expert coverage |
| --- | ---: | ---: | ---: |
| Dragon Reef | 11 | 36 / 36 | 36 / 36 |
| Fossil Trench | 12 | 36 / 36 | 36 / 36 |
| Limestone Ridge | 16 | 36 / 36 | 36 / 36 |
| Sea Forest | 12 | 36 / 36 | 36 / 36 |
| Hammerhead | 11 | 36 / 36 | 36 / 36 |
| Final missions | 16 | 5 / 5 | 11 / 11 |
| **Total** | **78** | **185 / 185** | **191 / 191** |

- The [30 full dives and separate rescue](build/voyage/results.json) match across **28,592 paired frames** and **579,119 patrol states**. Of 524 room changes, 188 return to a previously visited room. The 30 dives collect all 275 items. Six rescues include both starting dock and midpoint restarts.
- The [44 short replays](build/comparison/results.json) add 4,373 paired frames and 87,549 patrol states. They cover the 16 finale rooms and overlap the regular dives. The two suites compare the 240 × 144 playfield and exclude the instrument strip.
- The [controller and audio tests](verification/2026-12-27-m3-tests.txt) pass for the presentation build. Both campaigns finish under both steering modes. The GBA tests cover all 30 deliveries, 60 lock stages, resets and both endings. The audio tests cover 376 room assignments, 152 mixes, 48 effects, two ending cues and live muting.
- Each paired dive starts separately. The station recordings continue through the next launch. The [audio checklist](#audio-checklist) covers the recorded transitions. Physical hardware and unrecorded play remain separate checks.

**Milestone 2 ROM SHA-256** `57827872074140029ae9b2310dc2a97a48caffb597fc8f568615a666bec2e855`

## Educational gameplay checklist

- [x] Preserve the [original comparison](verification/2026-12-27-prompts.csv) for the 81 ship prompts and 30 canisters. Its review statuses describe the milestone 1 ROM.
- [x] Match Dragon Reef 2 on Voyager. The [DOS input script](tests/sync/dialogs/v01.txt) and [controller inputs](tests/dos_controls.py) reach the station at tick 748.

| Room | Tick | Calculation now accepted on GBA |
| --- | ---: | --- |
| 3 | 172 | Read a **500 ppm** decrease from the toxicity graph. |
| 8 | 478 | Continue 2, 10, 50, 250 with **1,250**. |
| 11 | 686 | Read **4 kJ** for one hour at 15 mph. |

- [x] Review the other 105 prompts. Record the expected tick, signal, answer and ballast panel in [education.csv](tests/education.csv). Replay all 30 dives and the separate rescue in mGBA against the saved DOS runs. All 111 regular prompts accepted the scripted answers. The rescue repeats the first ship question.
- [x] Decode the DOS difficulty table, topic choices and station dials. [The extractor](tools/education.py) checks 58 pairs of equations across 12 dial families using exact arithmetic.
- [x] Verify all [30 station recordings](tests/sync/stations.py). Each selected 47-byte row matched the DOS archive. The two accepted positions, launch sector, hull position, oxygen, ink and cargo agree with mGBA. The original S1 paired departure still passes.
- [x] Compare Voyager S2 at tick 172 with [two retry paths](tests/sync/mistakes.py). Starting with three oxygen bars, entering 100 leaves two and clears the entry. Correcting to 500 preserves both bars. Entering 200 instead leaves one and reveals the subtraction. The GBA accepts assistance without a further penalty.
- [x] [Compare penalties and help](tests/sync/feedback_report.py) for toxicity, distance, a canister, ballast and a station. Oxygen agrees on nine paired screens. DOS sends a wrong lock stop directly to ship assistance. The [controller tests](tests/sync/mistakes.py) also cover missing the correct position twice, calculator pause and copying, an alternate ballast selection, equivalent fractions, a wrong sign, depletion and checkpoint recovery.
- [x] Inventory [103 populated DOS banks](verification/2026-12-27-banks.csv) containing 1,276 rows, including 58 station pairs. Bank 82 has ten stored rows and no signal in the extracted selector. Keep that distinction when counting coverage.
- [x] Decode 1,218 non-station rows and connect the [selector](src/education.h) to the 62 DOS signal records. The host sweep reaches all 1,208 selectable questions and 116 lock stages. It checks all four difficulty levels over 88 voyage indices. The GBA uses a stable seed for unrecorded draws because the save has no DOS timer state. All selectable rows now have [visual instruments](#dynamic-math-instruments).
- [x] [Replay four second-voyage questions](tests/sync/repeat.py) from dock saves in mGBA. One test at each difficulty checks the selected bank, row and answer. The cases cover refrigeration, time, sonar and temperature conversion.
- [x] Run the full campaign and audio tests on `785db220`. Both steering modes pass both endings, saves, reloads and all 60 GBA lock stages. The Assisted Expert L2 replay needed one additional frame of Right after entering room 91. The expected docking save remains unchanged.
- [x] Repeat the [44 short comparisons](build/education/short/results.json) on the educational build. All 4,373 playfields and 87,549 patrol states agree.
- [x] Rerun the host tests, both full campaigns, audio, 44 short comparisons, 30 paired dives, rescue, four repeat-voyage checks and 12 controller scenarios on `57827872`.

### Educational verification

Run the [build](README.md#build) first. From `gba/`, use these commands with the supplied DOS archive in the parent directory. The bank inventory includes all stored DOS rows. The selector tests report how many can appear in play.

```sh
python3 -B tools/education.py --inventory build/banks.csv
python3 -B tests/check_education.py
python3 -B tests/check_rom.py
python3 -B tests/check_audio.py
python3 -B tests/sync/mistakes.py
python3 -B tests/sync/monitor_check.py
python3 -B tests/sync/explanation_check.py
python3 -B tests/sync/guidance_check.py
python3 -B tests/sync/repeat.py
```

For fresh DOS evidence, build the probe as described in the [capture instructions](README.md#compare-dos-and-gba-gameplay). The following commands start separate DOS games in temporary drives and compare results with in-memory mGBA saves. Allow extra time for full keyboard replays. A single run such as `v01` can be passed to `stations.py` to investigate one station.

```sh
python3 -B tests/sync/stations.py -j 3
python3 -B tests/sync/selection.py
cmp build/stations/first_voyage.csv tools/first_voyage.csv
cmp build/stations/station_slots.csv tests/station_slots.csv
python3 -B tests/sync/feedback.py
python3 -B tests/sync/feedback_report.py
python3 -B tests/sync/voyage.py -j 2
python3 -B tests/sync/education_report.py
python3 -B tests/sync/prompts.py
python3 -B tests/sync/transmission_check.py
python3 -B tests/sync/story_check.py
```

For a station, inspect `build/stations/<run>/lessons.log` for both accepted stages and the last row of `dos.log` for the next launch. The selector capture verifies the 47 bytes read by DOS against the original bank before writing the row index. The [earlier station tracker](verification/2026-12-27-stations.csv) records four dial mismatches on `785db220`. All four passed on `dd6e09dd`.

The educational report writes `education.csv`, `selections.csv` and `stations.csv` under `build/voyage/`. The retry report writes `build/feedback/penalties.csv` and nine paired screens. Copy reviewed summaries into `verification/` with a date and keep the ROM hash.

## Reproduce and update

Follow the [build and test instructions](README.md#build) and [capture procedure](README.md#compare-dos-and-gba-gameplay) from the workspace root. Rebuild the probe after hook changes and recapture both systems after input changes. Use temporary DOS drives and in-memory SRAM to preserve the player's save.

Run the [short suite](README.md#compare-dos-and-gba-gameplay) and [full dives](README.md#full-dives-and-checkpoint-replay) against the same ROM. A mismatch records the run, room, input, tick and first pair of differing frames. The [short video with audio](build/comparison/comparison.mp4), [long timeline](build/voyage/timeline.csv) and prompt screenshots are local outputs. New captures replace them. Keep dated summaries under `verification/` before cleaning the build directory. The question checklist uses the [DOS probe’s key codes](tests/sync/dos_probe.cpp). For example, `e` means Enter, and `H` selects fractions. The raw keys can include navigation or corrections.

## Progress log

After each verified change, update the checklist, milestone status and coverage. Add a dated row with the build, evidence, any blocker and the next action.

| Date | Build | Verified progress | Next action |
| --- | --- | --- | --- |
| 2026-12-27 | `54e621b4` | Both campaigns pass in mGBA. [44 paired replays](DOS_RESEARCH.md#synchronized-gameplay) cover 78 of 376 rooms, including every finale room. | Add the complete S1 scenario and support paused interactions in both probes. |
| 2026-12-27 | `0f83b4c6` | Both steering modes passed both mGBA campaigns. All 695 S1 states agreed on movement, cargo, supplies, ink and patrols. The first visual difference appeared at tick 647 in room 12. | Correct the station artwork, check the room 7 rescue and repeat the paired capture. |
| 2026-12-27 | `c6db0733` | All 4,373 short comparisons and both campaign tests pass. The corrected S1 station, S2 departure and room 7 rescue agree with DOS. Longer runs found a frond mismatch in Voyager W3 room 2 at ticks 84–90 and Expert W2 room 11 at tick 625. | Check the prior hull redraw and complete the paired room inventory. |
| 2026-12-27 | `67d6dbd9` | [Full dives and rescues](DOS_RESEARCH.md#full-dives-and-rescues) cover the remaining 298 rooms. Both rescue paths, station scenery, foliage and the shot after the Limestone Ridge 3 log now match. No swimming differences remain on the recorded routes. | Start with the three Dragon Reef 2 problems above. |
| 2026-12-27 | `86d89972` | Initial educational replay passed 111 regular prompts and one repeated rescue prompt. All 28,592 swimming frames still agree. | Verify remaining station outcomes, mistakes and alternate question selection. |
| 2026-12-27 | `785db220` | The cartridge clears the first incorrect toxicity entry. Both retry tests pass. The power problem in Expert F2 now states the hourly rate. All 28,592 paired frames and the audio suite pass. | Correct the four known station mismatches and verify the remaining 25 pairs. |
| 2026-12-27 | `dd6e09dd` | [14 station replays](verification/2026-12-27-lock-replay.csv) pass 12,084 swimming frames, 50 answers, 28 dial stages and all 14 departures. The GBA tests also exercise two ballast combinations, equivalent fractions, calculator copying, lock help and a rescue after an incorrect signed answer. | Finish the remaining station and retry comparisons. |
| 2026-12-27 | `57827872` | All 111 prompt selections, 60 dial stops and 30 departures agree. [Penalty checks](verification/2026-12-27-m2-penalties.csv) cover four question types and a lock. The [regression suite](verification/2026-12-27-m2-tests.txt) passes. | Start milestone 3 with the condensed educational diagrams. |
| 2026-12-27 | `c66c3f03` | [Presentation](#presentation-checklist) covers the title, radar, briefing, instruments, calculator, 111 prompts, 60 dial stops and both endings. | Measure room, station and ending audio transitions. |
| 2026-12-27 | `aaf118e6` | [Audio](#audio-checklist) verified on 524 transitions, the first lock pair and both endings. Music and effects resume independently. Both campaigns pass in both steering modes. The [crossing log](verification/2026-12-27-m4-crossings.csv) records 245 early key changes. | Run the [physical GBA checks](#hardware-checklist) and record the hardware, ROM hash and power-cycle results. |
| 2026-12-27 | `a6f072c1` | [Handheld UI](#handheld-ui) adds the single-campaign title, a dedicated Settings screen and larger answer digits beside diagrams. Both campaigns pass in both steering modes. | Check menu legibility, audio and saved settings on [physical hardware](#hardware-checklist). |
| 2026-12-27 | `5c5d4d3e` | The [HUD and checkpoint update](verification/ui-review/polish.png) adds labeled gauges, a 12-room cargo grid, saved title details and worked ship answers. [Tests](verification/ui-review/hud-tests.txt) passed both campaigns in both modes, 28,101 HUD frames, 171 math screens and menu returns in 360 rooms. | Verify the low-supply colors, checkpoint text and Sea Forest question transitions on [physical hardware](#hardware-checklist). |
| 2026-12-27 | `55cdc092` | [Full DOS transmissions](verification/ui-review/transmissions.png) before each instrument, L to reread and the original ship replies. [Verification](verification/ui-review/transmission-tests.txt) covers the recorded text and 30 flight logs. | Check text legibility and the shoulder button on [physical hardware](#hardware-checklist). |
| 2026-12-27 | `a9101464` | [Full hints and worked steps](verification/ui-review/learning.png), [seven first-use tips and automatic station dispatches](verification/ui-review/story.png). [Checks](verification/ui-review/fidelity-tests.txt) cover all compiled guide entries and the recorded campaign routes. | Verify text size, shoulder controls and saved tips on [hardware](#hardware-checklist). |
| 2026-12-27 | `6577934a` | [Dynamic instruments](verification/ui-review/monitors.png) cover all DOS question rows. The [sweep](verification/ui-review/monitor-tests.txt) checks entry, calculator return, retry and solution views in the largest room. | Review calculator behavior, then check display legibility on hardware when ready. |
| 2026-12-27 | `2e20bfa1` | [Calculator fidelity](#calculator-fidelity) covers decimal and mixed-number entry, operator precedence, memory, editing, warnings and exact transfers. The [paired replay](verification/ui-review/calculator-dos.png) checks 342 keys. | Prepare the [hardware test build](#hardware-checklist) and flag the outstanding audio differences. |
| 2026-12-27 | `32df6051` | [Storage and music](#rom-storage-and-room-music) leaves 418,200 bytes free and resolves 245 early key changes on the recorded routes. | Check launches, crossings, audio continuity and saves on [hardware](#hardware-checklist). |
| 2026-12-27 | `32df6051` | [Remaining milestones](#remaining-development-milestones) documented against the current ROM. Development and hardware checks remain open. | Reproduce an interrupted campaign save in disposable SRAM. |
| 2026-12-27 | `4fc771fc` | [Save recovery](verification/2026-12-27-saves-tests.txt) protects both campaigns and retains legacy saves. Both steering modes and the paired routes pass. Hardware testing is pending RC1. | Profile [Voyager Sea Forest 2](#performance-and-stability) at tick 922, then extend timing checks to all rooms. |
| 2026-12-28 | `4fc771fc` | [Performance and stability](verification/2026-12-28-m6-tests.txt) verified in mGBA. No swimming frames missed in 376 rooms. The 49-minute test showed no drift. Long transfers await hardware review. | Start the [native-resolution presentation review](#final-presentation-and-rc1), then build and verify RC1. |
| 2026-12-28 | `4fc771fc` · RC1 | [Presentation and software checks](verification/2026-12-28-rc1-tests.txt) passed on the rebuilt ROM. [Package](releases/Operation-Neptune-Advance-RC1.zip) verified after extraction. | Player runs the [physical GBA worksheet](releases/RC3/HARDWARE.md). Review findings before release. |
| 2026-12-28 | `bdb10306` · RC2 | [Quick resume and the opening](#quick-resume-and-the-opening) added. [Verification](verification/2026-12-28-rc2-tests.txt) and [local package](releases/Operation-Neptune-Advance-RC2.zip) cover the new ROM. RC1 remains archived. | Run the [RC2 hardware worksheet](releases/RC3/HARDWARE.md) on a physical GBA. |
| 2026-12-28 | `0821fd2d` · RC3 | [Title and file selection](#title-and-file-selection) verified. [Package](releases/Operation-Neptune-Advance-RC3.zip) contains the tested ROM, checksums and hardware worksheet. The RC2 save layout is unchanged. | Run the [RC3 hardware checks](releases/RC3/HARDWARE.md) on a physical GBA. |
| 2026-12-28 | `66fd59f0` | [Hardware readiness and DOS fidelity](verification/2026-12-28-readiness.md) completed in software. The full Expert recovery, all rendered guides and transfer timings are covered. | Prepare the hardware test material and the next candidate. |
| 2026-12-28 | `66fd59f0` · RC4 | [Release candidate 4](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.4) uses the verified ROM under its new filename, `OperationNeptuneAdvance.gba`. | Record results on the [RC4 hardware checklist](verification/RC4-hardware.md). |
| 2026-12-29 | `c7988295` · RC5 | [Release candidate 5](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.5) adds zone names, simpler prompts, revised math controls and question variety. [Software results](verification/2026-12-29-rc5.md) | Use the [RC5 hardware checklist](verification/RC5-hardware.md). |

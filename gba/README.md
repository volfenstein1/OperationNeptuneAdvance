# Operation Neptune Advance

**Release candidate 5** · [GitHub release](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.5) · [Software verification](verification/2026-12-29-rc5.md) · [Hardware checklist](verification/RC5-hardware.md)

This guide covers **RC5**. If you’re upgrading from RC4, **Start** now submits answers and **A** changes signs or toggles weights. The ROM and save filenames are unchanged. Physical GBA testing is still pending. The comparison scripts below generate recordings locally.

Extract the release ZIP and open `OperationNeptuneAdvance.gba` in a GBA emulator or copy it to a flashcart. The cartridge includes both DOS campaigns. If you played an earlier build, [copy your save](#saves-and-rescue) before launching the new ROM.

[Screenshot gallery](../README.md#how-the-port-works) · [Build your own version](../docs/build.md) · [Project handoff](HANDOFF.md)

| Campaign | Rooms | Cargo | Flight logs | Final mission |
| --- | ---: | ---: | ---: | --- |
| Voyager | 185 | 142 | 15 | Recover Substance X and return to room 3 |
| Expert | 191 | 133 | 15 | Cross the shark chambers and reach the Alien Artifact |

## Play

Press **Start** on the [title](../docs/screenshots/title.png) to open [Files](../docs/screenshots/files.png). The last campaign and file you played are already highlighted. Release Start and press it again to resume. **A** also works on both screens.

- On a file, use **Left / Right** to switch between Voyager and Expert. Each campaign remembers its own selection.
- Use **Up / Down** to choose one of three files. **A** or **Start** loads that checkpoint or starts a new game in an empty file. **B** goes back to the title without changing your selection.
- Press **Up** from File 1 or **Down** from File 3 to reach **Replay intro** and **Settings**. Choose with **Left / Right** and open with **A** or **Start**. Both return to the same button.

To **erase a file**, highlight it in [Files](../docs/screenshots/files.png) and press **Select**. Check the campaign, file number and checkpoint. The confirmation starts on **Cancel**. Press **Right**, then **A** to erase both copies permanently. **B** cancels. Erasing the active file makes the first remaining save in that campaign the default choice, or File 1 if all are empty.

Every empty file starts with the [opening](../docs/screenshots/opening.png). The radar alerts advance automatically. Tap **A** to advance one alert at a time or start the movie from the last alert. During the movie, **A** goes to the six-page briefing. **Start** skips the rest of the opening. Choosing **Replay intro** from Files plays the same sequence and returns to Files without starting a game.

A small gold **▶** on a briefing, [ship message](../docs/screenshots/ship-message.png) or flight log means the game is waiting for **A**. When you have several logs, the cyan arrows beside the log number mean you can browse with **Left / Right**. At a station, **A Begin** starts the timed dial and **A Resume lock** continues where you left off.

On a fresh cartridge, choose **Yes** or **No** with Left or Right and press **A** after the opening. The game remembers the choice across all six files. Existing progress skips the question. [New player tips](../docs/screenshots/tip.png) explain steering, oxygen and Zoom, canisters, entering answers, the calculator, incoming messages and fractions as you encounter them.

Choose **Settings** in Files or press **Down** on the pause screen. Use **Up / Down** to choose Steering, Music, Sound effects or New player tips. Use **Left / Right** to change the value. Changes save immediately for both campaigns. Press **B** to go back. You can also open Settings with Down during the briefing, opening and endings.

**DOS steering** is the default. It uses the original acceleration, drag and turning poses. Release early to coast or press the opposite direction to brake. **Assisted steering** keeps the earlier handheld controls and ignores currents. Changing modes stops the sub.

**Tap A** to fire. In DOS steering, the barrel follows the sub’s pitch. You can have two shots in the water at once. A shot fired while the bow points toward you bursts in place and costs one ink. Wait for the sub to turn past this pose to shoot across the room. Assisted steering keeps horizontal aim.

**Start** while swimming pauses the dive. Press **R** here to open the Pilot Guide. Browse its 21 pages with Left and Right and press **B** to close it. The guide is always available, including when tips are off. Turning tips back on resets which ones you have seen.

On the pause screen, check the room number and the direction and strength of the current. A larger number means a stronger push. Press **A** or **Start** to resume, or **B** to return to the title. Returning to the title keeps your last autosave. You can also press **Select** at a station or on the rescue screen to return to the title.

Music and sound effects can be muted independently in Settings. The music clock keeps running when muted. A room change preserves the beat. Ship questions and station locks stop the swimming score.

Collect every capsule piece and the red canister. Face right and enter the lower door on the right of room 12 to deliver your cargo. If pieces are missing, the ship reports how many objects its magnetometer detects. Check the room marks on the map, press A and backtrack. Each zone has three sectors numbered 1–3.

After the second lock, the completion screen displays the surface ship’s full dispatch. Press **A** for the station report, **B** for the flight log, **Select** for the title or **Start** to launch the next dive.

### Reading the HUD

The navy strip stays visible when paused. From left to right it shows the following information.

| Indicator | Meaning |
| --- | --- |
| **REEF 1** | The short zone name and sector number match the [route guide](#voyager-route-guide). Press **Start** for the full name and room number. In either final mission, this field shows the current room, such as **ROOM 11**. |
| **B MSG** | An incoming question temporarily replaces the location. Press **B** to read it early. |
| **O₂** | Four bars show active oxygen. Two bars turn amber and the last turns coral. The cylinder shows how many reserve tanks you have. |
| **INK** | Each purple mark is one shot. The count turns coral at three shots or fewer. |
| **Cargo** | The fraction shows how much is aboard. A gold target means there is cargo in this room. A cyan arrow points toward the nearest missing piece. Once the hold is full, follow **DOCK** to the station. |

The arrow counts room crossings. You may still need to find a way around a wall or current. Press **Select** for the 12-room cargo list and your checkpoint. The cyan outline marks your room. Each gold mark is a missing piece and the red mark is the canister.

### Controls

| Control | Action |
| --- | --- |
| D-pad | Swim. Release early to coast. |
| A | Fire ink, confirm a choice, change a sign, toggle a weight, stop the lock dial or open a station report. |
| L shoulder | Reopen the original message from an answer, hint, solution or station dial. Return with A or L. |
| R shoulder | Reopen an unlocked hint. From Pause, open the Pilot Guide. |
| Select | Check cargo and the current checkpoint. During a math problem or lock, open the calculator. |
| B | Read a blinking ship message early. From the cargo list or station, read recovered logs. |
| Left / Right | Select an answer digit or browse logs in numerical order. |
| Up / Down | Edit the selected digit. |
| Start | Pause while swimming. Submit an answer, copy a calculator result or stop the lock dial. Continue from a station, retry after rescue or begin a new voyage after the finale. |

### Voyager route guide

The numbers in the directions are rooms. Press **Select** to see your current room outlined in cyan. RC4 used the zone codes **S**, **F**, **L**, **W** and **H** in the same order as the five zones below.

| Sector | Cargo | Route and landmarks |
| --- | ---: | --- |
| REEF 1 · Dragon Reef | 10 | Right to 4, down to 7, right to 10, up to 11, right to 12. Search both sides of 10. |
| REEF 2 | 11 | Down to 4, right to 6, up to 10, right to 11, up to 12. Rooms 2 and 11 have two pickups each. |
| REEF 3 | 8 | Right to 3, down to 6, right to 8, up to 9, right to 10, up to 11, right to 12. Try both shafts in 6. |
| TRENCH 1 · Fossil Trench | 11 | Descend to 4, go right to 5 and down to 8. Visit 9 on the right and double back through 8 to 10. Descend to 12 and collect the last piece before docking. |
| TRENCH 2 | 10 | Descend to 3, turn left to 4 and down to 7. Go left and descend through 8 and 9. Collect both pieces in 10. Return to 7 and head right. |
| TRENCH 3 | 10 | From 2 go down to 4, left to 3, down to 5 and right to 6. Descend to 9 and search both branches to 10 and 11. Return to 8 and turn right. |
| RIDGE 1 · Limestone Ridge | 7 | Go right to 4, up to 5, right to 7 and down to 8. Visit 9 before dropping to the canister in 10. |
| RIDGE 2 | 10 | Go up from 5 to 6 and right through 7. Search both sides of 8 and descend to 9. Return to 7 for the descent to 12. |
| RIDGE 3 | 9 | Follow 2 down to 4, go right to 6 and up to 7. From 9 visit 11 below before ascending to the station. |
| FOREST 1 · Sea Forest | 9 | Take the upper branch from 2 to 4, then return to 2 and descend. Visit 10 before turning down from 9 to 11. |
| FOREST 2 | 11 | From 4, visit 5 and both pieces in 6. Return to 4 and go right through 7. Check the upper and right exits from 8 before descending. |
| FOREST 3 | 9 | Ascend from 2 to 7, then take the left branch down to 5. Return to 7. Visit 9 above 8 and 11 below 10. |
| HAMMER 1 · Hammerhead | 10 | Retrieve both pieces in 5. Go left to 6, down to 7, then left to 10. Visit 11 above before diving to 12. |
| HAMMER 2 | 8 | Descend to 3 and go right through 4 and 9. Room 5 has three pieces. Ascend to 6 and travel right through 7 and 10. |
| HAMMER 3 | 9 | Explore the loop between 4, 5, 6 and 7. Search both sides of 5. From 7, swim right to 11 and descend to the last station. |

### Expert currents

Current tiles appear in 22 Expert rooms, including the last tractor beam chamber. With DOS steering, thrust adds six units per tick. A current of six cancels opposing thrust from rest. Build up speed before entering or find a route that follows the flow.

* **Limestone Ridge 3** has two passages in room 11. Pick up the canister on the upper pass, sweep left through the lower passage for the other piece, then circle back through room 10.
* **Hammerhead 3** has two separate shafts through room 3. Descend the right shaft to room 10, cross to its left side and ride the updraft back to room 3. Steer right for the piece above the ledge. Stay low as the current carries you into room 4 and thrust down to reach the next piece.

### Final missions

In Voyager after HAMMER 3, press Start to recover Substance X. Swim up, right and down. Cross through the opening between the two mutants in room 4. In room 5, avoid the red shots and touch the container on the seabed. When the HUD reads **X SAFE**, ascend through room 4 to room 3. Contact with a hazard costs all oxygen. Ink is disabled here and retries are unlimited. The completion screen offers B to read all 15 logs or Start for a new voyage.

In Expert the cargo counts in sector order are 9/7/10, 10/11/10, 9/8/9, 7/7/8 and 9/10/9. After the last delivery, leave the blinking marker at the dock and follow the arrows through ten rooms of sharks. Ink stops a shark for seven ticks (about 0.58 seconds) with DOS steering or about a second with assisted steering. A collision costs the sub. Retries are unlimited. In room 11 release the D-pad and let the current draw you into the Alien Artifact. Assisted steering guides you through the pull automatically.

The [Expert ending](verification/2026-12-28-readiness.md#ending-and-sound) follows the crane and crew through the recovery. Press **Start** to skip or **A** to continue to the results. If you let it play, the crew settles on deck after about 47 seconds and the game shows the results at 57.6 seconds.

### Supplies and puzzles

Start with four oxygen bars, two reserves and 21 ink shots. During regular dives a collision with a hostile creature or an incorrect answer costs one bar. Ink temporarily disables a creature. Zoom’s tank refills oxygen or adds a reserve at full oxygen. Its Voyager room numbers in sector order are 8/5/9 in Dragon Reef, 5/8/none in Fossil Trench, 6/5/5 in Limestone Ridge, 11/5/10 in Sea Forest and 8/3/none in Hammerhead.

Each problem opens with the [full ship transmission](../docs/screenshots/ship-message.png). Press **A** when you’re ready for the instruments. You can press **L** to reread it while solving. The game remembers your digits, sign, cursor and selected weights. On the [station lock](../docs/screenshots/station-lock.png), the wheel waits for the first **A** and pauses while you reread. Reading costs no oxygen.

With DOS steering, [the instruments](../docs/screenshots/thermometer.png) stay available on repeat dives. Read the graph, ruler or gauge on the left and enter your answer on the right. The short prompt gives you details such as the time interval or a change in temperature.

**Question variety** is automatic in RC5. Each new file draws topics and questions from the DOS choices for that encounter and difficulty. The opening travel-time question has 15 versions. Later in Dragon Reef, the same distress call can ask you to [read a navigation chart](../docs/screenshots/coordinates.png) or [measure a search area](../docs/screenshots/search-area.png). Canisters vary the sequence. The two stages of each station lock stay together. Assisted steering varies the questions within its own text-based sets.

A retry, rescue or reload keeps the same problem for that encounter. You can read the numbers again on the retry screen, press **L** for the message or **R** for the hint. A new voyage draws again. Some questions can recur, especially in smaller sets.

On numeric questions, the gold box marks the active digit. Press **Left / Right** to move between digits, **Up / Down** to change one and **Start** to submit. On [signed questions](../docs/screenshots/signed.png), **A** switches between plus and minus. On unsigned numbers it has no effect. You can submit zero without changing any digits. Check **O₂** during entry to see how many mistakes you can afford. The ship replies to your report and shows the calculation when available. **Ship's answer** identifies a reading supplied after a second mistake.

With DOS steering, a ship alert flashes on the hull before the question opens automatically. Press B to read it early. Assisted steering keeps these alerts optional. Voyager starts with average speed, travel time and sonar range. Later Voyager sectors and Expert also ask about pressure, depth, refrigeration, water toxicity, headings, ballast and speed changes. For sonar, multiply echo time by 5,000 feet per second and halve the result for the return trip.

[After a first mistake](../docs/screenshots/hint.png), the full hint opens automatically if you have oxygen left. Press **A** to retry. **R** brings the hint back without spending oxygen or disturbing your current entry. After a second mistake the ship shows its solution. If **View** appears, press **B** to switch between the worked steps and the diagram. **A** accepts the answer. The last oxygen bar always takes you to rescue.

The canister asks for the next term in a sequence. When the denominator is fixed, enter only the numerator. If both sides of the fraction are editable, fill both in. The game accepts equivalent fractions. With DOS steering, the first incorrect ship or canister entry clears for the retry.

On [ballast panels](../docs/screenshots/ballast.png), move with the D-pad and press **A** to add or remove the highlighted weight. The selected total updates after each press. Press **Start** to submit it.

At each station, solve two equations. The number at the top of the outer ring is the current choice. With DOS steering, the dial moves one mark about every 1.5 seconds. Press **A** or **Start** when the answer is above the cyan arrow. A wrong stop or letting the correct mark pass twice costs one oxygen bar and brings up the ship’s solution. Assisted steering keeps its faster dial and two tries.

### Calculator

Press **Select** during a problem or station lock. The dial pauses. Choose a key with the D-pad and press **A** to use it. **B** or **Select** returns to the problem without copying. You can check the diagram or reread the message and reopen the calculator with your calculation intact.

- **Decimals and signs** — Use the point key to enter decimals. **Neg** changes the sign. **Del** removes the last character while typing.
- **Fractions** — Choose **Frac**, enter the top number, choose **/** and enter the bottom number. For a mixed number, enter the whole part first. To enter 2 1/3, use **2 Frac 1 / 3**. Outside fraction entry, **/** means division.
- **Calculations** — Choose **=** for the result. Multiplication and division come before addition and subtraction. The worked speed example uses 4 + 3 3/4 × 4 to find the new speed of 19 MPH.
- **Memory** — **Store** replaces the number beside **M**. **Recall** brings it back as an operand. **Clear** once erases the current entry. **Clear** twice cancels pending operations. Checking the diagram preserves memory. A retry, new question or new lock stage clears it.
- **Copying** — Where **Copy** appears, press **Start** to finish the calculation and fill in the answer. Check the [copied value](../docs/screenshots/copied.png) on the problem. Release **Start** and press it again to submit. Holding the button only copies. A value must fit the sign, digits and decimal or fraction boxes exactly. For example, .75 can fill a fraction as 3/4. If a value does not fit, the previous answer and oxygen stay unchanged. Choose ballast weights and stop station locks manually.

The [calculator](../docs/screenshots/calculator.png) supports memory and mixed numbers. Entering **Frac 1 / 3** keeps one third exact. Dividing with **1 / 3 =** gives .333333333, which can affect further calculations.

### Saves and rescue

The first dive creates a Room 1 checkpoint, even if you return to the title before moving. The game saves cargo, supplies, checkpoints and deliveries automatically. Choosing a saved dive resumes at the sector entrance or in room 7 after you have reached it and cleared rooms 1–6. A reserve restores oxygen and retains cargo. Exhausting all reserves restarts the current sector. Earlier deliveries stay complete. Stations refill ink and oxygen and restore at least two reserves. Reloading after securing Substance X resumes on the floor of room 5.

**Upgrading from `dragon_reef.gba`** — Close the emulator and back up your save. If your emulator or flashcart matches saves by filename, copy `dragon_reef.sav` to `OperationNeptuneAdvance.sav` in its save folder. Keep the original. If the new file already exists, check which copy has your latest progress before replacing either one.

All six files and preferences carry over from RC2, RC3 and RC4. RC1 checkpoints load directly as File 1. Files 2 and 3 use separate space in the same save. Settings and seen tips stay shared. An RC1 build can only access File 1.

Each file keeps a primary checkpoint and a backup. An interrupted save loads the last complete copy. If neither copy is usable, that file shows **New game**. Older saves gain a backup the next time progress saves.

Files created in RC4 or earlier keep their current voyage’s question selection. Choose **New voyage** after finishing the campaign to start getting the new mix in that file. Starting an empty file uses the new selection immediately.

A completion save from a one-, three- or six-sector build opens at the corresponding station. Press Start to continue. The earlier three-room demo starts a new voyage.

## Build

See the [first-build guide](../docs/build.md) for Linux setup and a small customization you can try. From the repository root, run the helper with the path to your English DOS folder or ZIP.

```sh
python3 build.py "$HOME/Games/Neptune"
mgba-qt gba/OperationNeptuneAdvance.gba
```

The helper creates the local archive, prepares the DOS graphics under `gba/presentation/` and runs Make. For later builds, just run `python3 build.py`. If you already have the archive, presentation files, Python packages and toolchain installed, `make -C gba -j6` also works. The Windows CD is optional for research.

Edit the conversion scripts under `tools/`. Changes in `generated/` can be replaced by the next build. The [presentation checks](HANDOFF.md#reproduce-the-presentation-checks) describe how to recapture the full reference gallery for comparison work.

## Check

Run from the repository root with the default output name. If the helper created a Python environment, activate it first with `source gba/.deps/venv/bin/activate`.

```sh
python3 -B gba/tools/check_dos_vga.py
python3 -B gba/tests/check_storage.py
python3 -B gba/tests/check_audio.py
python3 -B gba/tests/sync/bridge_check.py
python3 -B gba/tests/check_rom.py
python3 -B gba/tests/check_education.py
python3 -B gba/tests/check_questions.py
python3 -B gba/tests/sync/mistakes.py
python3 -B gba/tests/sync/monitor_check.py
python3 -B gba/tests/sync/explanation_check.py
python3 -B gba/tests/sync/guidance_check.py
```

The first check compares 14 DOS playfields and the palette with DOSBox recordings. The storage check compares all 376 room backgrounds with the previous build and verifies all 396 PCM clips in the cartridge. The audio check verifies 376 room assignments, 152 room mixes, 186 transition mixes, 48 effects and three opening and seven ending arrangements. It also cuts a shot short while the score continues. The ROM check covers motion, calculator arithmetic, reachable exits and pickups, every patrol program, 978 contact and ink reactions, save compatibility and rescue rules. Run these after building, with the DOS archive, Python dependencies, native C and C++ compilers and Linux libmgba development files available.

The ROM check includes [save recovery tests](HANDOFF.md#save-reliability) with disposable SRAM. Run `python3 -B gba/tests/check_saves.py` for the mGBA recovery checks alone. Run `python3 -B gba/tests/check_files.py` to test all six files, erase confirmation, RC1 compatibility, the automatic opening and replay from Files.

The [selection tests](tests/education.cpp) check the available topics for every signal and difficulty. The [Dragon Reef replay](tests/check_questions.py) starts two new games at different times and compares the actual screens after retries, rescues and a load from the backup. It also switches to Assisted steering and submits the mean of the six speed readings.

mGBA completes Voyager and Expert with both steering modes using controller input. The [DOS Voyager](tests/dos_voyager.txt) and [DOS Expert](tests/dos_expert.txt) routes use one character per simulation tick. The [input reader](tests/dos_controls.py) inserts answer entry, lock timing, two Voyager rescues, three Expert rescues and a reset after every delivery. The assisted [Voyager](tests/voyage.txt) and [Expert](tests/expert.txt) runs also start new voyages. The suite checks music and effects independently through the emulator audio buffer, including a reset with both muted. It also checks the HUD labels, all 15 log pages, a calculator transfer, mid-sector rescues and an unlimited finale retry. Separate runs test missing cargo and rescue in REEF 2. The tests use in-memory SRAM and save screenshots to `build/playthrough/`.

The [monitor test](tests/sync/monitor_check.py) opens every stored question in a copy of the largest room in mGBA. It checks the diagram and right-hand text before entry and after two mistakes. It checks the rendered hint and worked solution for each of the 1,218 rows, exercises the calculator and compares live ballast selections with a full redraw. See the [instrument test results](verification/2026-12-28-readiness-instruments.csv).

The [text checks](verification/2026-12-28-readiness.md#story-and-math) read the compiled hint and solution tables back from the ROM, compare the final values with the questions and check the pixels on recorded examples. The tutorial replay uses isolated in-memory saves and tests both first-dive choices. Run the campaign checks before the story check so its incomplete-cargo screenshot is available.

### Compare DOS and GBA gameplay

Read the [measurements](DOS_RESEARCH.md#synchronized-gameplay) or use the commands below to generate a six-minute comparison in `build/comparison/comparison.mp4`. The 44 chapters start with 12 focused tests, followed by one dive from each sector and both final missions. Switch the player’s audio track between DOSBox and mGBA. The video shows one frame per swimming tick. Use the `build/comparison/timeline.csv` for exact emulator times.

| Start | Chapter | What to watch |
| --- | ---: | --- |
| 2:00 | 18 | The Snapper turns and opens its jaws in Voyager Fossil Trench 3. |
| 3:28 | 28 | The sub passes the mutants, collects Substance X and swims back up. |
| 4:00 | 32 | The Snapper strikes the sub in Expert Fossil Trench 1. |
| 5:25 | 44 | The sub crosses all 11 Expert finale rooms and reaches the artifact. |

After building the ROM and its matching ELF, run these commands from the workspace root. The probe build takes the upstream [DOSBox 0.74-3 source archive](https://deb.debian.org/debian/pool/main/d/dosbox/dosbox_0.74-3.orig.tar.gz) as a local file and verifies its SHA-256. The commands below use the archive downloaded by `build.py`. If you restored the graphics from a backup, download the archive to the path in the first command. The Linux setup also needs SDL 1.2 development files with `sdl-config`, make, readelf and Python with tarfile extraction filters. Only the video step requires FFmpeg with libx264 and fontconfig. IBM Plex Sans and Mono are used when available.

```sh
python3 -B gba/tests/sync/build_probe.py gba/.deps/dosbox_0.74-3.orig.tar.gz
python3 -B gba/tests/sync/calculator_check.py
python3 -B gba/tests/sync/calculator_gallery.py
python3 -B gba/tests/sync/record.py -j 3
python3 -B gba/tests/sync/compare.py
python3 -B gba/tests/sync/video.py
```

The [calculator replay](tests/sync/calculator_check.py) compares the DOS display after each key with the result, pending operation, fraction indicator and memory on the GBA. It then tries accepted and rejected copies on real questions. After recording once, use `--reuse-dos` to check another ROM against the same keyboard inputs. The [gallery](tests/sync/calculator_gallery.py) writes two sheets to `build/education/calculator/`.

Rebuild the probe and recapture both sides after changing its C++ hooks. For a subsequent ROM build, `record.py --reuse-dos` replays the existing DOS inputs in mGBA. Recapture both sides after changing the scenarios, DOS settings or source game. The scripts use temporary DOS drives and in-memory SRAM. The results in `build/comparison/results.json`, video, traces and extracted game material stay local. The video captions describe the measured build and should be reviewed after gameplay changes.

### Full dives and checkpoint replay

The commands below write `dragon-reef-1.mp4`, `results.json` and a tick-by-tick `timeline.csv` to `build/voyage/`. The silent video holds each menu long enough to read, then shows a separate room 7 rescue. Use the short comparison above for sound.

After building the probes, run from the workspace root. The first command captures both campaigns. To run just Dragon Reef 1 and its rescue branch, append `v00 rescue`. Named runs write separate `subset-` reports.

```sh
python3 -B gba/tests/sync/voyage.py -j 2
python3 -B gba/tests/sync/settings.py -j 3
python3 -B gba/tests/sync/voyage_video.py
python3 -B gba/tests/sync/prompts.py
python3 -B gba/tests/sync/transmission_check.py
python3 -B gba/tests/sync/story_check.py
```

Use `--reuse-dos` after changing only the GBA build. Use `--report-only` to recheck matching captures. A failed comparison lists each affected tick and saves the first pair of images in its run directory. The [HUD check](tests/sync/settings.py) checks the sector label and reads the oxygen and ink gauges on each regular dive and opens Cargo, Pause and Settings in every regular room. It compares the resumed playfield and actors with the uninterrupted run. The prompt index in `build/voyage/prompts.csv` links screenshots to the trigger tick and inputs. The two finales are in the short suite. Recreate that suite with the same ROM to include those rooms in the combined count.

### Performance and stability

The [timing checks](HANDOFF.md#repeat-the-timing-checks) use the paired recordings above, a matching ELF and the local mGBA development headers. They measure frame costs without modifying the ROM. The [test report](verification/2026-12-28-readiness.md#performance-and-stability) covers all 376 rooms, rapid reversals, Sea Forest with both shots active, repeated math screens and a 49-minute session. The [hardware checklist](HANDOFF.md#hardware-checklist) identifies where to look for a partial background on a physical GBA.

### Listen to the DOS and GBA recordings

The local recording `build/storage/room-9-before-after.wav` compares the room 9 crossing across two builds. The first four seconds play the previous cartridge. The new recording starts at 4.5 seconds. In the second take, the instruments change at the crossing and the key changes at the next phrase.

The 44-second comparison in `build/audio4/listen.mp4` covers the shot and impact, a room change, the first station lock and both endings. Select the DOSBox or mGBA audio track in your player. Each chapter starts at the same game event on both systems. The two waveforms have independent vertical scales. The audio runs at each emulator’s recorded speed.

The [audio checklist](HANDOFF.md#audio-checklist) links the exact measurements and explains how to regenerate the captures. The [timing table](verification/2026-12-28-readiness-timings.csv) measures driver calls and mixer changes. The full Expert recovery plays all nine phrases in sequence. The earlier listening sample covers the first two changes.

## Scope and fidelity

Each 304 × 144 room uses a 240 × 144 scrolling viewport above a 16-pixel instrument strip. The simulation advances about 12.138 times per second, derived from the DOS timer divisor. With DOS steering the paired recordings now cover **all 376 rooms**. The 30 regular dives and a separate rescue match DOS on 28,592 swimming frames. The 44 shorter replays match on 4,373 frames and include every finale room. Each pixel in the recorded camera view is compared at GBA color depth. These counts include repeat visits and exclude the instrument strip and menus. See the [coverage table and remaining work](HANDOFF.md#gameplay-coverage).

The assisted opening viewport matches the earlier DOS still at GBA color depth. Four turning poses match 2,423 opaque pixels from the DOS sub graphics. Seventeen other poses match 9,728 pixels across the later zones and both finales.

The HUD, controls, calculator, save format, navigation hints and dial are GBA adaptations. The story uses the DOS text and artwork with handheld staging, scaled images and skippable animation. Audio uses pre-rendered mono mixes from the supplied DOS archive. At a room boundary the GBA switches instruments immediately. It keeps the previous key until the next phrase at all 520 [recorded swimming crossings](verification/2026-12-28-readiness-crossings.csv). On other routes it can change key early if a mix is unavailable or the player arrives before the stored part of the phrase. RC5 has 16,152 bytes free on a 32 MiB cartridge. The handheld shortens station setup and text entry. The GBA uses the [DOS question banks](DOS_RESEARCH.md#educational-gameplay-on-dos-steering). New files use the DOS topic choices and a persistent per-file seed. Recorded first-voyage selections are retained for older files and comparison tests. The exact sequence can differ from a live DOS session. The [screenshot gallery](../README.md#how-the-port-works) shows the handheld layouts. All 1,208 selectable DOS questions have a 160 × 144 instrument or interactive ballast buttons. The game assembles each instrument from shared tiles and the selected record’s changes. Assisted steering retains its separate question set and text layout. See the [handoff](HANDOFF.md#educational-gameplay-checklist) for the verification scope. The GBA campaign tests exercise all 30 deliveries. See [DOS research](DOS_RESEARCH.md) for the evidence.

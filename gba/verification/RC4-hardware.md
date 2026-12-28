# Operation Neptune Advance · RC4 hardware checklist

Use the same ROM for the entire test. Record the console, display and cartridge below. Leave any untested rows open. Story spoilers appear in the last section.

| Test setup | Record |
| --- | --- |
| ROM | `OperationNeptuneAdvance.gba` · 33,536,092 bytes |
| Expected SHA-256 | `66fd59f0bd3718b03959f93ef733808fca607e442d657bea12cfacd0baf0c372` |
| Verified hash, date and tester | |
| GBA model and display | |
| Cartridge or flashcart, firmware and save type | |
| Save started fresh or copied from which build | |
| Audio output and steering mode | |

Back up the existing save off the cartridge. Use a separate save for the fresh-start checks. For flashcarts that match game and save names, copy `dragon_reef.sav` to `OperationNeptuneAdvance.sav` in the save folder. Keep both originals if a file already exists under the new name. Follow the cartridge's normal save and shutdown procedure before power cycling. Never cut power during a write.

## First session

| Check | What to try and what to expect | Pass, fail or untested |
| --- | --- | --- |
| Title | On boot, check the Advance lettering and small PRESS START prompt for legibility. Hold Start. Files should open with the last campaign and file highlighted and wait for a separate press. B returns to the same title. | |
| Opening | Start a new file and let the radar, ship and logo play. Advance all six briefing pages with A. On fresh SRAM, answer the tips question and check the first dive. Dismiss a tip and confirm it stays dismissed after reboot. | |
| Skip and replay | On another empty file, press A during the last alert to see the ship. Press Start to skip to the dive. In Files, press Up from File 1, choose Replay intro and press A. Start skips the replay and returns to that button. | |
| Files | Press Start on the title. Browse with Up and Down. Use Left and Right on a file to change campaigns. B should leave the active file unchanged. In both campaigns start different files and check that A or Start resumes the last one used in each after a reboot. Check the Room 1 save before moving. | |
| Older save | With a copy of an RC1 save, verify File 1 and its cargo in each campaign. Play File 2, reboot, then resume File 1. The tips prompt should stay dismissed. With a copy of an RC2 or RC3 save, check all previously occupied files. | |
| Erase on disposable SRAM only | Highlight a test file and press Select. Check its identity and that Cancel is selected. Try A to cancel, then Right and B to cancel. Reopen and use Right then A to erase. After reboot, check that only that file is empty. Reuse it and check the opening. | |
| Cold boot and menus | Press Down from File 3 to reach the buttons. Select Settings with Right and A. Change steering, music, effects and tips with the D-pad. B returns. Confirm the choices after a power cycle. | |
| HUD and pause | Watch the last oxygen bar, low ink count, cargo marks and direction arrow. Start pauses. Open Settings, return and resume. Check the first frame after departure. | |
| Messages and help | Read a long prompt, then enter a wrong answer with oxygen to spare. A retries, R recalls the hint and L recalls the message. After a second error, use B to compare the steps and diagram where available. Check the highlighted digit and small fractions at playing distance. | |
| Calculator | Select opens it. Try `2 Frac 1 / 3 + Frac 1 / 6 =` and expect `2 1/2`. Store, Clear and Recall. Close with B, reopen and check memory. On an integer problem, Start copies a whole result and A submits it separately. | |
| Save persistence | Save different checkpoints in Voyager and Expert. Power-cycle and compare each save row with the room or station loaded. Check cargo, oxygen, ink, reserves and settings. Updating one campaign should leave the other intact. | |

## During the campaigns

| Check | Where to look | Pass, fail or untested |
| --- | --- | --- |
| Background transfer | In Voyager Limestone Ridge 1, swim from room 8 to 9 and back. Also try rooms 1 and 2 in Expert Limestone Ridge 2. Watch the top edge for missing tiles or flashes. Reverse direction several times. | |
| Busy crossing | In Voyager Sea Forest 1, go down from room 2 to 5. Watch for stutter, missing graphics or an audio break. This crossing took the most swimming CPU time in mGBA. | |
| Sprite load | In Voyager Sea Forest 2, room 11, fire both shots with a patrol on screen. Watch for disappearing sprites and listen for lost effects. The emulator reference is tick 922. | |
| Audio and station | Listen across a room change, mute and restore the score, then check both lock stops, confirmation, a long dispatch and the next launch. Note any clipping, early key change or dropout. | |
| Opening and endings | Replay intro in Files plays the opening. Watch it and both endings normally and try Start during playback on a repeat run. Expect Files after the replay and the appropriate completion panel after each ending. On Expert, wait for the crew to finish boarding. Check that the A prompt appears on the final deck and that the music stops on exit. Without input, expect results after about 58 seconds. | |
| Repeat voyage | Read a ruler or temperature scale, open and close the calculator, then move into the next room. Check fractions and the fraction tip when it appears. | |
| Extended session | Play for at least 45 minutes. Alternate campaigns and reload checkpoints at stations. Watch for gradual slowdown, changes in sound or lost progress. | |

## Report and release decision

For each failure, record campaign, sector, room, steering mode, starting save, button sequence, expected and observed result, and whether it repeats. A short clip or photo helps with transient display faults. Keep personal saves private.

| Finding | Steps and frequency | Fix or decision | Retested ROM hash and result |
| --- | --- | --- | --- |
| | | | |

Report reproducible problems on the [issue tracker](https://github.com/volfenstein1/OperationNeptuneAdvance/issues). Include the RC4 version and hardware details. Keep each report with its tested ROM.

**Final release decision and date** — pending physical testing and review.

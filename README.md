# Operation Neptune Advance

An unofficial, native Game Boy Advance port of The Learning Company's DOS game *Operation Neptune*.

**[Download RC5 for GBA](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/download/v1.0.0-rc.5/Operation-Neptune-Advance-RC5.zip)** · [Release notes and checksum](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.5) · [Build your own](#build-your-own-version)

<p align="center">
  <img src="docs/screenshots/title.png" width="240" alt="Operation Neptune Advance title above the ocean">
  <img src="docs/screenshots/dragon-reef.png" width="240" alt="The Neptune submarine threading between two jellyfish in Dragon Reef">
  <img src="docs/screenshots/station-lock.png" width="240" alt="A or Start stops the station dial when 150 reaches the arrow">
</p>

The *Galaxy* space capsule has broken up over the Pacific. Its cargo is leaking into the ocean, and the research team’s findings are scattered across the seabed. Pilot the Neptune through the reefs, recover the capsule pieces and open the red canisters to read the crew’s flight logs. You’ll need enough oxygen to reach the next supply station and a little arithmetic to get through its locks.

## Take your first dive

Extract the ZIP and open **`OperationNeptuneAdvance.gba`** in [mGBA](https://mgba.io/) or copy it to a GBA flashcart. Press **Start**, pick **Voyager** or **Expert** with **Left / Right**, then choose a file with **Up / Down** and press **A**. An empty file plays the opening. To watch it again, press **Up** from File 1 and choose **Replay intro**.

| While diving | Controls |
| --- | --- |
| Steer and fire ink | Use the D-pad and tap **A**. Release early to coast in DOS steering. |
| Check cargo | Press **Select** to see what’s still missing. |
| Get help | Press **Start**, then **R** for the Pilot Guide or **Down** for Settings. |
| Answer a question | **Left / Right** selects a digit and **Up / Down** changes it. **Select** opens the calculator. |

**New in RC5** — Press **Start** to submit an answer. Use **A** to flip a sign or toggle a ballast weight. On the calculator, press **Start** to copy the result, check it on the problem, then press **Start** again. Either **A** or **Start** stops the station dial.

Each campaign has three independent save files. **Upgrading from RC4?** Back up your save and keep its existing name. If you played `dragon_reef.gba`, [copy your save](gba/README.md#saves-and-rescue) before launching RC5.

## How the port works

The DOS game used a 320 × 200 display. On the GBA, a scrolling 240 × 144 window follows the sub, leaving 16 pixels for location, oxygen, ink and cargo. The creatures keep their original size. Both campaigns fit on one cartridge, with **185 Voyager rooms and 191 Expert rooms**.

On the new HUD, **REEF 1** means Dragon Reef, sector 1. Press **Start** for the full location and room number. The [HUD](gba/README.md#reading-the-hud) switches to room numbers in the final missions, when the ship directs you to a specific room.

The default steering preserves the DOS acceleration, drag and turns. Let go of the D-pad and the sub will coast. Fire while diving and the ink follows the angle of the bow. If you prefer simpler controls, **Settings → Steering → Assisted** switches to horizontal aim and lets you swim against the current without drifting.

<p align="center">
  <img src="docs/screenshots/files.png" width="240" alt="Voyager file picker showing a Dragon Reef checkpoint and two empty slots">
  <img src="docs/screenshots/ink.png" width="240" alt="The sub firing ink at a fish, with oxygen, ink and cargo shown below">
  <img src="docs/screenshots/calculator.png" width="240" alt="The calculator shows 19 and offers Start to copy it">
</p>

The port keeps the reason behind each math problem. When the sub’s battery runs low, the surface ship asks you to raise the refrigerator temperature by 20°F. Press **A** at the gold **▶** to see the thermometer, then set the new value. **L** brings the message back. After a mistake you can read a hint and try again, then see the worked solution if you have enough oxygen.

<p align="center">
  <img src="docs/screenshots/ship-message.png" width="240" alt="The surface ship requests a temperature change to conserve battery power">
  <img src="docs/screenshots/thermometer.png" width="240" alt="A thermometer reads minus 15°F alongside the answer digits">
  <img src="docs/screenshots/solution.png" width="240" alt="The worked solution adds 20°F to minus 15°F to get 5°F">
</p>

**More variety on repeat dives** — Each new file gets its own mix of math problems. The first ship message in Dragon Reef still asks about travel time. Later in the same dive, the ship might ask you to [compare longitudes](docs/screenshots/coordinates.png) or [measure the remaining search area](docs/screenshots/search-area.png). Both choices come from the original DOS game. Retrying, getting rescued or reloading keeps the same problem. Existing saves keep their current voyage and get a fresh mix when you start the next one.

The game runs directly on the GBA using C++ and [Butano](https://github.com/GValiente/butano). Python tools read the English DOS data and prepare graphics, questions and mono audio ahead of time. A headless DOSBox build captures the original scenes and instruments during setup. The cartridge needs no DOS emulator.

One challenge was changing rooms without showing half a reef. The [room loader](gba/src/room_art.cpp) puts some of the next room’s tiles into spare video memory while the current room is still on screen. Between frames it transfers the rest and switches the map.

In [RC5 testing](gba/verification/2026-12-29-rc5.md), mGBA completed both campaigns with both steering modes. The regular dives and rescue run matched DOS across 28,592 pairs of swimming frames. **Physical GBA testing is still open.** The [hardware checklist](gba/verification/RC5-hardware.md) covers the busiest room changes, sound and saving. To [report a problem](https://github.com/volfenstein1/OperationNeptuneAdvance/issues), include the campaign, sector, room and steps to reproduce it.

## Build your own version

On Linux or WSL2, start with the [one-time toolchain setup](docs/build.md#install-the-tools). You’ll need your own English DOS copy. You can pass either the directory containing `ON.EXE` and the three `NEP*.DAT` files or a ZIP containing them.

```sh
git clone https://github.com/volfenstein1/OperationNeptuneAdvance.git
cd OperationNeptuneAdvance
python3 build.py "$HOME/Games/Neptune"
```

Replace the last path with yours. Allow tens of minutes for the first run to capture the DOS scenes and instruments. If it stops, rerun `python3 build.py` to reuse completed diagrams. The finished ROM is **`gba/OperationNeptuneAdvance.gba`**.

**Try a first change.** Open [`gba/src/title.cpp`](gba/src/title.cpp) and find the two lines that draw `PRESS START`. On the second line, change `white` to `gold`. Leave the black shadow alone. Save the file and run the following from the project root.

```sh
python3 build.py --name MyNeptune
```

Open **`gba/MyNeptune.gba`** to see your gold prompt. The new filename also gives most emulators a separate save. The build reuses the DOS files and prepared graphics, so you can keep editing and rerunning that command.

[Build guide and troubleshooting](docs/build.md) · [Player guide](gba/README.md#play) · [DOS research](gba/DOS_RESEARCH.md) · [Development history](gba/HANDOFF.md)

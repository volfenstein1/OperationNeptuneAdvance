# Build your own Operation Neptune Advance

If you just want to play, [download the GBA release](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.5). Building from source lets you change the game, try a different control scheme or experiment with the interface.

## Install the tools

The first build uses a Linux shell. On Windows, use Ubuntu in WSL2 and clone into your Linux home directory. The DOS capture tools use Linux process and file operations.

1. On Ubuntu 24.04, install the native compiler, Python and SDL 1.2 development files.

   ```sh
   sudo apt update
   sudo apt install build-essential git python3 python3-venv libsdl1.2-dev libpng-dev zlib1g-dev
   ```

2. Follow the [devkitPro pacman instructions](https://devkitpro.org/wiki/devkitPro_pacman) for Linux. Install the entire [GBA toolchain](https://gvaliente.github.io/butano/getting_started_dka.html) when prompted.

   ```sh
   sudo dkp-pacman -S gba-dev
   ```

3. Open a new terminal. The builder recognizes the default installation in `/opt/devkitpro` and the project's local `gba/.deps/devkitpro`. If you installed elsewhere, set both paths before building.

   ```sh
   export DEVKITPRO="$HOME/devkitpro"
   export DEVKITARM="$DEVKITPRO/devkitARM"
   ```

Use Python 3.12 or newer for the first build. The Python interpreter needs the standard library's safe tar extraction filters. Use a project path without spaces, such as `~/src/OperationNeptuneAdvance`. The path to the original game can contain spaces.

## Make the first ROM

To keep a copy of your changes on GitHub, [fork the project](https://github.com/volfenstein1/OperationNeptuneAdvance/fork) and use your fork's URL below. For local experiments, clone the main repository directly.

```sh
git clone https://github.com/volfenstein1/OperationNeptuneAdvance.git
cd OperationNeptuneAdvance
python3 build.py "$HOME/Games/Neptune"
```

Replace the last path with the folder containing your **English DOS** copy. The four files should be together.

```text
Neptune/
├── ON.EXE
├── NEP000.DAT
├── NEP001.DAT
└── NEP002.DAT
```

You can also pass a ZIP, for example `python3 build.py "$HOME/Downloads/Neptune.zip"`. The files can be in a subfolder inside the ZIP. Use a single copy of each. The Windows CD version has a different layout.

The builder checks the executable, then copies only these four files into an ignored local archive named `Operation-Neptune_DOS_EN.zip`. If the archive already exists at the repository root, you can simply run `python3 build.py`. Your original DOS folder and save files stay untouched.

### What happens on the first run

- The helper gets [Butano 21.11.0](https://github.com/GValiente/butano/releases/tag/21.11.0), Pillow and [PyOPL 2.0](https://pypi.org/project/PyOPL/). It keeps new dependencies in `gba/.deps/`. A first run needs internet access for missing tools.
- It downloads the [DOSBox 0.74-3 source](https://deb.debian.org/debian/pool/main/d/dosbox/dosbox_0.74-3.orig.tar.gz), verifies the source checksum and builds two headless capture tools. They run the game locally to obtain the opening, endings, station and instrument graphics. You don't have to play through the game or supply a previous GBA ROM.
- Allow tens of minutes for the first build. Rendering 1,139 instrument diagrams is the slowest part. The terminal shows a count every 30 seconds during this step. If interrupted, rerun `python3 build.py` to reuse completed diagrams. Use `python3 build.py -j 2` to limit concurrent captures and compilation jobs on a smaller machine.
- The tools convert the room art, creatures, text, lessons and sound. The GBA compiler then writes **`gba/OperationNeptuneAdvance.gba`** and a matching `.elf` for debugging.

Open the `.gba` file in [mGBA](https://mgba.io/). If you have its Qt frontend on your path, run `mgba-qt gba/OperationNeptuneAdvance.gba`.

Keep a local backup of **`Operation-Neptune_DOS_EN.zip`** and **`gba/presentation/`** together. Restoring both into another checkout skips the DOSBox captures. Git ignores these files, generated assets, toolchains, ROMs and saves.

## Make a change you can see

Start on a branch if you want to keep experiments separate.

```sh
git switch -c gold-start-prompt
```

Open [`gba/src/title.cpp`](../gba/src/title.cpp). Near the end of `ui::title`, the first line below draws the shadow. Change the foreground color on the second line from `white` to `gold` so the pair reads as follows.

```cpp
center(121, 143, "PRESS START", black, 1, true);
center(120, 142, "PRESS START", gold, 1, true);
```

Save the source and build with a separate filename.

```sh
python3 build.py --name MyNeptune
```

Open `gba/MyNeptune.gba`. The prompt should now be gold with its black shadow. The filename changes only the output files. The cartridge header stays the same. Back up your saves before testing, especially if your emulator or flashcart uses one save location for several builds.

| Original build | Your first change |
| :---: | :---: |
| ![Title with the white Start prompt](screenshots/title.png) | ![The same title with a gold Start prompt](screenshots/gold-prompt.png) |

Keep using the same command after edits. To save the example in Git, run the following from the project root.

```sh
git add -- gba/src/title.cpp
git commit -m "Give the Start prompt gold lettering"
```

If you cloned your own fork, `git push -u origin gold-start-prompt` publishes that branch to your fork.

### Where to experiment next

| Change | Start here |
| --- | --- |
| Title lettering, colors or prompt | [title.cpp](../gba/src/title.cpp) and [ui.h](../gba/src/ui.h) |
| Oxygen, ink or cargo display | [hud.cpp](../gba/src/hud.cpp) |
| File picker and settings | [file_menu.cpp](../gba/src/file_menu.cpp) and [settings.cpp](../gba/src/settings.cpp) |
| Steering and momentum | [swim_motion.h](../gba/src/swim_motion.h) |
| Story and question layout | [story.cpp](../gba/src/story.cpp), [readers.py](../gba/tools/readers.py) and [transmissions.py](../gba/tools/transmissions.py) |
| Instruments and worked answers | [monitors.cpp](../gba/src/monitors.cpp) and [explanations.py](../gba/tools/explanations.py) |

Edit the source files or conversion scripts. The build can replace anything in `gba/generated/`. RC5 has only 16,152 bytes free on a 32 MiB cartridge, so check the final size after adding assets.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| The importer rejects `ON.EXE` | The tested English DOS executable is 174,448 bytes. Check `sha256sum ON.EXE` against the hash below. A different ZIP name is fine. |
| Missing `sdl-config` | Install the SDL **1.2** development package. Run `sdl-config --version` in the same shell as the build. |
| Missing compiler, `grit` or `mmutil` | Install the full `gba-dev` group and check the devkitPro paths above. |
| DOSBox fails to compile | Read the end of `gba/build/comparison/build.log` and check the native compiler and SDL headers. |
| The build stops during capture | Rerun the same command. Keep `gba/build/first-build-panels/` for the resume step. The capture logs are under `gba/build/`. |
| You want to use your existing Butano checkout | Set `BUTANO_ROOT` to the absolute path of the checkout containing `butano/butano.mak`. The tested commit is [d09cd35](https://github.com/GValiente/butano/commit/d09cd3552e54145194d6af3f4f6ef7293be5d0ce). |

The expected SHA-256 for `ON.EXE` is `b9f05bedaae7efb5dee504887c11e38cb07448c4c5eb09a734206b20abbd66f8`.

The release checksum identifies the published ZIP. A fresh build may have a different ROM hash even with the same source and assets, because the linker can place its small branch helpers in a different order.

For comparisons with RC5, rebuild the original source under the default name with `python3 build.py` and follow the [test instructions](../gba/README.md#check). The regression scripts look for `OperationNeptuneAdvance.gba` and its matching ELF.

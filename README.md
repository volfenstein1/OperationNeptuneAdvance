# Operation Neptune Advance

An unofficial Game Boy Advance port of the DOS game *Operation Neptune*. Explore
376 rooms across Voyager and Expert, with three save files per campaign.

**[Download RC4 for Game Boy Advance](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/download/v1.0.0-rc.4/Operation-Neptune-Advance-RC4.zip)** · [Release notes and checksum](https://github.com/volfenstein1/OperationNeptuneAdvance/releases/tag/v1.0.0-rc.4)

Extract the ZIP and open `OperationNeptuneAdvance.gba` in mGBA or copy it to
your flashcart. Press **Start** to open Files. Choose a campaign with **Left**
or **Right**, choose a file with **Up** or **Down**, then press **A**.
If you played an earlier build, [back up and copy your save](gba/README.md#saves-and-rescue)
before the first launch.

RC4 passed software testing. Physical GBA testing is still open. The
[hardware checklist](gba/verification/RC4-hardware.md) covers display, audio,
room transitions and saving.

## Documentation

- [Controls, saves and build instructions](gba/README.md)
- [DOS research and conversion notes](gba/DOS_RESEARCH.md)
- [Software verification](gba/verification/2026-12-28-readiness.md)
- [Project handoff and hardware testing](gba/HANDOFF.md)

## Building from a checkout

Back up these two inputs separately. Git excludes both, and the normal build
requires them at the following paths.

| Path from the repository root | Contents |
| --- | --- |
| `Operation-Neptune_DOS_EN.zip` | Original DOS archive |
| `gba/presentation/` | Scene data, reference images and instrument captures from that release |

Restore the inputs and follow the [toolchain setup](gba/README.md#build).
From the repository root, run `make -C gba -j6` to produce
`gba/OperationNeptuneAdvance.gba`.

The detailed guides also link to local screenshots, recordings, release
packages and build outputs. These stay outside Git, along with personal saves.
See [Saves and rescue](gba/README.md#saves-and-rescue) to carry progress over
from an earlier build.

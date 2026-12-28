# Operation Neptune Advance

A Game Boy Advance port of the DOS game *Operation Neptune*. Both the Voyager
and Expert campaigns are playable, with three save files per campaign.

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

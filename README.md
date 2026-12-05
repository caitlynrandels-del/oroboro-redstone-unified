# Oroboro Redstone Unified

All the Oroboro hub systems combined into **one runnable circuit** built only from:

1. Minecraft redstone: dust, torch, repeater, comparator, observer, lever, button, sticky piston, hopper/container + comparator, and lamp.
2. The fuzzy `?` gate.
3. fixSyntax as an omnidirectional cascading channel.

Every gate ticks concurrently. Each run prints a random stream of nonsense under 120 characters.

Speculative modeling only. There are no clinical, biological or engineering claims. No existing Oroboro code was changed; this is a new, separate build.

## Run

```bash
python3 run.py                    # random every time
python3 run.py --seed 1474267576  # repeatable
python3 run.py --report           # also prints gate inventory + what fired (stderr)
python3 run.py --sponge off       # sponge lever off
```

It needs only Python 3 (standard library) and runs in under a second.

## Sample outputs

```
H@wuwkbefhYlfpqiDEGHJnUgmtsQvDTS                           (seed 1474267576)
7M3tu*!u.hb4xczjf4679gC~*fI!d9*^TMGAVHqtuJ9jcdtgopm!5#.V   (seed 3722823052)
NBNDVH.?^%JghgubefvEFBpE<rf:45wxzK1:7YKLNOgUV!Y*LF:D3CI.   (seed 754617791)
```

## Files

- `redstone.py`: the only allowed gate primitives, plus the concurrent tick world.
- `unified.py`: the single circuit (Genesis, NaCl mesh, dream-catcher, Dictator, Transcriber, Levy, damper/homeostasis, Oasis, PrinciplesGate, parts/Nexus/delta/isolate/recombine, sponge, invert-and-restabilize, fixSyntax channel).
- `run.py`: the one-command runner.
- `MAPPING.md`: which original code each circuit represents, what is approximate, and what is unmapped.
- `out/`: the three sample runs and their reports.

## Gate inventory (per build)

| Gate | Count |
|---|---|
| redstone torch | 1209 |
| comparator | 723 |
| dust | 677 |
| fuzzy `?` | 160 |
| hopper/container | 55 |
| lamp | 12 |
| sticky piston | 8 |
| observer | 7 |
| channel tap (fixSyntax read-out) | 4 |
| lever | 3 |
| repeater | 3 |
| button | 1 |
| fixSyntax channel | 1 (6 nodes, all-to-all links) |
| **total** | **2863** |

## Life chance (opt-in): `--life-chance`

```bash
python3 run.py --life-chance          # prints the stream; stderr names the audit log
python3 run.py --life-chance --report
```

This mode adds a "life chance" input to every fuzzy gate. The draws are completely random and kept individual.

- **Track 0, the origin:** Caitlyn's own seven draws in `life_chance.json`, used as given:

  | Draw | Value |
  |---|---|
  | 1–100 | 42 |
  | 0–99 | 73 |
  | 0.0–1.0 | 0.68419274 |
  | d20 | 17 |
  | d6 | 5 |
  | coin | Heads |
  | 32-bit hex | 7F3A9C21 |

  Track 0 drives one life-chance line that is added to all 160 fuzzy gates. The rule is in `life_chance.py` and MAPPING.md.
- **Tracks 1–160:** every fuzzy `?` gate rides its own track, an independent stream of draws from the operating system's cryptographic source (`os.urandom`, the same source as Python `secrets`). No track shares a seed or stream with another.
- **Audit, not replay:** a life-chance run can't be reproduced. Every draw on every track is written to `out/life_chance_tracks_<UTC time>-<id>.json` so the run can be audited.
- **Default unchanged:** without the flag, nothing changes. The three default samples above were re-run after this was added and came out byte-identical, reports included.

- **Named tracks:** two more inputs Caitlyn gave are stored verbatim in `life_chance.json` and carried next to track 0. They are raw symbolic input only, with no biological or genetic reading and no claims.

  | Track | Her input | Strengths |
  |---|---|---|
  | `chanceBeckham` | "24 chanceBeckham 42" | 24, 42 mod 16 = 8, 10 |
  | `allele_combo` (labeled "Allele combo dna mRNA") | "wwwbcrcbwwcmaxmacberedaswepl" | each letter a=0 … z=25, mod 16 (28 steps) |

  Each named track plays its sequence through a ring of 4-tick repeaters (a redstone sequencer) and loops. While track 0 is live, `chanceBeckham` is added onto the line to every coin `?` gate, and `allele_combo` onto the line to every uniform `?` gate.

Sample life-chance run with the named tracks (161 random tracks + track 0 + 2 named tracks, 8,080 draws logged in `out/life_chance_tracks_20261129T040512Z-66aaee.json`):

```
DrY#>d58@RZ#%~81*N>H
```

`out/life_chance_tracks_20261129T040333Z-d39d19.json` is the audit log of an earlier life-chance run, made before the named tracks were added. Its output was `MJ%867d7U8YD%UI%7QBhugvGHIAxuV?S*SMRV6zjew+06RQZTme=yZ!6uHylniqkZH>QMo5DtmKRZlm.=cAk5*^rwNO@1zfMEGEAAsrzmntBRO`.

## Copyright / License
Copyright (c) 2026 Caitlyn Connor Randels. All rights reserved.

Viewing and interacting with the site at https://ccrandels.com/ is permitted. Copying, modifying, redistributing, or reusing the code, design, data, or concepts (including Oroboro, Orb logic, Unified System, and RMF) without written permission is prohibited.

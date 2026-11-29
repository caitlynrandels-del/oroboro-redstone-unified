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

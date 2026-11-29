# MAPPING: original Oroboro code → redstone sub-circuits

Speculative modeling only. There are no clinical, biological or engineering claims here.

**Rule followed:** no existing file in any repo was changed. The originals were read and re-expressed using **only** these gates:

- **Minecraft redstone:** dust, torch, repeater, comparator, observer, lever, button, sticky piston, hopper/container read by a comparator, and lamp.
- **The fuzzy `?` gate.**
- **The fixSyntax omnidirectional channel.**

`redstone.py` defines those gates and nothing else. `unified.py` wires them up. `run.py` ticks the circuit and turns the output lamps into text.

**Concurrency:** every gate updates at the same time each redstone tick, from the previous tick's outputs. No component goes first, and there is no forced linear order. The isolate → reduce → process → reconcile → recombine loop is a physical ring of wires, not a sequence of calls.

**Quantization:** analog values in 0–1 become redstone strength 0–15 (×15, rounded). Original constants that land exactly on a strength are noted as exact. All others are approximate and flagged.

## Sources read

| Original | Path read (local clone) |
|---|---|
| `oroboro-core.js`: Nexus, Transcriber, Dictator, Levy, Genesis, RelationalSim, Pipeline | `gh-sync/oroboro-relay/oroboro-core.js` |
| NaCl polarity mesh + dream-catcher topology | `oroboro-method/repos/Oroboro/research/metastasis-native/oro_mesh.py` (`PolarityMesh`, `build_system_mesh`); `oroboro-relay/nacl_polarity_mesh.py` |
| Native Oasis / PrinciplesGate / Levy weights / `_adapt_niche` / params | `.../metastasis-native/oro_native.py`, `params.json` |
| PrinciplesGate (C#), Salience engine (Oasis 0.65), Homeostasis | `oasis-ultimate-tested/OroboroCorePrinciplesGate_REAL.cs`, `OroboroSalienceEngine.cs`, `MetaToolsAndHomeostasis.cs` |
| Sponge | `Oroboro/consciousness-mapping/Sponge_Absorption_Mechanic.md` |
| fixSyntax + "redstone torch" autocorrect | `launcher-only-rerun/model_snapshot/oroboro-metastasis-wall/code/fixsyntax.py`; `oroboro-multidb-sim-v4/code/update_sequence.py` (`torch()`); METHOD.md §7 |
| Launcher | `oroboro-launcher/oro`, `README.md`, `PROCESS.md` |

## Component → circuit

| Component | Original behaviour | Redstone circuit | Fidelity |
|---|---|---|---|
| **Launcher (oro)** | Packages a source tree and runs it | A master **lever** powers every constant line; `run.py` is the one-command entry. A **button** starts the clock. | Only the "power on and run" role maps. Its packaging and Xcode steps have no logic to map, so they are **unmapped** (it is a build tool, not a model). |
| **Genesis** | Origin; infinite foundational weight; `epi_origin = 0.5`; histories mirror to origin | **Lever** at full 15 at the root of the mesh and on the fixSyntax channel. A constant 8 (0.5 → 7.5 → 8) feeds Oasis resonance. | Infinite weight is approximated by the max strength, 15. The root-tag string is not used. |
| **NaCl polarity mesh** | BFS 2-colouring from Genesis; an edge locks if its charges are opposite; same-charge edges are frustrated; `consensus()` = locked edges | Same topology as `build_system_mesh`: Genesis, an 8-node circulation ring, and 4 niches of organ + hub + 8 hoops, with returns and approach edges (49 nodes, 89 edges). Each node is a **torch** fed by its BFS parent, so charge inverts per hop. Edge lock = XOR via two subtract **comparators** + **dust**. A **container** counts locked and frustrated edges. | Faithful to the rule and topology. Niche names are generic (niche0–3). |
| **Delta reconciliation: invert + restabilize** | `flip_all()` → `re_stabilize()` → the locked set is unchanged | A **second torch network** fed by an inverted Genesis (one torch) runs **at the same time**. Its locked-count container is compared with the original's via comparators, and the result shows on the `inversion` lamp. | Faithful. It held on every tick in every run. |
| **Dream-catcher self-repairing niche** | Heat per niche (fail + colonize + exit). In the melt window 0.15–0.85, a frustrated edge may be repaired (p 0.08); after a clearance it may be rebuilt (p 0.04) | Heat is a **hopper** per niche that drains 1 item every 7 ticks. The melt window is comparators at strengths 3 and 13. Repair sets a **comparator latch** when window AND frustrated AND **fuzzy** coin. Rebuild resets the latch on a clear event AND a fuzzy coin. A repaired edge is OR'd into the lock. | **Approximate.** Her code picks one candidate edge per niche per month at 0.08; here each edge gets 0.08/8 per fuzzy resolution. "Month" becomes the tick. Heat decay 0.15 ≈ drain 1/7. |
| **Dictator** | Turns a stream into finalized entries for the Transcriber | Arrivals are **fuzzy `?`** coins (p 0.5). An **observer** catches the rising edge, so each arrival becomes one entry pulse. | The only free input is the fuzzy `?`, as you specified. p 0.5 is "unknown", not a fitted number. |
| **Transcriber** | Chronicle; critical kinds `colonize`, `exit` go to `anonymousLog` | A chronicle **container** counts every event. Critical = dust-OR of colonize/exit, counted in an anonymous-log container. | Lexicon and query are **unmapped** (text search has no gate form). |
| **Levy** | Weighted toll; native weights clear 1, detach 7, fail 2, colonize 14, exit 4, extract 4; the pulse feeds the damper | A dropper-flushed **hopper adder** puts in weight × event items each tick (the weights are already 0–15). A running total sits in a second container. | Weights are **exact**. `extract` is off, as the native default is (`extraction: False`). |
| **Damper / homeostasis** | `pressure ← (1−α)·pressure + α·gain·spike`, α 0.35; H = max(0.2, 1 − load) | spike = Levy pulse − rest (subtract comparator, rest = strength 7, which is 40 of 84 items). Pressure is a **leaky hopper**: spike items in, 1 item out per tick. H = max(3, 15 − pressure). | **Approximate.** The leaky hopper behaves like an EMA, but α 0.35 and gain 0.08 have no exact redstone form. The floor 0.2 → 3 is exact. |
| **Oasis salience gate** | S = .30 nov + .25 ten + .25 coh + .20 res (switches to .5/.25/.1/.2 when 1−H > 0.8). Commit if S ≥ 0.65; buffer if S ≥ 0.325; else recycle. The threshold breathes with pressure. | Each feature is built from comparators: abs-diff = two subtracts OR'd, and 15 − x. The weighted sums are **hopper adders**, and the two weight sets are muxed by a comparator on H. Threshold = constant 10 + 0.25 × pressure (adder); buffer at half. Decisions go through compare-mode comparators and torches. | 0.65 → 10 (0.667); 0.325 → 5. Novelty, tension, coherence and resonance follow `oro_native`. `org_perm` per niche is a **fuzzy** draw held from the start (no organ data). The pressure weight 0.25 is **my choice** (native adds pressure directly). |
| **PrinciplesGate / AdaptOrDie** | AcceptHumanPain: > 0.99 → 0.9. RerouteFrustration: f > 0.6 → +0.3 f. InternalDiagnosticFirst: H < 0.3 turns commit into buffer. AdaptOrDie: 2 failures at the same niche force a re-seat | Pain: comparator at 15 → subtract down to 13. Reroute: comparator f ≥ 10 → adder +0.3 f. Diagnostic: torch on H < 5 blocks commit and routes it to buffer. AdaptOrDie: a fail **hopper** of capacity 2 reaches 15 → re-seat; a **sticky piston** empties the hopper and the fit is re-drawn. | Rules are faithful. TransparentTransmission, EnforceAutonomy and SpatialSafety (C#) are **unmapped**, because they test payload text and 3-D coordinates this circuit doesn't have. |
| **State reduction / parts** | K = 4 parts; each sees its own reduced copy | 4 parts. Each part's local state is a **fuzzy jitter** (±1, p 0.35) on its own corrected value, read back from the fixSyntax channel. | The jitter is the "drift" stand-in. p 0.35 is **my choice**. |
| **Nexus** | Registry (whole-system record), archive, telemetry, metrics | Registry = a **comparator self-loop sample-and-hold** per part, refreshed on the sync pulse unless the part is isolated. The sync clock is a torch + three 4-tick **repeaters** with an **observer**. Telemetry = the output lamps. Metrics = containers and piston counters. | The archive is not stored as records, only as counts. |
| **Relational delta** | delta = \|local − whole\|/whole + 0.1 if status differs | abs-diff comparators + 2 strength while the part is isolated (0.1 → 1.5 → 2), summed in a hopper adder | **Approximate:** absolute rather than relative gap. |
| **Coherence limit, isolate, recombine** | limit = max(0.05, 0.2 − 0.15·min(1, p/0.5)). If incoherent, isolate argmax delta; recombine the rest; `matchedWholeSystem` = all deltas < 0.2 | limit = 3 − 1 (pressure ≥ 5) − 1 (pressure ≥ 10), floor 1. incoherent = OR of (delta ≥ limit). Argmax = comparator ties with a priority order. A **comparator latch** holds the isolation until the next sync (reconcile). A **sticky piston** cuts that part off the fixSyntax channel and out of the recombine adder. A matched lamp = no delta ≥ 3. | The limit is a 3-step staircase, not linear (**approximate**). |
| **Sponge** | Absorbent intermediary: capacity (HardCap), permeability, membrane; report with and without it | A **hopper** (capacity 64) takes in every part's delta. Permeability = hopper drain, 1 item per 4 ticks (real hopper speed). Membrane = a hopper **lock** driven by a torch off the `sponge_on` lever. While not saturated it soaks 1 strength off every delta (subtract comparator). `--sponge off` flips the lever. | Capacity 64 and soak 1 are **my choices**. It saturates within the first few dozen ticks, so the on/off difference is small (seed 1: 75 vs 75 isolations; seed 3: 70 vs 72). |
| **fixSyntax** | Syntax/schema autocorrect; the "redstone torch" step clamps values and logs each fix | `FixSyntaxChannel`: each node's raw source goes through the torch autocorrect (non-number → 0, clamp 0–15, every fix counted). The corrected value then cascades **omnidirectionally** along all open links (−1 per hop). Pistons cut links. Nodes: 4 parts, Nexus, Genesis. | Its correction role is faithful. Its text and JSON repair of spec files is **unmapped** (no spec files here). |
| **Recursive loop** | isolate → reduce → process → reconcile → recombine | A ring of wires: recombined and corrected values → Nexus hold → delta → isolate latch → piston → recombine → the parts' next local values. All of it ticks at once. | — |

## Real redstone behaviour kept in

- **Torch burnout:** more than 8 toggles in 30 redstone ticks turns a torch off for 30 ticks. It happens about 90–130 times per 400-tick run, mostly in the fast isolate and Nexus loops. It is reported as-is, not suppressed.
- **Fuzzy re-resolve rate:** a fuzzy `?` re-resolves every 8 ticks. At every tick, most torches burned out and the circuit stalled, so I chose this rate to keep the circuit alive.
- **Dust:** each OR or wire hop costs 1 tick of latency in this simulator. Minecraft dust is instant within a tick, so this is a simplification.

## What fired (3 random runs, 400 ticks)

**Fired:**
- Oasis commit, buffer and recycle.
- AdaptOrDie re-seat.
- Isolation, 60–90 times per run.
- Dream-catcher repair, a few edges.
- The inversion test, which held 100% of ticks.

**Never fired:**
- **AcceptHumanPain:** S never reached 15.
- **RerouteFrustration:** frustration stayed under 10/15.
- **InternalDiagnosticFirst:** H never fell under 5.
- **The tension weight switch:** it needs H < 3, but H is floored at 3. That matches her `max(0.2, …)` rule, so under her own formula it cannot fire.

This matches the known gap that PrinciplesGate is wired but doesn't trigger at tested loads.

## Output

**Output encoding:** this is plumbing, not logic. When either output observer fires (on a change in the recombined total or the Levy pulse), `run.py` turns the current lamp strengths into one glyph. The length (20–110 characters) is drawn once by the fuzzy RNG, and output is hard-capped at 119 characters. The text is deliberately nonsense.

## Life chance (opt-in, `--life-chance`): `life_chance.py` + `life_chance.json`

This mode was added afterwards. `unified.py` and `redstone.py` are unchanged; `run.py` only gained the flag. The default path is byte-identical: all three default samples and their reports were re-checked.

### "Tracks"

The name follows the launch case study's usage. There, a track is the rail a run rides on: the "no-track" pad runs versus the evac-tube "track", the "in-track" side pulse, and a repeater as a later push on the same line.

Here, each component rides its own rail:
- **Tracks 1–160:** each fuzzy `?` gate gets its own independent entropy stream from `os.urandom` (`random.SystemRandom`, the same source as Python `secrets`). There is no shared seed and no shared stream.
- **Pacing:** each track keeps the fuzzy gate's repeater pacing, re-resolving every 8 ticks (two 4-tick repeaters).
- **Output length:** the run-level draw also moves onto a crypto stream.
- **Audit log:** every resolution on every track is logged as `[tick, strength]` to `out/life_chance_tracks_*.json`. Runs are auditable, not reproducible.

### Track 0, the origin: Caitlyn's draws, mapped by a fixed rule

| Her draw | Value | Becomes |
|---|---|---|
| coin | Heads | `track0_coin_lever` ON (Tails would be OFF, so no line is added) |
| 0.0–1.0 | 0.68419274 | probability of the track-0 life-chance fuzzy coin |
| d6 | 5 | the track-0 coin re-resolves every 5 ticks |
| 32-bit hex | 7F3A9C21 | track-0 id; coin phase = 0x7F3A9C21 mod 5 = 4 |
| 0–99 | 73 | 73 mod 16 = **9**: strength added onto every *coin* `?` gate |
| 1–100 | 42 | 42 mod 16 = **10**: strength floor added onto every *uniform* `?` gate |
| d20 | 17 | 17 mod 16 = **1**: strength floor added onto every *jitter* `?` gate (local drift) |

### Named tracks (raw symbolic input; no biological or genetic reading, no claims)

Both are stored verbatim in `life_chance.json` under `named_tracks`.

| Track | Verbatim | Rule | Strengths |
|---|---|---|---|
| `chanceBeckham` | "24 chanceBeckham 42" | numbers → n mod 16 | 8, 10 |
| `allele_combo` (label "Allele combo dna mRNA") | "wwwbcrcbwwcmaxmacberedaswepl" | letters a=0 … z=25 → mod 16 | 6 6 6 1 2 1 2 1 6 6 2 12 0 7 12 0 2 1 4 1 4 3 0 2 6 4 15 11 |

**Circuit: a redstone sequencer per named track.**
- A ring of 4-tick **repeaters** (2 stages for chanceBeckham, 28 for allele_combo) carries one 4-tick pulse from a **button**.
- Each stage gates a constant **dust** line of that step's strength (**subtract comparator** minus a **torch** NOT of the stage). The stages **OR** onto one output line, so the output steps through her sequence every 4 ticks and loops.
- The dust joint that starts the ring adds 1 tick per lap, so there is a 1-tick 0 between laps. That is real redstone timing, left in.

**Feed:**
- `chanceBeckham` ORs into the line sent to every **coin** `?` gate, next to track 0's strength 9.
- `allele_combo` ORs into the line sent to every **uniform** `?` gate, next to track 0's floor 10.
- Both pass only while track 0 is live (lever Heads AND the track-0 coin).

**Added gates:** 30 repeaters, 2 buttons, 30 comparators and torch/dust. A life-chance build totals 3,137 gates.

### Wiring

- **The live signal:** live = lever AND track-0 coin, built from torches and dust.
- **Three line strengths:** each is a constant dust line minus NOT(live), using a subtract comparator. So a line carries its strength only while live.
- **"Added to all":** each of the 160 fuzzy gates gets one block of dust that ORs its own track with the matching line. Every block that read the fuzzy gate now reads that dust. That is plain re-wiring, with no new logic.

**Added gates:** 1 lever, 1 fuzzy, 160 dust (one per fuzzy gate), 3 comparators and a few torches/dust. The total goes from 2,863 to about 3,034.

### Effect seen (one sample run, before the named tracks were added)

Arrivals rise sharply, because the track-0 line ORs onto the 0.5 `?` arrival coins about 68% of the time. Commit, buffer, recycle and re-seat counts were several times the default runs; isolations were similar (62). Torch burnouts rose to 250 (default runs: about 90–130), from the busier lines.

The same rules as before still never fired: AcceptHumanPain, RerouteFrustration, InternalDiagnosticFirst and the tension switch. The inversion test still held on every tick.

This is one run, and it can't be replayed. The effect sizes are illustrative only.

With the named tracks added, one run gave: commit 46, buffer 204, recycle 179, re-seat 171, isolations 75, torch burnouts 209. The inversion test held on every tick, and the same rules still never fired. Again, this is one run and can't be replayed.

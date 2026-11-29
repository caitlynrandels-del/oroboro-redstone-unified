# Reassessment of oroboro-redstone-unified (read-only)

The repo was not edited or pushed. All patches were applied from outside: `review.py` (runs and ablations) and `analyze.py` (statistics). Raw data is in `results.json`, printed output in `analysis.txt`.

- **Runs:** 590 in total (400 ticks each).
- **Sample sizes:** 50 seeds for default and for each life-chance variant; 30 for the burnout and sponge-off life-chance checks; 20 per arrival-probability level.
- **Statistics:** two-sided Mann-Whitney for unpaired comparisons; Wilcoxon for paired comparisons on the same seeds.
- **Sanity check:** the patched default reproduced the repo sample byte for byte.

Speculative modeling only. No clinical, biological or genetic claims.

## What matters / what doesn't

| Input | Effect | Evidence |
|---|---|---|
| Track 0 (her 7 draws, lever = Heads) | **Large** | arrival edges 48 → 543, colonize 4.8 → 85.4 (p ≈ 7e-18) |
| Per-gate crypto tracks (os.urandom) | **None detectable** | tracks with lever off vs default: all p > 0.08; track 0 on a seeded PRNG vs full: all p > 0.08 |
| chanceBeckham (24, 42 → 8, 10) | **Large, through an artifact** | removing it: arrivals 543 → 366, colonize 85 → 45 (p ≈ 1e-9) |
| allele_combo | **None detectable** | removing it: every metric p > 0.13 |
| Sponge | **Still negligible** | default, paired: all 50 seeds have identical event counts; isolations −0.42 (p 0.15) |

**Why chanceBeckham matters:** its 8 ↔ 10 alternation varies the strength on the coin line (always at least 9 from the 73 draw). The Dictator's observer fires on every strength change, so it creates extra "arrivals". The 73 → 9 strength works the same way: 9 against an arrival's 15 produces 9 ↔ 15 changes. The effect comes from the strength wobbling, not from what the values mean.

**Why allele_combo doesn't:** it is OR'd with the 42 → 10 floor on uniform draws. Only 4 of its 28 steps exceed 10.

## Earlier conclusions reassessed

- **Arrivals as the bottleneck: holds across conditions, with a caveat.**
  - colonize tracks arrivals with r = 0.875 (R² = 0.765, 450 runs). Adding burnouts raises R² only from 0.812 to 0.815.
  - Within fixed default runs, arrivals don't explain colonize (r = −0.16). The Oasis score does (S_max r = 0.43).
  - "Arrivals" here are rising edges of the 8-tick fuzzy coin, so they peak at p = 0.5: 16.6, 35.6, 48.7, 35.7 and 18.1 for p = 0.1–0.9.
  - Life chance also raises the conversion rate: colonize per arrival goes from 0.100 to 0.157 (track 0 alone: 0.174).
- **The four PrinciplesGate rules: three still never fire, one changed.**
  - Never fired in 590 runs: AcceptHumanPain (max S 14, needs 15), RerouteFrustration (max frustration 6, needs 10), and the tension switch (needs H < 3; H is floored at 3, so it can never fire).
  - **InternalDiagnosticFirst now fires:** the low-comfort condition was on for 188 ticks across 9 runs, all life-chance (pressure reached 11–15). It never fired in default runs.
  - AdaptOrDie re-seats fire in every run.
- **Sponge barely matters: holds.** With life chance on, only fail (p 0.04) and output length (p 0.02, a random crypto draw) reach p < 0.05, which is expected by chance across 8 tests.
- **Locked set / inversion: holds, but trivially.** It held on all ticks of all 590 runs. This can't fail by construction: XOR is unchanged under a global flip and both meshes share the repair latches. It is a consistency check, not a finding.
- **Torch burnout: partly drives behaviour, strongly so under life chance.**
  - Default with burnout off (paired): clear drops 15.6 → 11.2 (p 2e-6) and fail 30.5 → 28.6 (p 0.01); colonize is unchanged.
  - Life chance with burnout off: arrivals 543 → 193, colonize 85 → 26 (p ≈ 1e-12). About two-thirds of the life-chance effect needs burnout glitches.
- **New structural finding: the circuit runs in two halves.**
  - The relational half (Nexus, delta, isolation, sponge, fixSyntax) doesn't respond to the event/Oasis half.
  - In the arrival sweep, isolations (65.6), recombined total (2517.5) and sponge load were exactly identical for the same seed at every arrival probability.
  - Correlation of isolations with arrivals: r = 0.014. Life chance doesn't move isolations either (65.1 vs 65.6, p 0.84).
  - The only bridge is damper pressure, which stays near 0–3 in default runs.
- **Output structure: not pure randomness.**
  - Unigram entropy is 6.257 bits per character (max 6.285; a true-uniform control gave 6.269), but the character distribution is non-uniform (χ² p = 4e-5; control p = 0.46).
  - Strong sequential structure: P(next glyph = previous + 1) is 0.120 in default and 0.035 with life chance, against 0.013 for uniform. That produces runs like "DEGHJ" and "ghij".
  - Cause: the glyph formula adds the tick number, and most probes don't change between output ticks.

## Caveats

- Sample sizes are 20–50 per condition. Several tests run in parallel, so p ≈ 0.01–0.05 is weak evidence.
- Life-chance runs can't be replayed (os.urandom). The seed only places fuzzy phases.
- "Track 0 only" was emulated by putting every draw on one seeded PRNG; "tracks only" by switching the track-0 lever off. Both are outside patches, not repo features.
- All metrics are circuit bookkeeping (event counts and strengths), not measurements of anything.

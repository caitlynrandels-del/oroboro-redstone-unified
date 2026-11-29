#!/usr/bin/env python3
"""Run the unified redstone Oroboro circuit and print a random nonsense stream (<120 chars).

  python3 run.py                 # fresh randomness every run
  python3 run.py --seed 7        # repeatable
  python3 run.py --report        # also print gate inventory and what fired
  python3 run.py --sponge off    # sponge lever off (report with and without)
  python3 run.py --life-chance   # her draws as track 0 + every fuzzy gate on its own crypto track
Speculative modeling only. No clinical, biological or engineering claims.
"""
import argparse, json, os, sys
from unified import build, K
from redstone import Torch, Fuzzy, StickyPiston, Container

GLYPHS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789?!~*^%&#@+=<>;:."


def run(seed, ticks=400, sponge=True, life_chance=False):
    if life_chance:
        import life_chance as LC          # opt-in only; default path below is unchanged
        c = LC.build(seed, sponge)
    else:
        c = build(seed, sponge)
    w, L, P = c.w, c.parts["lamps"], c.parts
    stream, fired = [], dict(commit=0, buffer=0, recycle=0, reseat=0, accept_human_pain=0, reroute_frustration=0, lowH=0, tension_mode=0,
                             incoherent=0, inversion_fail=0, matched_ticks=0)
    length_draw = None
    for _ in range(ticks):
        w.step()
        o = w.out
        if w.tick == 1:
            length_draw = 20 + 6 * w.rng.randint(0, 15)        # the fuzzy '?' picks the length (20..110)
        if w.tick < 20:
            continue                                           # let the torch chains settle
        for i in range(K):
            fired["commit"] += o[P["events"]["colonize"][i].id] > 0
            fired["buffer"] += o[P["events"]["fail"][i].id] > 0
            fired["recycle"] += o[P["events"]["clear"][i].id] > 0
            fired["reseat"] += o[P["reseat"][i].id] > 0
            fired["accept_human_pain"] += o[P["pains"][i].id] > 0
            fired["reroute_frustration"] += o[P["reroutes"][i].id] > 0
        fired["lowH"] += o[P["lowH"].id] > 0
        fired["tension_mode"] += o[P["tension_mode"].id] > 0
        fired["incoherent"] += o[P["incoherent"].id] > 0
        fired["inversion_fail"] += o[L["inversion"].id] == 0
        fired["matched_ticks"] += o[L["matched"].id] > 0
        if o[L["change"].id] and len(stream) < length_draw:
            s = [o[x.id] for x in L["S"]]
            idx = (o[L["observable"].id] * 11 + o[L["pulse"].id] * 7 + o[L["pressure"].id] * 13 + o[L["bus"].id] * 3
                   + s[0] + 2 * s[1] + 3 * s[2] + 5 * s[3] + o[L["frust"].id] + 17 * o[L["sponge"].id] + w.tick)
            stream.append(GLYPHS[idx % len(GLYPHS)])
    text = "".join(stream)[:119]
    gates = w.gates
    report = dict(
        seed=seed, ticks=ticks, sponge=sponge, chars=len(text), inventory=w.inventory(), total_gates=len(gates),
        mesh_nodes=P["n_nodes"], mesh_edges=P["n_edges"], fired=fired,
        isolations=sum(p.extensions for p in P["pistons"]),
        fixsyntax_corrections=P["channel"].corrections,
        torch_burnouts=sum(g.burnouts for g in gates if isinstance(g, Torch)),
        fuzzy_resolutions=sum(g.resolutions for g in gates if isinstance(g, Fuzzy)),
        chronicle_entries=int(P["chronicle"].items), critical_entries=int(P["anon_log"].items),
        levy_total=int(P["levy_total"].items), sponge_items_end=P["sponge_box"].items,
        sponge_saturations=P["sponge_box"].saturations,
        dream_catcher_repaired_edges_end=sum(1 for r in P["repairs"] if w.out[r.id] > 0),
        locked_edges_end_strength=w.out[P["locked"].id],
    )
    if life_chance:
        report["life_chance_tracks"] = c.parts["life_chance"]["n_tracks"]
        report["life_chance_log"] = LC.write_log(c, seed, text)
    return text, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--ticks", type=int, default=400)
    ap.add_argument("--sponge", choices=["on", "off"], default="on")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--life-chance", action="store_true",
                    help="track 0 = Caitlyn's life_chance.json draws added to all; every fuzzy gate on its own os.urandom track")
    a = ap.parse_args()
    seed = a.seed if a.seed is not None else int.from_bytes(os.urandom(4), "big")
    text, rep = run(seed, a.ticks, a.sponge == "on", a.life_chance)
    print(text)
    if a.life_chance and not a.report:
        print(f"[life chance] {rep['life_chance_tracks']} tracks logged to {os.path.relpath(rep['life_chance_log'])}", file=sys.stderr)
    if a.report:
        print(json.dumps(rep, indent=1), file=sys.stderr)


if __name__ == "__main__":
    main()

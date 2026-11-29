"""Read-only reassessment of oroboro-redstone-unified. Imports the repo, patches from OUTSIDE.
Never writes into the repo (life-chance logs are redirected here)."""
import sys, os, json, random, types, copy, math
from multiprocessing import Pool
REPO = "/workspace/oroboro-redstone-unified"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
sys.dont_write_bytecode = True
import redstone, unified, run as RUN, life_chance as LC
from redstone import Torch, Fuzzy

ORIG_TORCH_STEP = Torch.step
ORIG_PUT = LC.put_on_track
ORIG_RULE = LC.rule
ORIG_LOAD = LC.load
ORIG_UBUILD = unified.build
ORIG_LCBUILD = LC.build


def torch_step_noburn(self, prev):
    return 0 if redstone._s(prev, self.inp) > 0 else redstone.MAX


def attach_metrics(c, M):
    w = c.w; P = c.parts; L = P["lamps"]
    orig = w.step
    def step():
        orig()
        if w.tick < 20:
            return
        o = w.out
        M["ticks"] += 1
        for i in range(4):
            M["arrivals"] += o[P["events"]["detach"][i].id] > 0
            M["colonize"] += o[P["events"]["colonize"][i].id] > 0
            M["fail"] += o[P["events"]["fail"][i].id] > 0
            M["clear"] += o[P["events"]["clear"][i].id] > 0
            M["exit"] += o[P["events"]["exit"][i].id] > 0
            M["S_sum"] += o[L["S"][i].id]
        M["observable_sum"] += o[L["observable"].id]
        M["pressure_sum"] += o[L["pressure"].id]
        M["sponge_sum"] += o[L["sponge"].id]
        M["frust_sum"] += o[L["frust"].id]
        M["frust_max"] = max(M["frust_max"], o[L["frust"].id])
        M["S_max"] = max(M["S_max"], max(o[x.id] for x in L["S"]))
        M["pressure_max"] = max(M["pressure_max"], o[L["pressure"].id])
        M["H_min"] = min(M["H_min"], 15 - o[L["pressure"].id] if o[L["pressure"].id] < 12 else 3)
    w.step = step


def one(job):
    cond, seed, opts = job
    M = dict(ticks=0, arrivals=0, colonize=0, fail=0, clear=0, exit=0, S_sum=0, observable_sum=0, pressure_sum=0,
             sponge_sum=0, frust_sum=0, frust_max=0, S_max=0, pressure_max=0, H_min=15)
    Torch.step = torch_step_noburn if opts.get("noburn") else ORIG_TORCH_STEP
    LC.write_log = lambda c, s, t, outdir=None: os.devnull          # never write into the repo
    # --- life-chance ablations ---
    draws = copy.deepcopy(ORIG_LOAD())
    for k in opts.get("drop_named", []):
        draws.get("named_tracks", {}).pop(k, None)
    LC.load = lambda path=None, _d=draws: copy.deepcopy(_d)
    if opts.get("lever_off"):
        LC.rule = lambda d: dict(ORIG_RULE(d), lever_on=False)
    else:
        LC.rule = ORIG_RULE
    if opts.get("no_crypto"):
        # track 0 only: per-gate tracks not railed; every draw from one seeded PRNG (the default world rng)
        rngs = {}
        def put(f, track_id, log, _seed=seed):
            if track_id == 0:
                f.world = LC._Rail(f.world); f.world.rng = random.Random(_seed ^ 0xA5A5)
            f.track_id = track_id
        LC.put_on_track = put
        shim = types.SimpleNamespace(SystemRandom=lambda _s=seed: random.Random(_s), Random=random.Random)
        LC.random = shim
    else:
        LC.put_on_track = ORIG_PUT
        LC.random = random
    p_arr = opts.get("arrive_p")
    def ub(s, sponge=True):
        c = ORIG_UBUILD(s, sponge)
        if p_arr is not None:
            for g in c.w.gates:
                if isinstance(g, Fuzzy) and g.name.startswith("arrive"):
                    g.p = p_arr
        attach_metrics(c, M) if not opts.get("lc") else None
        return c
    def lb(s, sponge=True, draws=None):
        c = ORIG_LCBUILD(s, sponge, draws)
        attach_metrics(c, M)
        return c
    unified.build = ub; RUN.build = ub; LC.build_unified = ORIG_UBUILD
    LC.build = lb
    if p_arr is not None and opts.get("lc"):
        def ub2(s, sponge=True):
            c = ORIG_UBUILD(s, sponge)
            for g in c.w.gates:
                if isinstance(g, Fuzzy) and g.name.startswith("arrive"):
                    g.p = p_arr
            return c
        LC.build_unified = ub2
    text, rep = RUN.run(seed, 400, opts.get("sponge", True), bool(opts.get("lc")))
    rep.pop("life_chance_log", None)
    return dict(cond=cond, seed=seed, text=text, rep=rep, m=M)


def jobs():
    J = []
    rs = random.Random(20261128)
    seeds = [rs.randrange(2**32) for _ in range(50)]
    for s in seeds:
        J.append(("default", s, {}))
        J.append(("default_sponge_off", s, {"sponge": False}))
        J.append(("lc_full", s, {"lc": 1}))
        J.append(("lc_track0_only", s, {"lc": 1, "no_crypto": 1}))
        J.append(("lc_tracks_only", s, {"lc": 1, "lever_off": 1}))
        J.append(("lc_no_chanceBeckham", s, {"lc": 1, "drop_named": ["chanceBeckham"]}))
        J.append(("lc_no_allele", s, {"lc": 1, "drop_named": ["allele_combo"]}))
        J.append(("lc_no_named", s, {"lc": 1, "drop_named": ["chanceBeckham", "allele_combo"]}))
    for s in seeds[:30]:
        J.append(("lc_sponge_off", s, {"lc": 1, "sponge": False}))
        J.append(("default_noburn", s, {"noburn": 1}))
        J.append(("lc_noburn", s, {"lc": 1, "noburn": 1}))
    for p in (0.1, 0.25, 0.5, 0.75, 0.9):
        for s in seeds[:20]:
            J.append((f"arrive_p{p}", s, {"arrive_p": p}))
    return J


if __name__ == "__main__":
    J = jobs()
    with Pool(8, maxtasksperchild=20) as pool:
        res = pool.map(one, J, chunksize=4)
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"))
    print(len(res), "runs")

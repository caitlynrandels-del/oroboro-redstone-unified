"""life_chance.py - opt-in 'life chance' input on its own TRACKS, added to ALL fuzzy gates.

Opt-in only (`python3 run.py --life-chance`). unified.py and redstone.py are not
modified; the circuit is built exactly as normal and then:

TRACKS - "completely random yet entirely individual"
  Every fuzzy '?' gate becomes its own track: an independent stream of draws taken
  from the operating system's cryptographic source (random.SystemRandom = os.urandom,
  the same source as Python `secrets`). No track shares a seed or a stream with any
  other, and nothing is seeded, so a life-chance run can be AUDITED (every draw is
  logged to out/) but NOT reproduced. A track keeps the fuzzy gate's repeater pacing:
  it re-resolves every 8 redstone ticks (two 4-tick repeaters).
  'Track' follows the launch case study's usage: the rail a run rides on (her
  "no-track" vs "track"/evac-tube runs, "in-track" side pulse, repeater = a later push
  on the same line). Here each component rides its own rail.

TRACK 0 - the origin: Caitlyn's own 7 draws (life_chance.json), used as-is:
  coin Heads         -> life_chance lever ON (Tails would be OFF = no added line)
  0.0-1.0 0.68419274 -> probability of the track-0 life-chance coin
  d6 5               -> the track-0 coin re-resolves every 5 ticks
  hex32 7F3A9C21     -> track-0 coin phase = 0x7F3A9C21 mod 5 = 4, and the track-0 id
  0-99 73            -> 73 mod 16 = 9: strength track 0 adds onto every coin '?' track
  1-100 42           -> 42 mod 16 = 10: strength floor track 0 adds onto every uniform '?' track
  d20 17             -> 17 mod 16 = 1: strength floor track 0 adds onto every jitter '?' track
  Track 0's added line passes only while the lever is ON and the track-0 coin is ON
  (lever + torch AND). The track-0 coin's own flips also come from os.urandom.
  The line is OR'd onto each fuzzy gate with one block of dust, and every block that
  read that fuzzy gate now reads the dust instead. That is the "added to all".
Only redstone primitives are used: lever, dust, comparator, torch, fuzzy.
Speculative modeling only. No clinical, biological or engineering claims.
"""
import json, os, random, time
from redstone import Lever, Dust, Fuzzy, Container, FixSyntaxChannel
from unified import build as build_unified

HERE = os.path.dirname(os.path.abspath(__file__))


def load(path=None):
    with open(path or os.path.join(HERE, "life_chance.json")) as f:
        return json.load(f)


def crypto_seed():
    """Only used to place the build (fuzzy phases) when no --seed is given; os.urandom."""
    return int.from_bytes(os.urandom(4), "big")


def rule(draws):
    hx = int(draws["hex32"], 16)
    period = int(draws["d6"])
    return dict(
        track0_id=draws["hex32"],
        lever_on=str(draws["coin"]).strip().lower() == "heads",
        p=float(draws["draw_0_to_1"]),
        period=period,
        phase=hx % period,
        coin_strength=int(draws["draw_0_to_99"]) % 16,
        uniform_floor=int(draws["draw_1_to_100"]) % 16,
        jitter_floor=int(draws["d20"]) % 16,
    )


class _Rail:
    """The track a fuzzy gate rides: the world's clock plus the track's OWN entropy stream."""
    def __init__(self, world):
        self._world = world
        self.rng = random.SystemRandom()      # os.urandom; unseedable, per track

    @property
    def tick(self):
        return self._world.tick


def put_on_track(f, track_id, log):
    """Give fuzzy gate f its own rail and log every resolution (wiring + bookkeeping only)."""
    f.world = _Rail(f.world)
    f.track_id = track_id
    rec = dict(track=track_id, gate=f.name or f"fuzzy#{f.id}", mode=f.mode, p=f.p,
               period=getattr(f, "PERIOD", 8), entropy="os.urandom (random.SystemRandom)", draws=[])
    log.append(rec)
    orig_step = f.step

    def step(prev, _orig=orig_step, _f=f, _rec=rec):
        n = _f.resolutions
        v = _orig(prev)
        if _f.resolutions != n:
            _rec["draws"].append([_f.world.tick, v])
        return v
    f.step = step


def _rewire(world, old, new, skip):
    """Every block that read `old` now reads `new` (plain wiring; no logic added)."""
    for g in world.gates:
        if g is new or g in skip:
            continue
        for attr in ("inputs", "rear", "side"):
            lst = getattr(g, attr, None)
            if isinstance(lst, list):
                for i, x in enumerate(lst):
                    if x is old:
                        lst[i] = new
        for attr in ("inp", "lock", "flush", "watch"):
            if getattr(g, attr, None) is old:
                setattr(g, attr, new)
        if isinstance(g, Container):
            g.feeds = [(new if s is old else s, w, b) for s, w, b in g.feeds]
        if isinstance(g, FixSyntaxChannel):
            g.nodes = [(n, new if s is old else s, p) for n, s, p in g.nodes]


def build(seed, sponge=True, draws=None):
    draws = draws or load()
    R = rule(draws)
    c = build_unified(seed, sponge)
    w = c.w
    w.rng = random.SystemRandom()          # run-level draws (output length) on their own crypto track too
    fuzzies = [g for g in w.gates if isinstance(g, Fuzzy)]
    log = []
    # ---- track 0: the origin, her draws ----
    lever = c.g("life_chance", Lever(w, R["lever_on"], "track0_coin_lever"))
    coin = c.g("life_chance", Fuzzy(w, "coin", R["p"], name="track0_life_chance?"))
    coin.PERIOD, coin.phase = R["period"], R["phase"]
    put_on_track(coin, 0, log)
    live = c.AND([lever, coin], "life_chance")
    off = c.NOT(live, "life_chance")
    lines = {
        "coin": c.sub(c.const(R["coin_strength"], "life_chance"), off, "life_chance"),
        "uniform": c.sub(c.const(R["uniform_floor"], "life_chance"), off, "life_chance"),
        "jitter": c.sub(c.const(R["jitter_floor"], "life_chance"), off, "life_chance"),
    }
    # ---- tracks 1..N: one per fuzzy gate, each its own crypto stream, each fed track 0 ----
    added = []
    for k, f in enumerate(fuzzies, start=1):
        put_on_track(f, k, log)
        mix = c.g("life_chance", Dust(w, [f, lines[f.mode]], 0, f"track{k}+origin"))
        added.append(mix)
        _rewire(w, f, mix, skip=set(added))
    c.parts["life_chance"] = dict(rule=R, draws=draws, tracks=log, n_tracks=len(log))
    return c


def write_log(c, seed, text, outdir=None):
    """Audit log of every track's draws. Returns the path."""
    outdir = outdir or os.path.join(HERE, "out")
    os.makedirs(outdir, exist_ok=True)
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + "-" + os.urandom(3).hex()
    path = os.path.join(outdir, f"life_chance_tracks_{stamp}.json")
    lc = c.parts["life_chance"]
    with open(path, "w") as f:
        json.dump(dict(
            note="Life-chance run. Draws are from os.urandom and cannot be reproduced; this file is the audit record.",
            output=text, build_seed=seed, track0_origin_draws=lc["draws"], track0_rule=lc["rule"],
            n_tracks=lc["n_tracks"], n_draws=sum(len(t["draws"]) for t in lc["tracks"]),
            tracks=lc["tracks"]), f, separators=(",", ":"))
    return path

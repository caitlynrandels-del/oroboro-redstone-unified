"""unified.py - ONE coherent circuit combining the Oroboro hub components, wired only
from the primitives in redstone.py. See MAPPING.md for which original code each
sub-circuit represents. Speculative modeling only; no clinical, biological or
engineering claims.
"""
from redstone import (World, Lever, Button, Dust, Torch, Repeater, Comparator, Observer,
                      StickyPiston, Container, Lamp, Fuzzy, FixSyntaxChannel, Tap, MAX)

K = 4            # parts / niches (oro_native default K=4)
HOOP_N = 8       # oro_mesh build_system_mesh hoop_n=8
CIRC_N = 8       # circulation_nodes=8
# Levy weights, oro_native params.json levy_weights (already 0..15 integers)
LEVY_W = dict(clear=1, detach=7, fail=2, colonize=14, exit=4)


class Circuit:
    def __init__(self, seed, sponge=True):
        self.w = w = World(seed)
        self.groups = {}
        # ---- the launcher's role: one master lever powers the whole build (oro "run") ----
        self.launcher = Lever(w, True, "launcher_power")
        self._const = {}

    # ---------- wiring helpers: every helper is ONLY redstone parts ----------
    def g(self, group, gate):
        self.groups.setdefault(group, []).append(gate)
        return gate

    def const(self, k, grp="constants"):
        """Constant strength k: launcher lever -> dust line (15-k) blocks long."""
        if k not in self._const:
            self._const[k] = self.g(grp, Dust(self.w, [self.launcher], MAX - k, f"const{k}"))
        return self._const[k]

    def NOT(self, a, grp):
        return self.g(grp, Torch(self.w, a))

    def OR(self, items, grp):
        return self.g(grp, Dust(self.w, items, 0))

    def AND(self, items, grp):
        return self.NOT(self.OR([self.NOT(a, grp) for a in items], grp), grp)

    def sub(self, a, b, grp):
        return self.g(grp, Comparator(self.w, a, b, "subtract"))

    def ge(self, a, k, grp):
        """comparator compare mode against a constant: a if a >= k else 0."""
        return self.g(grp, Comparator(self.w, a, self.const(k), "compare"))

    def ge_sig(self, a, b, grp):
        return self.g(grp, Comparator(self.w, a, b, "compare"))

    def absdiff(self, a, b, grp):
        return self.OR([self.sub(a, b, grp), self.sub(b, a, grp)], grp)

    def gated(self, a, en, grp):
        """analog AND: a passes when en is on (comparator subtracting NOT en)."""
        return self.sub(a, self.NOT(en, grp), grp)

    def adder(self, feeds, cap, grp, name=""):
        """analog sum: dropper-flushed hopper read by a comparator (instant container)."""
        return self.g(grp, Container(self.w, feeds, cap, instant=True, name=name))

    def hold(self, sig, en, grp):
        """sample-and-hold memory: one comparator feeding itself (out = max(self, new) - clear).
        `en` clears it through one dust block, and the gated sample lands the tick after."""
        new = self.gated(sig, en, grp)
        clr = self.g(grp, Dust(self.w, [en], 0))
        mem = self.g(grp, Comparator(self.w, [new], [clr], "subtract"))
        mem.rear.append(mem)
        return mem

    def latch(self, set_, reset, grp):
        """RS latch: one comparator feeding itself, out = max(self, set) - reset."""
        mem = self.g(grp, Comparator(self.w, [set_], [reset], "subtract"))
        mem.rear.append(mem)
        return mem

def build(seed, sponge=True):
    c = Circuit(seed, sponge)
    w = c.w
    one = c.const(1)

    # ===== Genesis: origin lever (foundational weight = full strength 15) =====
    genesis = c.g("genesis", Lever(w, True, "genesis_origin"))
    genesis_mirror = c.g("delta_reconcile", Torch(w, genesis, "genesis_inverted"))
    epi_origin = c.const(8)          # Genesis.epi_origin 0.5 -> 7.5 -> 8

    # ===== NaCl polarity mesh with dream-catcher niches (topology of oro_mesh.build_system_mesh) =====
    nodes = ["genesis"] + [f"circ{i}" for i in range(CIRC_N)]
    edges = [("genesis", "circ0", None)]
    edges += [(f"circ{i}", f"circ{(i+1)%CIRC_N}", None) for i in range(CIRC_N)]
    for o in range(K):
        org, hub = f"organ{o}", f"hub{o}"
        hoops = [f"hoop{o}_{i}" for i in range(HOOP_N)]
        nodes += [org, hub] + hoops
        edges.append((org, hub, o))
        edges += [(hub, h, o) for h in hoops]
        edges += [(hoops[i], hoops[(i+1) % HOOP_N], o) for i in range(HOOP_N)]
        edges += [(hub, f"circ{o%CIRC_N}", None), (hoops[0], f"circ{(o+1)%CIRC_N}", None)]
        edges.append((f"circ{o%CIRC_N}", hoops[0], None))
    # BFS from Genesis = a chain of torches (each node inverts its BFS parent)
    adj = {n: [] for n in nodes}
    for a, b, _ in edges:
        adj[a].append(b); adj[b].append(a)
    parent, order, q = {"genesis": None}, ["genesis"], ["genesis"]
    while q:
        u = q.pop(0)
        for v in adj[u]:
            if v not in parent:
                parent[v] = u; order.append(v); q.append(v)

    def charge_net(root, grp):
        net = {"genesis": root}
        for n in order[1:]:
            net[n] = c.g(grp, Torch(w, net[parent[n]], f"{grp}:{n}"))
        return net

    charge = charge_net(genesis, "nacl_mesh")
    charge_inv = charge_net(genesis_mirror, "delta_reconcile")

    # ===== Dictator inputs: arrivals per part are the fuzzy '?' =====
    arrive = [c.g("dictator", Fuzzy(w, "coin", 0.5, name=f"arrive{i}")) for i in range(K)]
    dictate = [c.g("dictator", Observer(w, arrive[i], f"dictator{i}")) for i in range(K)]
    arrive_p = [c.AND([arrive[i], dictate[i]], "dictator") for i in range(K)]   # rising edge = one entry

    # ===== Homeostasis / damper (pressure is a leaky hopper; created now, fed later) =====
    pressure = c.g("damper", Container(w, [], 64, drain=1, drain_every=1, name="pressure"))
    H = c.OR([c.sub(c.const(15), pressure, "homeostasis"), c.const(3)], "homeostasis")  # max(0.2, 1 - load)
    lowH = c.NOT(c.ge(H, 5, "principles"), "principles")      # comfort < 0.3
    tension_mode = c.NOT(c.ge(H, 3, "oasis"), "oasis")         # 1 - H > 0.8

    # ===== frustration fraction (needed by PrinciplesGate), mesh locks =====
    repairs_set, edge_lock = [], []
    frust = c.g("nacl_mesh", Container(w, [], len(edges), instant=True, name="frustrated_edges"))
    locked_cnt = c.g("nacl_mesh", Container(w, [], len(edges), instant=True, name="locked_edges"))
    locked_cnt_inv = c.g("delta_reconcile", Container(w, [], len(edges), instant=True, name="locked_edges_inverted"))

    # ===== parts: state reduction + Oasis + PrinciplesGate per part =====
    clock_t = c.g("nexus_clock", Torch(w, None, "clock_torch"))
    r1 = c.g("nexus_clock", Repeater(w, clock_t, 4)); r2 = c.g("nexus_clock", Repeater(w, r1, 4))
    r3 = c.g("nexus_clock", Repeater(w, r2, 4))
    start = c.g("nexus_clock", Button(w, (0,), 10, "start_button"))
    clock_t.inp = c.OR([r3, start], "nexus_clock")
    sync = c.g("nexus_clock", Observer(w, r3, "sync_observer"))     # reconcile pulse

    channel = c.g("fixsyntax", FixSyntaxChannel(w))
    epi, fit, S_final = [], [], []
    commit, buffer_, recycle = [], [], []
    local_raw, local, whole, delta, pistons, iso_latch = [], [], [], [], [], []
    events = {k: [] for k in LEVY_W}
    heat, fails = [], []

    epi_src = [c.g("oasis", Fuzzy(w, "uniform", name=f"epi_draw{i}")) for i in range(K)]
    fit_src = [c.g("oasis", Fuzzy(w, "uniform", name=f"fit_draw{i}")) for i in range(K)]
    perm = [c.hold(c.g("oasis", Fuzzy(w, "uniform", name=f"org_perm{i}")), start, "oasis") for i in range(K)]
    reseat = []
    pains, reroutes = [], []
    for i in range(K):
        fails.append(c.g("principles", Container(w, [], 2, name=f"fails{i}")))
        reseat.append(c.ge(fails[i], 15, "principles"))                       # AdaptOrDie: failed 2x here
        fails[i].flush = c.g("principles", StickyPiston(w, reseat[i], f"reseat_piston{i}"))
        epi.append(c.hold(epi_src[i], arrive_p[i], "oasis"))
        fit.append(c.hold(fit_src[i], c.OR([arrive_p[i], reseat[i]], "principles"), "oasis"))
    mean_epi = c.adder([(e, 0.25, False) for e in epi], 15, "oasis", "mean_epi")

    for i in range(K):
        grp = "oasis"
        nov = c.adder([(c.absdiff(epi[i], mean_epi, grp), 2, False)], 15, grp, f"novelty{i}")
        ten = c.sub(c.const(15), c.absdiff(fit[i], H, grp), grp)
        coh = c.adder([(fit[i], 0.5, False), (perm[i], 0.5, False)], 15, grp, f"coherence{i}")
        res = c.sub(c.const(15), c.adder([(c.absdiff(epi[i], epi_origin, grp), 2, False)], 15, grp), grp)
        s_norm = c.adder([(nov, .30, False), (ten, .25, False), (coh, .25, False), (res, .20, False)], 15, grp, f"S{i}")
        s_tens = c.adder([(nov, .50, False), (ten, .25, False), (coh, .10, False), (res, .20, False)], 15, grp, f"S_tension{i}")
        S = c.OR([c.gated(s_norm, c.NOT(tension_mode, grp), grp), c.gated(s_tens, tension_mode, grp)], grp)
        # PrinciplesGate.apply_score: AcceptHumanPain (15 -> 13) then RerouteFrustration (f>0.6: +0.3 f)
        g2 = "principles"
        pain = c.ge(S, 15, g2)
        S1 = c.sub(S, c.sub(pain, c.const(13), g2), g2)
        rr = c.ge(frust, 10, g2)
        boost = c.gated(frust, rr, g2)
        pains.append(pain); reroutes.append(rr)
        S2 = c.adder([(S1, 1, False), (boost, 0.3, False)], 15, g2, f"S_principled{i}")
        S_final.append(S2)
        # Oasis decide: threshold 0.65 (-> 10) breathes with damper pressure; buffer at half
        thr = c.adder([(c.const(10), 1, False), (pressure, 0.25, False)], 15, grp, f"thr{i}")
        thr_half = c.adder([(thr, 0.5, False)], 15, grp)
        cm = c.ge_sig(S2, thr, grp)
        bf = c.AND([c.ge_sig(S2, thr_half, grp), c.NOT(cm, grp)], grp)
        # InternalDiagnosticFirst: comfort < 0.3 -> commit becomes buffer
        cm_f = c.AND([cm, c.NOT(lowH, g2)], g2)
        bf_f = c.OR([bf, c.AND([cm, lowH], g2)], g2)
        rc = c.NOT(c.OR([cm_f, bf_f], grp), grp)
        commit.append(cm_f); buffer_.append(bf_f); recycle.append(rc)
        # events -> Dictator stream
        events["detach"].append(arrive_p[i])
        events["colonize"].append(c.AND([arrive_p[i], cm_f], "dictator"))
        events["fail"].append(c.AND([arrive_p[i], bf_f], "dictator"))
        events["clear"].append(c.AND([arrive_p[i], rc], "dictator"))
        events["exit"].append(c.AND([events["fail"][i], c.g("dictator", Fuzzy(w, "coin", 0.5, name=f"exit?{i}"))], "dictator"))
        fails[i].add_feed(events["fail"][i], 1, True)
        heat.append(c.g("dream_catcher", Container(w, [(events[k][i], 1, True) for k in ("fail", "colonize", "exit")],
                                                    8, drain=1, drain_every=7, name=f"heat{i}")))

    # ===== Transcriber + Levy =====
    all_ev = [(g, 1, True) for k in LEVY_W for g in events[k]]
    chronicle = c.g("transcriber", Container(w, all_ev, 4096, name="chronicles"))
    critical = [c.OR([events["colonize"][i], events["exit"][i]], "transcriber") for i in range(K)]
    anon_log = c.g("transcriber", Container(w, [(x, 1, True) for x in critical], 4096, name="anonymous_log"))
    levy_feeds = [(g, LEVY_W[k], True) for k in LEVY_W for g in events[k]]
    pulse = c.adder(levy_feeds, 84, "levy", "levy_pulse")
    levy_total = c.g("levy", Container(w, levy_feeds, 100000, name="levy_total"))
    spike = c.sub(pulse, c.const(7), "damper")            # rest load
    pressure.add_feed(spike, 1, False)

    # ===== coherence limit: 0.2 (-> 3) tightened by pressure, floor 0.05 (-> 1) =====
    t1 = c.gated(one, c.ge(pressure, 5, "damper"), "damper")
    t2 = c.gated(one, c.ge(pressure, 10, "damper"), "damper")
    limit = c.OR([c.sub(c.sub(c.const(3), t1, "damper"), t2, "damper"), one], "damper")

    # ===== sponge: hopper with capacity (HardCap), permeability (drain), membrane (lock) =====
    sponge_on = c.g("sponge", Lever(w, sponge, "sponge_on"))
    membrane_closed = c.NOT(sponge_on, "sponge")
    sponge_box = c.g("sponge", Container(w, [], 64, drain=1, drain_every=4, lock=membrane_closed, name="sponge"))
    absorb = c.gated(c.sub(one, c.ge(sponge_box, 15, "sponge"), "sponge"), sponge_on, "sponge")

    # ===== parts on the fixSyntax channel; Nexus registry; delta; isolate =====
    for i in range(K):
        grp = "relational_sim"
        jit = c.g(grp, Fuzzy(w, "jitter", 0.35, None, f"local_drift?{i}"))
        local_raw.append(jit)
        iso_set = c.g("isolate", Dust(w, [], 0))       # patched below
        latch = c.latch(iso_set, sync, "isolate")
        iso_latch.append(latch)
        piston = c.g("isolate", StickyPiston(w, latch, f"isolate_piston{i}"))
        pistons.append(piston)
        channel.add_node(f"part{i}", jit, piston)
        loc = c.g("fixsyntax", Tap(w, channel, f"part{i}", "corrected", f"local{i}"))
        jit.inp = loc
        local.append(loc)
        reg = c.hold(loc, c.AND([sync, c.NOT(piston, "nexus")], "nexus"), "nexus")   # Nexus whole-system record
        whole.append(reg)
        d = c.adder([(c.absdiff(loc, reg, grp), 1, False), (piston, 2 / MAX, False)], 15, grp, f"delta{i}")
        sponge_box.add_feed(d, 1, False)
        delta.append(c.sub(d, absorb, "sponge"))
    seed_part = c.g("relational_sim", Dust(w, [c.const(8)], 0))
    for i in range(K):    # seed every part's local copy at mid strength on start
        local_raw[i].inp = c.OR([local[i], c.gated(seed_part, start, "relational_sim")], "relational_sim")
    channel.add_node("nexus", c.const(0))
    channel.add_node("genesis", genesis)
    channel.link_all()

    incoh = [c.ge_sig(delta[i], limit, "isolate") for i in range(K)]
    incoherent = c.OR(incoh, "isolate")
    for i in range(K):
        conds = [incoherent, incoh[i]]
        for j in range(K):
            if j == i:
                continue
            if j < i:
                conds.append(c.sub(delta[i], delta[j], "isolate"))          # strictly larger
            else:
                conds.append(c.NOT(c.sub(delta[j], delta[i], "isolate"), "isolate"))   # not smaller
        iso_latch[i].rear[0].inputs.append(c.AND(conds, "isolate"))
    kept = [c.gated(local[i], c.NOT(pistons[i], "recombine"), "recombine") for i in range(K)]
    observable = c.adder([(x, 1, False) for x in kept], 60, "recombine", "observable_total")
    matched = c.NOT(c.OR([c.ge(delta[i], 3, "recombine") for i in range(K)], "recombine"), "recombine")

    # ===== mesh lock: XOR(charges) OR dream-catcher repair latch =====
    for ei, (a, b, o) in enumerate(edges):
        x = c.absdiff(charge[a], charge[b], "nacl_mesh")
        xi = c.absdiff(charge_inv[a], charge_inv[b], "delta_reconcile")
        rep = None
        if o is not None:
            grp = "dream_catcher"
            window = c.AND([c.ge(heat[o], 3, grp), c.NOT(c.ge(heat[o], 13, grp), grp)], grp)  # melt 0.15-0.85
            frustrated = c.NOT(x, grp)
            setr = c.AND([window, frustrated, c.g(grp, Fuzzy(w, "coin", 0.08 / HOOP_N, name=f"repair?{ei}"))], grp)
            rst = c.AND([events["clear"][o], c.g(grp, Fuzzy(w, "coin", 0.04 / HOOP_N, name=f"rebuild?{ei}"))], grp)
            rep = c.latch(setr, rst, grp)
            repairs_set.append(rep)
        lk = c.OR([x] + ([rep] if rep else []), "nacl_mesh")
        lki = c.OR([xi] + ([rep] if rep else []), "delta_reconcile")
        edge_lock.append(lk)
        locked_cnt.add_feed(lk, 1, True)
        locked_cnt_inv.add_feed(lki, 1, True)
        frust.add_feed(c.NOT(lk, "nacl_mesh"), 1, True)
    inversion_holds = c.NOT(c.absdiff(locked_cnt, locked_cnt_inv, "delta_reconcile"), "delta_reconcile")

    # ===== lamps (outputs) =====
    lamps = dict(
        observable=c.g("output", Lamp(w, observable)), pulse=c.g("output", Lamp(w, pulse)),
        pressure=c.g("output", Lamp(w, pressure)), frust=c.g("output", Lamp(w, frust)),
        sponge=c.g("output", Lamp(w, sponge_box)), inversion=c.g("output", Lamp(w, inversion_holds)),
        matched=c.g("output", Lamp(w, matched)), bus=c.g("output", Lamp(w, channel)),
        S=[c.g("output", Lamp(w, s)) for s in S_final],
    )
    lamps["change"] = c.OR([c.g("output", Observer(w, observable, "observe_recombine")),
                            c.g("output", Observer(w, pulse, "observe_levy"))], "output")
    c.parts = dict(events=events, commit=commit, buffer=buffer_, recycle=recycle, reseat=reseat, lowH=lowH,
                   tension_mode=tension_mode, pains=pains, reroutes=reroutes, incoherent=incoherent, pistons=pistons,
                   repairs=repairs_set, chronicle=chronicle, anon_log=anon_log, levy_total=levy_total,
                   channel=channel, sponge_box=sponge_box, locked=locked_cnt, n_edges=len(edges),
                   n_nodes=len(nodes), lamps=lamps)
    return c

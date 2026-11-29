"""redstone.py - the ONLY gate primitives this system is allowed to use.

Minecraft redstone (dust, torch, repeater, comparator, observer, lever, button,
sticky piston, hopper/container read by a comparator, lamp), the fuzzy '?' gate,
and the fixSyntax omnidirectional cascading channel.

Everything ticks CONCURRENTLY: each redstone tick, every component computes its
next output from the PREVIOUS tick's outputs of its inputs (double-buffered), so
no component runs "first". The World class is the only plumbing.
Speculative modeling only. No clinical, biological or engineering claims.
"""
import random

MAX = 15


def clamp(v):
    return 0 if v < 0 else (MAX if v > MAX else v)


class Gate:
    kind = "gate"

    def __init__(self, world, name=""):
        self.world = world
        self.id = len(world.gates)
        self.name = name
        world.gates.append(self)
        world.out.append(0)

    def step(self, prev):  # returns next output strength
        return prev[self.id]


def _s(prev, g):
    return prev[g.id] if g is not None else 0


def _max(prev, gs):
    return max((prev[g.id] for g in gs), default=0)


class Lever(Gate):
    kind = "lever"

    def __init__(self, world, on=True, name=""):
        super().__init__(world, name)
        self.on = on

    def step(self, prev):
        return MAX if self.on else 0


class Button(Gate):
    """Stone button: 15 for 10 redstone ticks after a press."""
    kind = "button"

    def __init__(self, world, press_at=(0,), length=10, name=""):
        super().__init__(world, name)
        self.press_at = set(press_at)
        self.length = length
        self.left = 0

    def step(self, prev):
        if self.world.tick in self.press_at:
            self.left = self.length
        if self.left > 0:
            self.left -= 1
            return MAX
        return 0


class Dust(Gate):
    """Redstone dust line: strongest input, minus 1 per extra block of line length."""
    kind = "dust"

    def __init__(self, world, inputs, length=0, name=""):
        super().__init__(world, name)
        self.inputs = list(inputs)
        self.length = length

    def step(self, prev):
        return max(0, _max(prev, self.inputs) - self.length)


class Torch(Gate):
    """Redstone torch = NOT. Burns out if it toggles more than 8 times in 30 redstone
    ticks (60 game ticks) and stays off for 30 ticks."""
    kind = "torch"

    def __init__(self, world, inp=None, name=""):
        super().__init__(world, name)
        self.inp = inp
        self.toggles = []
        self.burnt_until = -1
        self.burnouts = 0

    def step(self, prev):
        t = self.world.tick
        if t < self.burnt_until:
            return 0
        new = 0 if _s(prev, self.inp) > 0 else MAX
        if new != prev[self.id]:
            self.toggles = [x for x in self.toggles if x > t - 30] + [t]
            if len(self.toggles) > 8:
                self.burnt_until = t + 30
                self.burnouts += 1
                self.toggles = []
                return 0
        return new


class Repeater(Gate):
    """Repeater: outputs full 15 after a 1-4 tick delay; a powered side input LOCKS it."""
    kind = "repeater"

    def __init__(self, world, inp=None, delay=1, lock=None, name=""):
        super().__init__(world, name)
        self.inp, self.lock = inp, lock
        self.delay = max(1, min(4, delay))
        self.line = [0] * self.delay

    def step(self, prev):
        if self.lock is not None and _s(prev, self.lock) > 0:
            return prev[self.id]
        self.line.append(MAX if _s(prev, self.inp) > 0 else 0)
        return self.line.pop(0)


class Comparator(Gate):
    """Comparator. compare: rear if rear >= side else 0. subtract: max(rear - side, 0).
    rear/side may each be several blocks feeding in (strongest wins, like dust)."""
    kind = "comparator"

    def __init__(self, world, rear, side=(), mode="compare", name=""):
        super().__init__(world, name)
        self.rear = list(rear) if isinstance(rear, (list, tuple)) else [rear]
        self.side = list(side) if isinstance(side, (list, tuple)) else [side]
        self.mode = mode

    def step(self, prev):
        r, s = _max(prev, self.rear), _max(prev, self.side)
        if self.mode == "subtract":
            return max(r - s, 0)
        return r if r >= s else 0


class Observer(Gate):
    """Observer: one-tick 15 pulse when the watched block's strength changes."""
    kind = "observer"

    def __init__(self, world, watch=None, name=""):
        super().__init__(world, name)
        self.watch = watch
        self.last = 0

    def step(self, prev):
        v = _s(prev, self.watch)
        fire = v != self.last
        self.last = v
        return MAX if fire else 0


class StickyPiston(Gate):
    """Sticky piston: extends (output 15 = block moved) one tick after being powered.
    Used to pull a block out of a line (disconnects it) and to empty a container."""
    kind = "sticky_piston"

    def __init__(self, world, inp=None, name=""):
        super().__init__(world, name)
        self.inp = inp
        self.extensions = 0

    def step(self, prev):
        ext = MAX if _s(prev, self.inp) > 0 else 0
        if ext and not prev[self.id]:
            self.extensions += 1
        return ext


class Container(Gate):
    """Hopper/container read by a comparator: 0 if empty else 1 + floor(14 * items / capacity).
    feeds: list of (gate, items_per_strength_or_per_pulse, binary). Hopper drain: `drain`
    items every `drain_every` ticks. `instant`=True: dropper flushes every tick (adder).
    `lock`: a powered hopper is locked (no intake). `flush`: piston empties it."""
    kind = "container"

    def __init__(self, world, feeds, capacity, drain=0, drain_every=1, instant=False,
                 lock=None, flush=None, name=""):
        super().__init__(world, name)
        self.feeds, self.capacity = list(feeds), capacity
        self.drain, self.drain_every = drain, drain_every
        self.instant, self.lock, self.flush = instant, lock, flush
        self.items = 0.0
        self.saturations = 0

    def add_feed(self, g, w, binary=False):
        self.feeds.append((g, w, binary))

    def step(self, prev):
        if self.instant:
            self.items = 0.0
        if self.flush is not None and _s(prev, self.flush) > 0:
            self.items = 0.0
        if self.drain and self.world.tick % self.drain_every == 0:
            self.items = max(0.0, self.items - self.drain)
        if self.lock is None or _s(prev, self.lock) == 0:
            for g, w, binary in self.feeds:
                s = prev[g.id]
                self.items += w * ((1 if s > 0 else 0) if binary else s)
        if self.items >= self.capacity:
            if self.items > self.capacity:
                self.saturations += 1
            self.items = float(self.capacity)
        n = int(round(self.items, 6))
        return 0 if self.items <= 0 else min(MAX, 1 + (14 * n) // self.capacity)


class Lamp(Gate):
    kind = "lamp"

    def __init__(self, world, inp, name=""):
        super().__init__(world, name)
        self.inp = inp

    def step(self, prev):
        return _s(prev, self.inp)


class Fuzzy(Gate):
    """The fuzzy '?' gate: an uncertain signal that resolves stochastically each tick.
    It holds each resolution for PERIOD ticks, then resolves again.
    coin    : 15 with probability p, else 0  ('?' alone = p 0.5)
    uniform : any strength 0..15
    jitter  : input strength +/-1 with probability p (raw - may leave 0..15; fixSyntax fixes it)"""
    kind = "fuzzy"

    PERIOD = 8   # re-resolves every 8 redstone ticks (two 4-tick repeaters), so downstream
                 # torches stay under the 8-toggles-per-30-ticks burnout limit

    def __init__(self, world, mode="coin", p=0.5, inp=None, name=""):
        super().__init__(world, name)
        self.mode, self.p, self.inp = mode, p, inp
        self.resolutions = 0
        self.phase = world.rng.randrange(self.PERIOD)

    def step(self, prev):
        rng = self.world.rng
        if (self.world.tick + self.phase) % self.PERIOD:
            return prev[self.id]
        self.resolutions += 1
        if self.mode == "coin":
            return MAX if rng.random() < self.p else 0
        if self.mode == "uniform":
            return rng.randint(0, MAX)
        v = _s(prev, self.inp)
        if rng.random() < self.p:
            v += rng.choice((-1, 1))
        return v


class FixSyntaxChannel(Gate):
    """fixSyntax = cascading logic gate like a channel, omnidirectional.
    Each node takes a raw source; the 'redstone torch' autocorrect step repairs it
    (non-numbers -> 0, clamp to 0..15, every repair counted). The corrected value then
    cascades in EVERY direction along open links, losing 1 per hop, like dust laid as a bus.
    A link is cut while a sticky piston on either end is extended (isolation)."""
    kind = "fixsyntax_channel"

    def __init__(self, world, name="fixSyntax"):
        super().__init__(world, name)
        self.nodes = []      # (name, source_gate, piston_gate or None)
        self.links = set()
        self.corrected = {}
        self.bus = {}
        self.corrections = 0

    def add_node(self, name, source, piston=None):
        self.nodes.append((name, source, piston))
        self.corrected[name] = 0
        self.bus[name] = 0

    def link_all(self):
        names = [n for n, _, _ in self.nodes]
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.links.add((a, b))

    def step(self, prev):
        cut = {n for n, _, p in self.nodes if p is not None and prev[p.id] > 0}
        new_c = {}
        for n, src, _ in self.nodes:
            raw = prev[src.id]
            fixed = clamp(raw) if isinstance(raw, int) else 0
            if fixed != raw:
                self.corrections += 1
            new_c[n] = fixed
        new_b = {}
        for n, _, _ in self.nodes:
            best = new_c[n]
            for a, b in self.links:
                if n in (a, b):
                    o = b if a == n else a
                    if n not in cut and o not in cut:
                        best = max(best, self.bus[o] - 1)
            new_b[n] = best
        self.corrected, self.bus = new_c, new_b
        return max(new_b.values(), default=0)


class Tap(Gate):
    """Reads one node of the fixSyntax channel (its corrected source or its bus level)."""
    kind = "channel_tap"

    def __init__(self, world, channel, node, which="corrected", name=""):
        super().__init__(world, name)
        self.channel, self.node, self.which = channel, node, which

    def step(self, prev):
        return getattr(self.channel, self.which)[self.node]


class World:
    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.gates, self.out = [], []
        self.tick = 0

    def step(self):
        prev = list(self.out)
        channels = [g for g in self.gates if isinstance(g, FixSyntaxChannel)]
        nxt = [g.step(prev) if not isinstance(g, FixSyntaxChannel) else prev[g.id] for g in self.gates]
        for c in channels:          # channel updates from the same previous-tick snapshot
            nxt[c.id] = c.step(prev)
        self.out = nxt
        self.tick += 1

    def inventory(self):
        inv = {}
        for g in self.gates:
            inv[g.kind] = inv.get(g.kind, 0) + 1
        return dict(sorted(inv.items()))

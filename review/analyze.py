import json, math, collections, numpy as np
from scipy import stats
R = json.load(open("results.json"))
by = collections.defaultdict(list)
for r in R: by[r["cond"]].append(r)
def val(r, k):
    if k in r["m"]: return r["m"][k]
    if k in r["rep"]: return r["rep"][k]
    return r["rep"]["fired"][k]
KEYS = ["arrivals", "colonize", "fail", "clear", "exit", "isolations", "torch_burnouts", "fixsyntax_corrections",
        "observable_sum", "sponge_sum", "pressure_max", "S_max", "frust_max", "chars", "levy_total",
        "accept_human_pain", "reroute_frustration", "lowH", "tension_mode", "inversion_fail", "incoherent",
        "matched_ticks", "reseat", "dream_catcher_repaired_edges_end"]
summ = {}
for cnd, rs in sorted(by.items()):
    summ[cnd] = {k: (float(np.mean([val(r, k) for r in rs])), float(np.std([val(r, k) for r in rs], ddof=1)), len(rs)) for k in KEYS}
def cmp(a, b, keys=("arrivals", "colonize", "fail", "clear", "isolations", "torch_burnouts", "observable_sum", "chars"), paired=False):
    out = {}
    for k in keys:
        x = [val(r, k) for r in by[a]]; y = [val(r, k) for r in by[b]]
        if paired:
            dx = {r["seed"]: val(r, k) for r in by[a]}; dy = {r["seed"]: val(r, k) for r in by[b]}
            s = sorted(set(dx) & set(dy)); d = [dx[i] - dy[i] for i in s]
            p = stats.wilcoxon(d).pvalue if any(d) else 1.0
            out[k] = dict(mean_a=np.mean([dx[i] for i in s]), mean_b=np.mean([dy[i] for i in s]), mean_diff=np.mean(d), identical=sum(1 for v in d if v == 0), n=len(s), p=p)
        else:
            t = stats.mannwhitneyu(x, y)
            out[k] = dict(mean_a=np.mean(x), mean_b=np.mean(y), p=t.pvalue)
    return out
def show(title, d):
    print("\n##", title)
    for k, v in d.items():
        print(f"  {k:16s} " + " ".join(f"{kk}={vv:.4g}" if isinstance(vv, float) else f"{kk}={vv}" for kk, vv in v.items()))
for cnd in sorted(summ):
    s = summ[cnd]
    print(f"{cnd:22s} n={s['arrivals'][2]:3d} " + " ".join(f"{k}={s[k][0]:.1f}" for k in ["arrivals", "colonize", "fail", "clear", "isolations", "torch_burnouts", "observable_sum", "sponge_sum", "chars"]))
show("default vs default_sponge_off (paired seeds)", cmp("default", "default_sponge_off", paired=True))
show("lc_full vs lc_sponge_off", cmp("lc_full", "lc_sponge_off"))
show("lc_full vs default", cmp("lc_full", "default"))
show("lc_tracks_only (lever off) vs default", cmp("lc_tracks_only", "default"))
show("lc_track0_only (no crypto) vs lc_full", cmp("lc_track0_only", "lc_full"))
show("lc_no_chanceBeckham vs lc_full", cmp("lc_no_chanceBeckham", "lc_full"))
show("lc_no_allele vs lc_full", cmp("lc_no_allele", "lc_full"))
show("lc_no_named vs lc_full", cmp("lc_no_named", "lc_full"))
show("default_noburn vs default (paired)", cmp("default_noburn", "default", paired=True))
show("lc_noburn vs lc_full", cmp("lc_noburn", "lc_full"))
# bottleneck
print("\n## arrival sweep (default circuit, arrival coin p)")
for p in (0.1, 0.25, 0.5, 0.75, 0.9):
    rs = by[f"arrive_p{p}"]
    print(f"  p={p}: " + " ".join(f"{k}={np.mean([val(r,k) for r in rs]):.1f}" for k in ["arrivals", "colonize", "fail", "clear", "isolations", "observable_sum", "levy_total"]))
allr = [r for r in R if r["cond"] in ("default", "lc_full", "lc_track0_only", "lc_tracks_only", "lc_no_named", "lc_no_allele", "lc_no_chanceBeckham") or r["cond"].startswith("arrive_p")]
A = np.array([val(r, "arrivals") for r in allr]); C = np.array([val(r, "colonize") for r in allr])
print("\n## colonize ~ arrivals across", len(allr), "runs: r=%.3f R2=%.3f" % (np.corrcoef(A, C)[0, 1], np.corrcoef(A, C)[0, 1] ** 2))
for k in ["fail", "clear", "isolations", "torch_burnouts", "levy_total"]:
    X = np.array([val(r, k) for r in allr]); print(f"  {k} ~ arrivals r={np.corrcoef(A, X)[0,1]:.3f}")
# within-default: what explains colonize
d = by["default"]
for k in ["arrivals", "torch_burnouts", "isolations", "S_max", "pressure_max", "sponge_sum"]:
    X = np.array([val(r, k) for r in d]); Y = np.array([val(r, "colonize") for r in d])
    print(f"  default only: colonize ~ {k} r={np.corrcoef(X, Y)[0,1]:.3f}")
# multivariable within lc_full + default: colonize ~ arrivals + burnouts
sub = by["default"] + by["lc_full"]
X = np.column_stack([np.ones(len(sub)), [val(r, "arrivals") for r in sub], [val(r, "torch_burnouts") for r in sub]]); Y = np.array([val(r, "colonize") for r in sub])
b, *_ = np.linalg.lstsq(X, Y, rcond=None); pred = X @ b; r2 = 1 - ((Y - pred) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()
X1 = X[:, :2]; b1, *_ = np.linalg.lstsq(X1, Y, rcond=None); r21 = 1 - ((Y - X1 @ b1) ** 2).sum() / ((Y - Y.mean()) ** 2).sum()
print(f"  default+lc: colonize ~ arrivals R2={r21:.3f}; + burnouts R2={r2:.3f}; coefs {b}")
# principles
print("\n## PrinciplesGate / other fire counts across ALL", len(R), "runs")
for k in ["accept_human_pain", "reroute_frustration", "lowH", "tension_mode", "inversion_fail", "reseat"]:
    print(f"  {k}: total={sum(val(r,k) for r in R)} runs_with_any={sum(1 for r in R if val(r,k)>0)}")
print("  max S anywhere:", max(val(r, "S_max") for r in R), " max frust strength:", max(val(r, "frust_max") for r in R),
      " max pressure strength:", max(val(r, "pressure_max") for r in R))
# output structure
GL = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789?!~*^%&#@+=<>;:."
def ent(texts):
    s = "".join(texts); c = collections.Counter(s); n = len(s)
    H = -sum(v / n * math.log2(v / n) for v in c.values())
    exp = [n / len(GL)] * len(GL); obs = [c.get(g, 0) for g in GL]
    chi = stats.chisquare(obs, exp)
    big = collections.Counter(t[i:i+2] for t in texts for i in range(len(t) - 1))
    # adjacency: next glyph index - prev index mod len
    steps = collections.Counter((GL.index(t[i+1]) - GL.index(t[i])) % len(GL) for t in texts for i in range(len(t) - 1))
    nst = sum(steps.values()); top = steps.most_common(5)
    stchi = stats.chisquare([steps.get(k, 0) for k in range(len(GL))])
    return dict(chars=n, H_bits=H, H_max=math.log2(len(GL)), chi2=chi.statistic, chi_p=chi.pvalue, step_chi_p=stchi.pvalue,
                top_steps=[(k, round(v / nst, 3)) for k, v in top], uniform_step=round(1 / len(GL), 3))
print("\n## output structure")
for grp, conds in [("default", ["default"]), ("life_chance", ["lc_full"]), ("all", list(by))]:
    texts = [r["text"] for c in conds for r in by[c]]
    e = ent(texts); print(f"  {grp}: " + json.dumps(e))
rnd = __import__("random").Random(1)
fake = ["".join(rnd.choice(GL) for _ in range(len(r["text"]))) for r in by["default"]]
print("  true-uniform baseline (same lengths as default):", json.dumps(ent(fake)))
json.dump(summ, open("summary.json", "w"), indent=1)

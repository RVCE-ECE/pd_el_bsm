"""Plot SV-PBS simulation waveforms as report figures.

usage: plot_waves.py <cocotb tb VCD> <figure-3 VCD> <out dir>
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEST_VCD, FIG3_VCD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]


def load(path, top, dut):
    want = {f"{top}.clk": "clk", f"{top}.rst_n": "rst_n", f"{top}.ui_in": "ui_in",
            f"{top}.uio_in": "uio_in", f"{top}.uo_out": "uo_out", f"{top}.uio_out": "uio_out",
            f"{top}.{dut}.core.filt.t_out": "t_out"}
    ids, scope, sigs = {}, [], {}
    with open(path) as f:
        for line in f:
            tok = line.split()
            if not tok:
                continue
            if tok[0] == "$scope":
                scope.append(tok[2])
            elif tok[0] == "$upscope":
                scope.pop()
            elif tok[0] == "$var":
                full = ".".join(scope + [tok[4]])
                if full in want:
                    ids[tok[3]] = want[full]
            elif tok[0] == "$enddefinitions":
                break
        for name in ids.values():
            sigs[name] = []
        t = 0
        for line in f:
            line = line.strip()
            if not line:
                continue
            c = line[0]
            if c == "#":
                t = int(line[1:]) / 1e3  # ps -> ns
            elif c == "b":
                val, ident = line[1:].split()
                if ident in ids:
                    sigs[ids[ident]].append((t, None if any(ch in val for ch in "xz") else int(val, 2)))
            elif c in "01xz" and line[1:] in ids:
                sigs[ids[line[1:]]].append((t, None if c in "xz" else int(c)))
    # Settled filtered temperature: t_out shifts bit by bit while BUSY is high,
    # so take its value only when BUSY falls (and its reset/initial value).
    held, busy_prev = [], 0
    for tt, vv in sigs["uio_out"]:
        b = None if vv is None else (vv >> 7) & 1
        if busy_prev == 1 and b == 0:
            held.append((tt, value_at(sigs, "t_out", tt)))
        busy_prev = b
    sigs["t_settled"] = held
    return sigs


def value_at(sigs, name, t):
    v = None
    for tt, vv in sigs[name]:
        if tt > t:
            break
        v = vv
    return v


def steps(sigs, name, t0, t1, fn=lambda v: v):
    xs, ys = [t0], [fn(value_at(sigs, name, t0))]
    for tt, vv in sigs[name]:
        if t0 < tt < t1:
            xs.append(tt); ys.append(fn(vv))
    xs.append(t1); ys.append(ys[-1])
    return xs, ys


def bit(n):
    return lambda v: None if v is None else (v >> n) & 1


def rises(sigs, name, n, t0, t1):
    out, prev = [], 0
    for tt, vv in sigs[name]:
        b = 0 if vv is None else (vv >> n) & 1
        if t0 < tt < t1 and prev == 0 and b == 1:
            out.append(tt)
        prev = b
    return out


# ---------------------------------------------------------------- styling
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a897f", "#e6e5e0"
BLUE, RED, YELLOW = "#2a78d6", "#e34948", "#eda100"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "figure.facecolor": "white", "axes.facecolor": "white",
})
STATE = {0: "NORMAL", 1: "WARNING", 2: "CRITICAL", 3: "SENSOR DEG."}


def style_row(ax, label):
    ax.set_yticks([])
    ax.set_ylabel(label, rotation=0, ha="right", va="center", color=INK, fontsize=10, labelpad=8)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.tick_params(axis="x", length=0)


def digital(ax, sigs, label, name, fn, color, t0, t1, lw=2):
    xs, ys = steps(sigs, name, t0, t1, fn)
    xs = [x * 1e-3 for x in xs]
    ys = [0 if y is None else y for y in ys]
    ax.step(xs, ys, where="post", color=color, lw=lw)
    ax.fill_between(xs, 0, ys, step="post", color=color, alpha=0.12, lw=0)
    ax.set_ylim(-0.25, 1.35)
    style_row(ax, label)


def bus(ax, sigs, label, name, fmt, t0, t1, fn=lambda v: v, min_frac=0.02):
    xs, ys = steps(sigs, name, t0, t1, fn)
    segs = []
    for i in range(len(xs) - 1):
        if segs and segs[-1][2] == ys[i]:
            segs[-1][1] = xs[i + 1]
        else:
            segs.append([xs[i], xs[i + 1], ys[i]])
    for a, b, v in segs:
        a, b = a * 1e-3, b * 1e-3
        for y in (0.15, 0.85):
            ax.plot([a, b], [y, y], color=INK2, lw=1.2)
        ax.plot([a, a], [0.15, 0.85], color=INK2, lw=1.2)
        if v is not None and (b - a) > (t1 - t0) * 1e-3 * min_frac:
            ax.text((a + b) / 2, 0.5, fmt(v), ha="center", va="center", fontsize=8.5, color=INK)
    ax.set_ylim(-0.25, 1.35)
    style_row(ax, label)


def temperature(ax, sigs, t0, t1, ylim, label_y):
    xs, ys = steps(sigs, "t_settled", t0, t1, lambda v: None if v is None else v / 10)
    xs = [x * 1e-3 for x in xs]
    ax.step(xs, ys, where="post", color=BLUE, lw=2)
    ax.axhline(50, color=RED, lw=1, ls=(0, (4, 3)))
    ax.text(xs[0], label_y, "50.0 °C hard limit", color=INK2, fontsize=8.5, va="bottom")
    ax.set_ylabel("filtered\ntemperature (°C)", rotation=0, ha="right", va="center", color=INK, labelpad=8)
    ax.set_ylim(*ylim)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.grid(color=GRID, lw=0.8)


test = load(TEST_VCD, "tb", "user_project")

# ------------------------------------------------ Figure 1: one sample transfer
t0 = next(tt for tt, vv in test["uio_in"] if tt > 47250 and vv == 1) - 300
t1 = t0 + 9500
fig, axs = plt.subplots(7, 1, figsize=(11, 5.6), sharex=True)
digital(axs[0], test, "clk", "clk", lambda v: v, MUTED, t0, t1, lw=0.8)
bus(axs[1], test, "ui_in (byte)", "ui_in", lambda v: f"{v:02X}", t0, t1)
digital(axs[2], test, "BYTE_STROBE\nuio[0]", "uio_in", bit(0), BLUE, t0, t1)
digital(axs[3], test, "SAMPLE_COMMIT\nuio[1]", "uio_in", bit(1), BLUE, t0, t1)
digital(axs[4], test, "BUSY\nuio[7]", "uio_out", bit(7), YELLOW, t0, t1)
bus(axs[5], test, "state uo[1:0]", "uo_out", lambda v: STATE[v & 3], t0, t1)
bus(axs[6], test, "filtered T (°C)", "t_settled", lambda v: f"{v/10:.1f}", t0, t1)
axs[-1].set_xlabel("time (µs)")
fig.suptitle("Figure 1 - Sending one sample: bytes 0E 74 | 00 C8 | 12 0C (V = 3700 mV, I = 200 mA, T = 30.0 °C), "
             "commit, then BUSY while the chip filters", x=0.01, ha="left", fontsize=11, color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(f"{OUT}/fig1_sample_transfer.png", dpi=200)
plt.close(fig)

# ------------------------------------------------ Figure 2: over-temperature test
t0, t1 = 47250, 108300
fig, axs = plt.subplots(6, 1, figsize=(11, 5.2), sharex=True,
                        gridspec_kw={"height_ratios": [2.2, 1, 1, 1, 1, 1]})
temperature(axs[0], test, t0, t1, (20, 62), 51.5)
bus(axs[1], test, "state uo[1:0]", "uo_out", lambda v: STATE[v & 3], t0, t1)
digital(axs[2], test, "DERATE uo[2]", "uo_out", bit(2), YELLOW, t0, t1)
digital(axs[3], test, "ISOLATE uo[3]\n(MOSFET gate)", "uo_out", bit(3), RED, t0, t1)
digital(axs[4], test, "WARNING uo[6]", "uo_out", bit(6), YELLOW, t0, t1)
digital(axs[5], test, "CRITICAL uo[7]", "uo_out", bit(7), RED, t0, t1)
axs[-1].set_xlabel("time (µs)")
fig.suptitle("Figure 2 - Over-temperature (30.0 °C, then 55.0 °C): WARNING above 43.0 °C, "
             "isolation once the 3-sample average passes 50.0 °C", x=0.01, ha="left", fontsize=11, color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.95))
fig.savefig(f"{OUT}/fig2_over_temperature.png", dpi=200)
plt.close(fig)

# ------------------------------------------------ Figure 3: thermal prediction (noisy V/I)
fig3 = load(FIG3_VCD, "tb_fig", "dut")
t0, t1 = 0, fig3["clk"][-1][0]
t_risk = rises(fig3, "uo_out", 5, t0, t1)[0]
t_iso = rises(fig3, "uo_out", 3, t0, t1)[0]
lead = len(rises(fig3, "uio_in", 1, t_risk, t_iso))
fig, axs = plt.subplots(6, 1, figsize=(11, 5.4), sharex=True,
                        gridspec_kw={"height_ratios": [2.4, 1, 1, 1, 1, 1]})
temperature(axs[0], fig3, t0, t1, (25, 58), 51)
for ax in axs:
    ax.axvline(t_risk * 1e-3, color=YELLOW, lw=1.2)
    ax.axvline(t_iso * 1e-3, color=RED, lw=1.2)
axs[0].annotate("", xy=(t_iso * 1e-3, 31), xytext=(t_risk * 1e-3, 31),
                arrowprops=dict(arrowstyle="<->", color=INK2, lw=1))
axs[0].text((t_risk + t_iso) / 2 * 1e-3, 32, f"early warning: {lead} samples before isolation",
            ha="center", va="bottom", fontsize=9, color=INK)
bus(axs[1], fig3, "state uo[1:0]", "uo_out", lambda v: STATE[v & 3], t0, t1)
digital(axs[2], fig3, "THERMAL_RISK uo[5]", "uo_out", bit(5), YELLOW, t0, t1)
digital(axs[3], fig3, "WARNING uo[6]", "uo_out", bit(6), YELLOW, t0, t1)
digital(axs[4], fig3, "DERATE uo[2]", "uo_out", bit(2), YELLOW, t0, t1)
digital(axs[5], fig3, "ISOLATE uo[3]", "uo_out", bit(3), RED, t0, t1)
axs[-1].set_xlabel("time (µs)")
fig.suptitle("Figure 3 - Thermal trend prediction: temperature rising 0.5 °C per sample (V, I with small sensor noise). "
             "Risk is flagged before the hard limit", x=0.01, ha="left", fontsize=11, color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(f"{OUT}/fig3_thermal_prediction.png", dpi=200)
plt.close(fig)
print("fig3: risk at", round(t_risk / 1e3, 1), "us; isolate at", round(t_iso / 1e3, 1), "us; lead", lead, "samples")

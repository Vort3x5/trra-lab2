#!/usr/bin/env python3
"""Run all TRRA lab2 experiments and save figures + metrics."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "toolbox"))
from trra_sim import (  # noqa: E402
    C0,
    main_lobe_width_mhz,
    ofdm_carrier_freq_hz,
    trra_add_noise,
    trra_cir_multipath,
    trra_get_sym_dur,
    trra_rx_ofdm,
    trra_rx_single,
    trra_set_sym_dur,
    trra_sig_ofdm,
    trra_sig_single,
    trra_spectrum,
    trra_wchannel,
)

OUT = ROOT / "out"
OUT.mkdir(exist_ok=True)

plt.rcParams.update(
    {
        "figure.figsize": (7.2, 4.2),
        "font.size": 10,
        "axes.grid": True,
        "grid.alpha": 0.35,
    }
)


def savefig(name: str):
    path = OUT / name
    plt.tight_layout()
    plt.savefig(path, dpi=160, bbox_inches="tight")
    plt.close()
    print("saved", path.name)


def plot_spectrum(spc, title, markers_mhz=None, xlim=None, name=None):
    plt.figure()
    f_mhz = spc["f_Hz"] / 1e6
    plt.plot(f_mhz, spc["psd_db"], lw=1.0)
    plt.xlabel("Częstotliwość względem nośnej [MHz]")
    plt.ylabel("Widmo [dB]")
    plt.title(title)
    if markers_mhz:
        for m in markers_mhz:
            plt.axvline(m, color="r", ls="--", lw=0.9)
    if xlim:
        plt.xlim(*xlim)
    plt.ylim(-60, 5)
    if name:
        savefig(name)


def plot_const(y, title, name, color="C0"):
    plt.figure(figsize=(4.6, 4.6))
    plt.plot(np.real(y), np.imag(y), "o", ms=2.5, alpha=0.55, color=color)
    # decision boundaries
    lim = 1.8
    plt.axhline(0, color="k", lw=0.6)
    plt.axvline(0, color="k", lw=0.6)
    plt.xlim(-lim, lim)
    plt.ylim(-lim, lim)
    plt.gca().set_aspect("equal")
    plt.xlabel("I")
    plt.ylabel("Q")
    plt.title(title)
    savefig(name)


def plot_const_pair(y, y2, name):
    fig, axs = plt.subplots(1, 2, figsize=(8.5, 4.2))
    for ax, yy, tit, col in [
        (axs[0], y, "Przed korekcją", "C0"),
        (axs[1], y2, "Po korekcji", "C3"),
    ]:
        ax.plot(np.real(yy), np.imag(yy), "o", ms=2.2, alpha=0.55, color=col)
        ax.axhline(0, color="k", lw=0.5)
        ax.axvline(0, color="k", lw=0.5)
        ax.set_xlim(-1.8, 1.8)
        ax.set_ylim(-1.8, 1.8)
        ax.set_aspect("equal")
        ax.set_title(tit)
        ax.grid(True, alpha=0.35)
        ax.set_xlabel("I")
        ax.set_ylabel("Q")
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight")
    plt.close()
    print("saved", name)


def plot_spec_const(spc, y, title_spec, title_c, name):
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 4.0))
    axs[0].plot(spc["f_Hz"] / 1e6, spc["psd_db"], lw=1.0)
    axs[0].set_xlabel("f [MHz]")
    axs[0].set_ylabel("dB")
    axs[0].set_title(title_spec)
    axs[0].set_ylim(-60, 5)
    axs[0].grid(True, alpha=0.35)
    axs[1].plot(np.real(y), np.imag(y), "o", ms=2.2, alpha=0.55, color="C3")
    axs[1].axhline(0, color="k", lw=0.5)
    axs[1].axvline(0, color="k", lw=0.5)
    axs[1].set_xlim(-1.8, 1.8)
    axs[1].set_ylim(-1.8, 1.8)
    axs[1].set_aspect("equal")
    axs[1].set_title(title_c)
    axs[1].grid(True, alpha=0.35)
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=160, bbox_inches="tight")
    plt.close()
    print("saved", name)


def hall_paths(h: float):
    """5 paths: LOS, far wall, side walls (2), floor. Tx(0,50,h), Rx(50,50,h)."""
    tx = np.array([0.0, 50.0, h])
    rx = np.array([50.0, 50.0, h])
    # images
    pts = [
        tx,  # LOS
        np.array([200.0, 50.0, h]),  # far wall x=100
        np.array([0.0, -50.0, h]),  # y=0
        np.array([0.0, 150.0, h]),  # y=100
        np.array([0.0, 50.0, -h]),  # floor
    ]
    coefs = [1.0, 0.5, 0.5, 0.5, 0.5]
    d = [np.linalg.norm(p - rx) for p in pts]
    return d, coefs


def constellation_metrics(y_corr: np.ndarray) -> tuple[float, float]:
    """Return (mean distance to nearest QPSK ref, fraction outside decision region).
    Decision boundaries for diagonal QPSK are the I/Q axes.
    """
    refs = np.exp(1j * (np.pi / 4 + np.arange(4) * np.pi / 2))
    d = np.abs(y_corr.reshape(-1, 1) - refs.reshape(1, -1))
    dist = np.min(d, axis=1)
    # Outside decision region: wrong side of axis vs nearest ideal symbol
    # Equivalent: distance to nearest ref > distance to decision boundary (~0.707)
    # Practical: |angle error| from ideal > pi/4, i.e. crossed into another quadrant
    ang = np.angle(y_corr)
    # map to [0, pi/2) relative to nearest diagonal
    rel = np.mod(ang - np.pi / 4 + np.pi / 4, np.pi / 2)  # noqa: keep simple
    # Use: point outside if closer to origin projection on wrong side — Re*Im sign mismatch with ref
    idx = np.argmin(d, axis=1)
    ref = refs[idx]
    # crossed boundary if real/imag product with rotated frame is negative on either axis
    # For diagonal QPSK, boundaries are axes: outside if sign(I)!=sign(Re(ref)) or sign(Q)!=sign(Im(ref))
    outside = (np.sign(np.real(y_corr)) != np.sign(np.real(ref))) | (
        np.sign(np.imag(y_corr)) != np.sign(np.imag(ref))
    )
    # also count near-axis ambiguous
    outside |= dist > (np.sqrt(2) / 2)
    return float(np.mean(dist)), float(np.mean(outside))


def constellation_error(y_corr: np.ndarray) -> float:
    return constellation_metrics(y_corr)[1]


def main():
    metrics = {}
    np.random.seed(0)

    # ========== PUNKT 1 ==========
    cir1 = np.array([[0.0], [1.0 + 0j]])
    s_tx = trra_sig_single()
    Tsym = trra_get_sym_dur(s_tx)
    s_chan = trra_wchannel(s_tx, cir1)
    s_n = trra_add_noise(s_chan, 200)
    y, y2 = trra_rx_single(s_n)
    spc = trra_spectrum(s_tx)
    B_ml = main_lobe_width_mhz(spc)
    R = 0.95
    T_calc_s = (1 + R) / (B_ml * 1e6)
    metrics["p1"] = {
        "Tsym_exact_ns": Tsym * 1e9,
        "B_ml_MHz": B_ml,
        "T_calc_ns": T_calc_s * 1e9,
        "R": R,
    }
    plt.figure()
    f_mhz = spc["f_Hz"] / 1e6
    plt.plot(f_mhz, spc["psd_db"], lw=1.0)
    # mark approximate nulls
    half = B_ml / 2.0
    plt.axvline(-half, color="r", ls="--", lw=0.9, label="krawędzie listka")
    plt.axvline(half, color="r", ls="--", lw=0.9)
    plt.legend(fontsize=8)
    plt.xlabel("Częstotliwość względem nośnej [MHz]")
    plt.ylabel("Widmo [dB]")
    plt.title("Widmo sygnału QPSK (brak wpływu kanału)")
    plt.ylim(-60, 5)
    plt.xlim(-4, 4)
    savefig("rys1_widmo.png")
    plot_const_pair(y, y2, "rys1_konstelacje.png")

    # ========== PUNKT 2 ==========
    # |h|<<1, |h|!=0, arg != k*pi/4
    h1 = 0.12 * np.exp(1j * 0.7)  # arg≈0.7 rad ≠ k*pi/4
    cir2 = np.array([[0.0], [h1]])
    s_chan = trra_wchannel(s_tx, cir2)
    s_n = trra_add_noise(s_chan, 200)
    y, y2 = trra_rx_single(s_n)
    spc = trra_spectrum(s_chan)
    metrics["p2"] = {
        "cir_matlab": f"cir=[0; {h1.real:.6f}{h1.imag:+.6f}i]",
        "amp": abs(h1),
        "phase_rad": float(np.angle(h1)),
        "delay_ns": 0.0,
    }
    plot_spectrum(spc, "Widmo na wyjściu kanału wąskopasmowego", name="rys2_1_widmo.png")
    plot_const_pair(y, y2, "rys2_2_konstelacje.png")

    # ========== PUNKT 3 ==========
    delays_frac = [0.05, 0.1, 0.5, 1.1]
    # equal power, different phases
    c2 = np.exp(1j * 1.1)
    for i, frac in enumerate(delays_frac, start=1):
        dly = frac * Tsym
        cir = np.array([[0.0, dly], [1.0 + 0j, c2]], dtype=complex)
        s_chan = trra_wchannel(s_tx, cir)
        s_n = trra_add_noise(s_chan, 200)
        _, y2 = trra_rx_single(s_n)
        spc = trra_spectrum(s_chan)
        plot_spec_const(
            spc,
            y2,
            f"Widmo, Δτ={frac}·Tsym",
            f"Konstelacja po korekcji, Δτ={frac}·Tsym",
            f"rys3_{i}.png",
        )
        metrics[f"p3_{i}"] = {
            "delay_ns": dly * 1e9,
            "frac": frac,
            "cir_matlab": f"cir=[0, {dly:.6e}; 1, {c2.real:.4f}{c2.imag:+.4f}i]",
            "amp": [1.0, 1.0],
            "phase": [0.0, float(np.angle(c2))],
        }

    # ========== PUNKT 4 ==========
    fc = 2.5e9
    h0 = 5.5  # initial
    d0, g0 = hall_paths(h0)
    cir0 = trra_cir_multipath(fc, d0, g0)

    # search worst height (cm steps): maximize scatter / out-of-region rate
    best_h, best_score = h0, -1.0
    err_curve = []
    for h in np.arange(5.0, 6.001, 0.005):
        d, g = hall_paths(float(h))
        cir = trra_cir_multipath(fc, d, g)
        s_chan = trra_wchannel(s_tx, cir)
        s_n = trra_add_noise(s_chan, 200)
        _, y2 = trra_rx_single(s_n)
        md, frac_out = constellation_metrics(y2)
        score = frac_out * 2.0 + md
        err_curve.append((float(h), frac_out, md, score))
        if score > best_score:
            best_score, best_h = score, float(h)
    print("p4 best_h", best_h, "score", best_score, "top", sorted(err_curve, key=lambda t: -t[3])[:3])

    d_w, g_w = hall_paths(best_h)
    cir_w = trra_cir_multipath(fc, d_w, g_w)

    def stem_cir(cir, title, name):
        plt.figure()
        tau_ns = np.real(cir[0]) * 1e9
        amp = np.abs(cir[1])
        plt.stem(tau_ns, amp, basefmt=" ")
        plt.xlabel("Opóźnienie [ns]")
        plt.ylabel("|c|")
        plt.title(title)
        savefig(name)

    stem_cir(cir0, f"CIR początkowa, h={h0:.2f} m", "rys4_1a_cir.png")
    stem_cir(cir_w, f"CIR najgorsza, h={best_h:.2f} m", "rys4_1b_cir.png")
    # combined side by side
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.8))
    for ax, cir, tit in [
        (axs[0], cir0, f"h={h0:.2f} m"),
        (axs[1], cir_w, f"h={best_h:.2f} m (najgorsza)"),
    ]:
        ax.stem(np.real(cir[0]) * 1e9, np.abs(cir[1]), basefmt=" ")
        ax.set_xlabel("Opóźnienie [ns]")
        ax.set_ylabel("|c|")
        ax.set_title(tit)
        ax.grid(True, alpha=0.35)
    fig.tight_layout()
    fig.savefig(OUT / "rys4_1_cir.png", dpi=160, bbox_inches="tight")
    plt.close()

    # spectra + const for initial and worst
    for tag, cir, h in [("init", cir0, h0), ("worst", cir_w, best_h)]:
        s_chan = trra_wchannel(s_tx, cir)
        s_n = trra_add_noise(s_chan, 200)
        _, y2 = trra_rx_single(s_n)
        spc = trra_spectrum(s_chan)
        plot_spec_const(
            spc,
            y2,
            f"Widmo, h={h:.2f} m",
            f"Konstelacja po korekcji, h={h:.2f} m",
            f"rys4_{'2' if tag=='init' else '3'}.png",
        )

    # SNR=20, increase Tsym until clean (symbols stay in decision regions)
    s_base = trra_sig_single(Tsym=Tsym)
    clean_T = None
    clean_y = None
    for scale in np.linspace(1.0, 12.0, 45):
        Tnew = Tsym * float(scale)
        s_tx2 = trra_set_sym_dur(s_base, Tnew)
        s_chan = trra_wchannel(s_tx2, cir_w)
        s_n = trra_add_noise(s_chan, 20)
        _, y2 = trra_rx_single(s_n)
        md, frac_out = constellation_metrics(y2)
        print(f"  scale={scale:.2f} T={Tnew*1e9:.0f}ns md={md:.3f} out={frac_out:.3f}")
        if frac_out < 0.01 and md < 0.28:
            clean_T = Tnew
            clean_y = y2
            print("clean at scale", scale, "Tns", Tnew * 1e9, "md", md, "out", frac_out)
            break
    if clean_T is None:
        clean_T = Tsym * 5
        s_tx2 = trra_set_sym_dur(s_base, clean_T)
        s_chan = trra_wchannel(s_tx2, cir_w)
        s_n = trra_add_noise(s_chan, 20)
        _, clean_y = trra_rx_single(s_n)

    plot_const(clean_y, f"Konstelacja po zwiększeniu Tsym, SNR=20 dB", "rys4_4_konstelacja.png", "C2")
    spc_n = trra_spectrum(trra_wchannel(trra_set_sym_dur(s_base, clean_T), cir_w))
    plot_spectrum(
        spc_n,
        "Widmo po zwiększeniu czasu symbolu",
        name="rys4_4_widmo.png",
        xlim=(-1.5, 1.5),
    )
    B_new = (1 + R) / clean_T / 1e6  # MHz occupied BW approx
    # bitrate: QPSK => 2 bit/sym, overhead 1/2 => Rb = 2 * (1/T) * 1/2 = 1/T
    Rb_mbps = (1.0 / clean_T) / 1e6

    # code fragment for report
    code_frag = (
        f"fc=2.5e9; h={best_h:.2f};\n"
        f"d_los=50;\n"
        f"d_far=150;\n"
        f"d_side=sqrt(50^2+100^2);\n"
        f"d_floor=sqrt(50^2+(2*h)^2);\n"
        f"path_lengths=[d_los, d_far, d_side, d_side, d_floor];\n"
        f"coefs=[1, 0.5, 0.5, 0.5, 0.5];\n"
        f"cir=trra_cir_multipath(fc, path_lengths, coefs);"
    )
    metrics["p4"] = {
        "h0": h0,
        "h_worst": float(best_h),
        "path_lengths_init": d0,
        "path_lengths_worst": d_w,
        "cir_init_tau_ns": list(np.real(cir0[0]) * 1e9),
        "cir_init_amp": list(np.abs(cir0[1])),
        "cir_init_phase": list(np.angle(cir0[1])),
        "cir_worst_tau_ns": list(np.real(cir_w[0]) * 1e9),
        "cir_worst_amp": list(np.abs(cir_w[1])),
        "cir_worst_phase": list(np.angle(cir_w[1])),
        "T_new_ns": clean_T * 1e9,
        "B_new_MHz": B_new,
        "Rb_Mbit_s": Rb_mbps,
        "code": code_frag,
        "err_curve_top": sorted(err_curve, key=lambda t: -t[3])[:5],
    }

    # ========== PUNKT 5 ==========
    s_ofdm = trra_sig_ofdm()
    cir_id = np.array([[0.0], [1.0 + 0j]])
    s_chan = trra_wchannel(s_ofdm, cir_id)
    s_n = trra_add_noise(s_chan, 200)
    Yall = trra_rx_ofdm(s_n, [])
    spc = trra_spectrum(s_ofdm, nfft=16384)
    # bandwidth ~ 8 MHz
    # estimate occupied BW at -20 dB
    f = spc["f_Hz"]
    p = spc["psd_db"]
    mask = p > -20
    if np.any(mask):
        bw = (f[mask][-1] - f[mask][0]) / 1e6
    else:
        bw = 8.0
    metrics["p5"] = {"bw_MHz": float(bw), "df_Hz": s_ofdm.df}
    plot_spectrum(spc, "Widmo sygnału OFDM (brak wpływu kanału)", name="rys5_1_widmo.png", xlim=(-6, 6))
    # all constellations
    plt.figure(figsize=(5.2, 5.2))
    plt.plot(np.real(Yall.ravel()), np.imag(Yall.ravel()), "o", ms=1.2, alpha=0.25)
    plt.axhline(0, color="k", lw=0.5)
    plt.axvline(0, color="k", lw=0.5)
    plt.gca().set_aspect("equal")
    plt.title("Konstelacje wszystkich podnośnych")
    plt.xlim(-2, 2)
    plt.ylim(-2, 2)
    savefig("rys5_2_konstelacje.png")

    # ========== PUNKT 6 ==========
    # four neighboring carriers near center
    sel = [3406, 3407, 3408, 3409]
    freqs = [ofdm_carrier_freq_hz(k, s_ofdm.n_carriers, s_ofdm.df) for k in sel]
    metrics["p6"] = {
        "subcarriers": sel,
        "freqs_MHz": [f / 1e6 for f in freqs],
    }
    delays_us = [1, 10, 50, 80]
    colors = ["C0", "C1", "C2", "C3"]
    for di, dus in enumerate(delays_us, start=1):
        del_s = dus * 1e-6
        cir = np.array([[0.0, del_s], [1.0, 0.56 * np.exp(1j * 0.2)]], dtype=complex)
        s_chan = trra_wchannel(s_ofdm, cir)
        s_n = trra_add_noise(s_chan, 200)
        Y = trra_rx_ofdm(s_n, sel)
        spc = trra_spectrum(s_chan, nfft=16384)
        # full spectrum
        plot_spectrum(
            spc,
            f"Widmo OFDM, Δτ₂={dus} μs",
            markers_mhz=[f / 1e6 for f in freqs],
            name=f"rys6_{di*3-2}_widmo.png",
            xlim=(-5, 5),
        )
        # zoom around selected carriers — show selective fades
        # fade spacing ≈ 1/delay
        zoom_half = min(0.8, max(3.0 / dus, 0.05))
        f0 = np.mean([f / 1e6 for f in freqs])
        plot_spectrum(
            spc,
            f"Powiększenie widma, Δτ₂={dus} μs",
            markers_mhz=[f / 1e6 for f in freqs],
            name=f"rys6_{di*3-1}_zoom.png",
            xlim=(f0 - zoom_half, f0 + zoom_half),
        )
        # constellations colored by subcarrier
        plt.figure(figsize=(5.2, 5.2))
        for ci, col in enumerate(colors):
            plt.plot(
                np.real(Y[:, ci]),
                np.imag(Y[:, ci]),
                "o",
                ms=3.0,
                alpha=0.55,
                color=col,
                label=f"k={sel[ci]} ({freqs[ci]/1e6:.3f} MHz)",
            )
        plt.axhline(0, color="k", lw=0.5)
        plt.axvline(0, color="k", lw=0.5)
        plt.gca().set_aspect("equal")
        plt.legend(fontsize=8, loc="best")
        plt.title(f"Konstelacje wybranych podnośnych, Δτ₂={dus} μs")
        plt.xlim(-2.2, 2.2)
        plt.ylim(-2.2, 2.2)
        savefig(f"rys6_{di*3}_konstelacje.png")

    with open(OUT / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2, default=float)
    print("DONE", OUT / "metrics.json")
    print(json.dumps(metrics, indent=2, default=float))


if __name__ == "__main__":
    main()

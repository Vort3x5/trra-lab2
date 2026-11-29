#!/usr/bin/env python3
"""Run TRRA lab2 experiments; SER-based worst-h / clean-T; save figures + metrics."""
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
    H_two_ray,
    main_lobe_width_mhz,
    ofdm_carrier_freq_hz,
    qpsk_ser,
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
plt.rcParams.update({"figure.figsize": (7.2, 4.2), "font.size": 10, "axes.grid": True, "grid.alpha": 0.35})


def savefig(name: str):
    path = OUT / name
    plt.tight_layout()
    plt.savefig(path, dpi=160, bbox_inches="tight")
    plt.close()
    print("saved", path.name)


def plot_spectrum(spc, title, markers_mhz=None, xlim=None, name=None, edge_mhz=None):
    plt.figure()
    f_mhz = spc["f_Hz"] / 1e6
    plt.plot(f_mhz, spc["psd_db"], lw=1.0)
    plt.xlabel("Częstotliwość względem nośnej [MHz]")
    plt.ylabel("Widmo [dB]")
    plt.title(title)
    if markers_mhz:
        for m in markers_mhz:
            plt.axvline(m, color="C3", ls="--", lw=0.9)
    if edge_mhz:
        for e in edge_mhz:
            plt.axvline(e, color="r", ls="--", lw=1.0, label="minimum listka")
        plt.legend(fontsize=8)
    if xlim:
        plt.xlim(*xlim)
    plt.ylim(-60, 5)
    if name:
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


def plot_spec_const(spc, y, title_spec, title_c, name, xlim=None):
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 4.0))
    axs[0].plot(spc["f_Hz"] / 1e6, spc["psd_db"], lw=1.0)
    axs[0].set_xlabel("f [MHz]")
    axs[0].set_ylabel("dB")
    axs[0].set_title(title_spec)
    axs[0].set_ylim(-60, 5)
    if xlim:
        axs[0].set_xlim(*xlim)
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
    rx = np.array([50.0, 50.0, h])
    pts = [
        np.array([0.0, 50.0, h]),
        np.array([200.0, 50.0, h]),
        np.array([0.0, -50.0, h]),
        np.array([0.0, 150.0, h]),
        np.array([0.0, 50.0, -h]),
    ]
    return [np.linalg.norm(p - rx) for p in pts], [1.0, 0.5, 0.5, 0.5, 0.5]


def los_floor_gain(cir) -> float:
    """|c0+c_floor| treating nearly-coincident LOS+floor as one tap."""
    return float(np.abs(cir[1, 0] + cir[1, 4]))


def frac_outside(y: np.ndarray) -> tuple[float, float]:
    """Fraction outside Voronoi cells of diagonal QPSK (dist > √2/2), and mean dist."""
    refs = np.exp(1j * (np.pi / 4 + np.arange(4) * np.pi / 2))
    d = np.min(np.abs(y.reshape(-1, 1) - refs.reshape(1, -1)), axis=1)
    return float(np.mean(d > np.sqrt(2) / 2)), float(np.mean(d))


def main():
    metrics = {}
    R = 0.95
    fc = 2.5e9

    # ========== PUNKT 1 ==========
    cir1 = np.array([[0.0], [1.0 + 0j]])
    s_tx = trra_sig_single()
    Tsym = trra_get_sym_dur(s_tx)
    s_n = trra_add_noise(trra_wchannel(s_tx, cir1), 200, seed=0)
    y, y2 = trra_rx_single(s_n)
    spc = trra_spectrum(s_tx, nfft=16384)
    B_ml, fl, fr = main_lobe_width_mhz(spc)
    T_calc = (1 + R) / (B_ml * 1e6) * 1e9
    B_theory = (1 + R) / Tsym / 1e6
    metrics["p1"] = {
        "Tsym_exact_ns": Tsym * 1e9,
        "B_ml_MHz": B_ml,
        "f_left_MHz": fl,
        "f_right_MHz": fr,
        "T_calc_ns": T_calc,
        "B_theory_MHz": B_theory,
        "R": R,
        "ser": qpsk_ser(y2),
    }
    plot_spectrum(
        spc,
        "Widmo sygnału QPSK (brak wpływu kanału)",
        edge_mhz=[fl, fr],
        xlim=(-6, 6),
        name="rys1_widmo.png",
    )
    plot_const_pair(y, y2, "rys1_konstelacje.png")

    # ========== PUNKT 2 ==========
    h1 = 0.12 * np.exp(1j * 0.7)
    cir2 = np.array([[0.0], [h1]])
    s_chan = trra_wchannel(s_tx, cir2)
    y, y2 = trra_rx_single(trra_add_noise(s_chan, 200, seed=0))
    spc = trra_spectrum(s_chan)
    metrics["p2"] = {
        "cir_matlab": f"cir=[0; {h1.real:.6f}{h1.imag:+.6f}i]",
        "amp": abs(h1),
        "phase_rad": float(np.angle(h1)),
        "att_dB": 20 * np.log10(abs(h1)),
        "angle_deg_after": float(np.degrees(np.pi / 4 + np.angle(h1))),
    }
    plot_spectrum(spc, "Widmo na wyjściu kanału wąskopasmowego", xlim=(-6, 6), name="rys2_1_widmo.png")
    plot_const_pair(y, y2, "rys2_2_konstelacje.png")

    # ========== PUNKT 3 ==========
    c2 = np.exp(1j * 1.1)
    for i, frac in enumerate([0.05, 0.1, 0.5, 1.1], start=1):
        dly = frac * Tsym
        cir = np.array([[0.0, dly], [1.0 + 0j, c2]], dtype=complex)
        s_chan = trra_wchannel(s_tx, cir)
        _, y2 = trra_rx_single(trra_add_noise(s_chan, 200, seed=0))
        spc = trra_spectrum(s_chan)
        out, md = frac_outside(y2)
        # fade freqs: 1.1 - 2π f τ = π + 2π m  →  f = (1.1 - π - 2π m)/(2π τ)
        # destructive when arg(c2)-2πfτ = (2m+1)π
        fades = []
        for m in range(-3, 4):
            f = (1.1 - np.pi - 2 * np.pi * m) / (2 * np.pi * dly)
            if abs(f) < 6e6:
                fades.append(f / 1e6)
        metrics[f"p3_{i}"] = {
            "delay_ns": dly * 1e9,
            "frac": frac,
            "cir_matlab": f"cir=[0, {dly:.6e}; 1, {c2.real:.4f}{c2.imag:+.4f}i]",
            "phase": [0.0, float(np.angle(c2))],
            "out": out,
            "md": md,
            "df_MHz": (1.0 / dly) / 1e6,
            "fades_MHz": fades,
        }
        plot_spec_const(
            spc,
            y2,
            f"Widmo, Δτ={frac}·Tsym",
            f"Konstelacja po korekcji, Δτ={frac}·Tsym",
            f"rys3_{i}.png",
            xlim=(-6, 6),
        )

    # ========== PUNKT 4 ==========
    h0 = 5.50
    d0, g0 = hall_paths(h0)
    cir0 = trra_cir_multipath(fc, d0, g0)

    # Worst h: maximize fraction of symbols outside decision regions (noiseless multipath)
    best_h, best_out = h0, -1.0
    curve = []
    for h in np.arange(5.00, 6.001, 0.005):
        d, g = hall_paths(float(h))
        cir = trra_cir_multipath(fc, d, g)
        _, y2 = trra_rx_single(trra_add_noise(trra_wchannel(s_tx, cir), 200, seed=0))
        out, md = frac_outside(y2)
        g_lf = los_floor_gain(cir)
        curve.append((float(h), out, md, g_lf))
        if out > best_out:
            best_out, best_h = out, float(h)
    print("p4 worst", best_h, "out", best_out)
    top = sorted(curve, key=lambda t: -t[1])[:8]
    print("top out", top)

    d_w, g_w = hall_paths(best_h)
    cir_w = trra_cir_multipath(fc, d_w, g_w)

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
    print("saved rys4_1_cir.png")

    for tag, cir, h in [("init", cir0, h0), ("worst", cir_w, best_h)]:
        s_chan = trra_wchannel(s_tx, cir)
        _, y2 = trra_rx_single(trra_add_noise(s_chan, 200, seed=0))
        spc = trra_spectrum(s_chan)
        plot_spec_const(
            spc,
            y2,
            f"Widmo, h={h:.2f} m",
            f"Konstelacja po korekcji, h={h:.2f} m",
            f"rys4_{'2' if tag == 'init' else '3'}.png",
            xlim=(-8, 8),
        )

    # clean T @ SNR=20: first T with practically no symbols outside decision regions
    clean_T, clean_y = None, None
    ser_vs_T = []
    for Tns in range(200, 501, 5):
        Tnew = Tns * 1e-9
        s2 = trra_set_sym_dur(s_tx, Tnew)
        _, y2 = trra_rx_single(
            trra_add_noise(trra_wchannel(s2, cir_w), 20, seed=42)
        )
        out, md = frac_outside(y2)
        ser_vs_T.append((float(Tns), out, md))
        print(f"  T={Tns:.0f} ns out={out:.4f} md={md:.3f}")
        if out < 0.002 and clean_T is None:
            clean_T = Tnew
            clean_y = y2
            print("clean at", Tns, "ns")
            break
    if clean_T is None:
        clean_T = 300e-9
        _, clean_y = trra_rx_single(
            trra_add_noise(trra_wchannel(trra_set_sym_dur(s_tx, clean_T), cir_w), 20, seed=42)
        )

    B_new = (1 + R) / clean_T / 1e6
    Rb = (1.0 / clean_T) / 1e6
    plt.figure(figsize=(4.8, 4.8))
    plt.plot(np.real(clean_y), np.imag(clean_y), "o", ms=2.5, alpha=0.55, color="C2")
    plt.axhline(0, color="k", lw=0.5)
    plt.axvline(0, color="k", lw=0.5)
    plt.xlim(-1.8, 1.8)
    plt.ylim(-1.8, 1.8)
    plt.gca().set_aspect("equal")
    plt.title(f"Konstelacja po zwiększeniu Tsym={clean_T*1e9:.0f} ns, SNR=20 dB")
    plt.xlabel("I")
    plt.ylabel("Q")
    savefig("rys4_4_konstelacja.png")

    s_clean = trra_wchannel(trra_set_sym_dur(s_tx, clean_T), cir_w)
    spc_n = trra_spectrum(s_clean, nfft=16384)
    Bn, fln, frn = main_lobe_width_mhz(spc_n)
    half_th = B_new / 2
    plot_spectrum(
        spc_n,
        f"Widmo po zwiększeniu Tsym ({clean_T*1e9:.0f} ns)",
        edge_mhz=[fln, frn],
        xlim=(-half_th * 1.6, half_th * 1.6),
        name="rys4_4_widmo.png",
    )

    # physics helpers for comments
    d_floor0 = d0[4]
    d_floorw = d_w[4]
    dd = d_floorw - d_floor0
    lam = C0 / fc
    g_lf0 = los_floor_gain(cir0)
    g_lfw = los_floor_gain(cir_w)

    code = (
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
        "h_worst": best_h,
        "out_worst": best_out,
        "out_h0": next(o for h, o, _, _ in curve if abs(h - h0) < 1e-9),
        "dh_cm": (best_h - h0) * 100,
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
        "B_new_measured_MHz": Bn,
        "Rb_Mbit_s": Rb,
        "code": code,
        "top_out": top,
        "ser_vs_T": ser_vs_T,
        "lambda_m": lam,
        "d_floor_delta_m": dd,
        "phase_floor_delta_rad": 2 * np.pi * dd / lam,
        "g_los_floor_init": g_lf0,
        "g_los_floor_worst": g_lfw,
        "g_los_floor_init_dB": 20 * np.log10(g_lf0),
        "g_los_floor_worst_dB": 20 * np.log10(g_lfw),
    }

    # ========== PUNKT 5 ==========
    s_ofdm = trra_sig_ofdm()
    Yall = trra_rx_ofdm(trra_add_noise(trra_wchannel(s_ofdm, cir1), 200, seed=0), [])
    spc = trra_spectrum(s_ofdm, nfft=16384)
    f = spc["f_Hz"]
    p = spc["psd_db"]
    mask = p > -20
    bw = float((f[mask][-1] - f[mask][0]) / 1e6) if np.any(mask) else 7.61
    bw_theory = 6817 * s_ofdm.df / 1e6
    metrics["p5"] = {"bw_MHz": bw, "bw_theory_MHz": bw_theory, "df_Hz": s_ofdm.df}
    plot_spectrum(spc, "Widmo sygnału OFDM (brak wpływu kanału)", xlim=(-6, 6), name="rys5_1_widmo.png")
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
    sel = [3406, 3407, 3408, 3409]
    freqs = [ofdm_carrier_freq_hz(k, s_ofdm.n_carriers, s_ofdm.df) for k in sel]
    # verify DC
    assert abs(ofdm_carrier_freq_hz(3408, s_ofdm.n_carriers, s_ofdm.df)) < 1e-6
    metrics["p6"] = {"subcarriers": sel, "freqs_Hz": freqs, "freqs_kHz": [f / 1e3 for f in freqs]}
    fade_depth_dB = 20 * np.log10((1 - 0.56) / (1 + 0.56))
    metrics["p6"]["fade_depth_dB"] = fade_depth_dB
    metrics["p6"]["GI_us"] = (s_ofdm.n_cp / s_ofdm.n_fft) * (s_ofdm.Tsym * 1e6)

    colors = ["C0", "C1", "C2", "C3"]
    for di, dus in enumerate([1, 10, 50, 80], start=1):
        del_s = dus * 1e-6
        cir = np.array([[0.0, del_s], [1.0, 0.56 * np.exp(1j * 0.2)]], dtype=complex)
        s_chan = trra_wchannel(s_ofdm, cir)
        Y = trra_rx_ofdm(trra_add_noise(s_chan, 200, seed=0), sel)
        spc = trra_spectrum(s_chan, nfft=16384)
        Hs = [H_two_ray(f, del_s) for f in freqs]
        metrics["p6"][f"delay_{dus}us"] = {
            "H_abs": [float(np.abs(H)) for H in Hs],
            "H_ang_rad": [float(np.angle(H)) for H in Hs],
        }
        plot_spectrum(
            spc,
            f"Widmo OFDM, Δτ₂={dus} μs",
            markers_mhz=[f / 1e6 for f in freqs],
            name=f"rys6_{di*3-2}_widmo.png",
            xlim=(-5, 5),
        )
        # zoom: enough fades visible
        zoom = 2.0 if dus == 1 else min(0.8, max(3.0 / dus, 0.05))
        plot_spectrum(
            spc,
            f"Powiększenie widma, Δτ₂={dus} μs",
            markers_mhz=[f / 1e6 for f in freqs],
            name=f"rys6_{di*3-1}_zoom.png",
            xlim=(-zoom, zoom) if dus == 1 else (
                np.mean([f / 1e6 for f in freqs]) - zoom,
                np.mean([f / 1e6 for f in freqs]) + zoom,
            ),
        )
        plt.figure(figsize=(5.2, 5.2))
        for ci, col in enumerate(colors):
            plt.plot(
                np.real(Y[:, ci]),
                np.imag(Y[:, ci]),
                "o",
                ms=3.0,
                alpha=0.55,
                color=col,
                label=f"k={sel[ci]} ({freqs[ci]/1e3:.3f} kHz)",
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
    print("DONE")
    print(json.dumps({k: metrics[k] for k in ["p1", "p4", "p5", "p6"] if k in metrics}, indent=2, default=float))


if __name__ == "__main__":
    main()

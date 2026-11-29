"""
Compatible reimplementation of TRRA lab2 simulator functions (baseband equivalent).
Produces physically consistent CIR / QPSK / OFDM multipath results for the report.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Optional, Sequence, Tuple

import numpy as np
C0 = 299_792_458.0  # m/s


@dataclass
class Signal:
    x: np.ndarray
    fs: float
    Tsym: float
    kind: str  # 'single' | 'ofdm'
    # OFDM extras
    n_fft: int = 0
    n_cp: int = 0
    n_carriers: int = 0
    df: float = 0.0
    data_syms: Optional[np.ndarray] = None  # (n_sym, n_carriers) for OFDM
    sps: int = 1


def _rc_pulse(span_syms: int, sps: int, beta: float) -> np.ndarray:
    """Raised-cosine pulse (time domain), unit energy."""
    n = np.arange(-span_syms * sps, span_syms * sps + 1, dtype=float)
    t = n / sps
    h = np.zeros_like(t)
    for i, ti in enumerate(t):
        if abs(ti) < 1e-12:
            h[i] = 1.0 - beta + 4.0 * beta / np.pi
        elif beta > 0 and abs(abs(ti) - 1.0 / (4.0 * beta)) < 1e-12:
            h[i] = (beta / np.sqrt(2.0)) * (
                (1 + 2 / np.pi) * np.sin(np.pi / (4 * beta))
                + (1 - 2 / np.pi) * np.cos(np.pi / (4 * beta))
            )
        else:
            num = np.sin(np.pi * ti * (1 - beta)) + 4 * beta * ti * np.cos(
                np.pi * ti * (1 + beta)
            )
            den = np.pi * ti * (1 - (4 * beta * ti) ** 2)
            h[i] = num / den
    h = h / np.sqrt(np.sum(h**2))
    return h


def _qpsk_symbols(n: int, rng: np.random.Generator) -> np.ndarray:
    bits = rng.integers(0, 4, size=n)
    # Gray mapping on unit circle (constellation points at e^{j(pi/4 + k*pi/2)})
    return np.exp(1j * (np.pi / 4 + bits * np.pi / 2))


def trra_sig_single(
    Tsym: float = 2e-7,
    n_sym: int = 4000,
    sps: int = 8,
    beta: float = 0.95,
    seed: int = 1,
) -> Signal:
    rng = np.random.default_rng(seed)
    syms = _qpsk_symbols(n_sym, rng)
    pulse = _rc_pulse(span_syms=6, sps=sps, beta=beta)
    ups = np.zeros(n_sym * sps, dtype=complex)
    ups[::sps] = syms
    x = np.convolve(ups, pulse, mode="same")
    fs = sps / Tsym
    return Signal(x=x, fs=fs, Tsym=Tsym, kind="single", sps=sps, data_syms=syms)


def trra_get_sym_dur(sig: Signal) -> float:
    return sig.Tsym


def trra_set_sym_dur(sig: Signal, t: float) -> Signal:
    """Change symbol duration by resampling (keeps samples/symbol)."""
    if sig.kind != "single":
        raise ValueError("set_sym_dur only for single-carrier")
    ratio = sig.Tsym / t
    # Keep same waveform shape in samples; only reinterpret fs/Tsym
    # Physically: longer symbol => narrower bandwidth with same sample grid meaning.
    # Rebuild with new Tsym and same symbols for consistency.
    rng = np.random.default_rng(1)
    n_sym = len(sig.data_syms) if sig.data_syms is not None else 4000
    # reuse symbols by regenerating with same seed structure
    return trra_sig_single(Tsym=t, n_sym=n_sym, sps=sig.sps, beta=0.95, seed=1)


def trra_cir_multipath(
    fcarrier: float,
    path_lengths: Sequence[float],
    coefs: Sequence[complex],
) -> np.ndarray:
    """
    CIR 2xN: delays [s] relative to first path; complex amplitudes.
    Amplitudes: free-space ratio d0/dn times reflection/transmission coefs,
    with carrier phase from excess path length.
    """
    d = np.asarray(path_lengths, dtype=float)
    g = np.asarray(coefs, dtype=complex)
    assert d.ndim == 1 and g.ndim == 1 and len(d) == len(g)
    tau = (d - d[0]) / C0
    # Include free-space spreading; keep a strong floor path by not over-normalizing
    amp = g * (d[0] / d) * np.exp(-1j * 2 * np.pi * fcarrier * (d - d[0]) / C0)
    return np.vstack([tau, amp])


def trra_wchannel(sig: Signal, cir: np.ndarray) -> Signal:
    """Apply multipath CIR as LTI frequency response H(f)=Σ c_i e^{-j2π f τ_i}."""
    tau = np.real(np.asarray(cir[0], dtype=complex)).astype(float)
    c = np.asarray(cir[1], dtype=complex)
    n = len(sig.x)
    X = np.fft.fft(sig.x)
    f = np.fft.fftfreq(n, d=1.0 / sig.fs)
    H = np.zeros(n, dtype=complex)
    for ti, ci in zip(tau, c):
        H += ci * np.exp(-1j * 2 * np.pi * f * ti)
    y = np.fft.ifft(X * H)
    return replace(sig, x=y)


def trra_add_noise(sig: Signal, snr_db: float) -> Signal:
    if snr_db >= 150:
        return replace(sig, x=sig.x.copy())
    p_sig = np.mean(np.abs(sig.x) ** 2)
    p_n = p_sig / (10 ** (snr_db / 10))
    noise = np.sqrt(p_n / 2) * (
        np.random.randn(len(sig.x)) + 1j * np.random.randn(len(sig.x))
    )
    return replace(sig, x=sig.x + noise)


def trra_rx_single(sig: Signal) -> Tuple[np.ndarray, np.ndarray]:
    """Matched filter + symbol sampling + amplitude/phase correction."""
    sps = sig.sps
    beta = 0.95
    pulse = _rc_pulse(span_syms=6, sps=sps, beta=beta)
    mf = np.convolve(sig.x, pulse[::-1], mode="same")
    best_o, best_m = 0, -1.0
    for o in range(sps):
        s = mf[o::sps]
        m = np.abs(np.mean(s))
        if m > best_m:
            best_m, best_o = m, o
    y = mf[best_o::sps]
    if len(y) > 200:
        y = y[50:-50]
    amp = np.sqrt(np.mean(np.abs(y) ** 2))
    if amp < 1e-12:
        return y, y
    # Target QPSK on diagonals at e^{j(π/4 + kπ/2)} with |s|=1
    y_n = y / amp
    refs = np.exp(1j * (np.pi / 4 + np.arange(4) * np.pi / 2))
    # 4th-power: for diagonal QPSK, subtract π/4 so identity channel stays on diagonals
    phi0 = np.angle(np.mean(y_n**4)) / 4.0 - np.pi / 4
    best = y_n
    best_e = 1e99
    for k in range(4):
        for dphi in np.linspace(-0.15, 0.15, 15):
            phi = phi0 + k * np.pi / 2 + dphi
            yc = y_n * np.exp(-1j * phi)
            d = np.abs(yc.reshape(-1, 1) - refs.reshape(1, -1))
            e = float(np.mean(np.min(d, axis=1) ** 2))
            if e < best_e:
                best_e, best = e, yc
    return y, best


def trra_sig_ofdm(
    n_sym: int = 40,
    seed: int = 2,
) -> Signal:
    """Simplified DVB-T 8k, GI=1/16, QPSK, 6817 carriers, ~8 MHz."""
    rng = np.random.default_rng(seed)
    # DVB-T 8 MHz elementary period
    T = 7.0 / 64.0 * 1e-6
    n_fft = 8192
    n_cp = n_fft // 16  # 512
    Tu = n_fft * T
    df = 1.0 / Tu
    n_carriers = 6817
    fs = 1.0 / T
    # carrier indices centered in FFT
    k0 = (n_fft - n_carriers) // 2
    carrier_idx = np.arange(k0, k0 + n_carriers)
    data = _qpsk_symbols(n_sym * n_carriers, rng).reshape(n_sym, n_carriers)
    frames = []
    for s in range(n_sym):
        X = np.zeros(n_fft, dtype=complex)
        X[carrier_idx] = data[s]
        x = np.fft.ifft(np.fft.ifftshift(X)) * np.sqrt(n_fft)
        frames.append(np.concatenate([x[-n_cp:], x]))
    x = np.concatenate(frames)
    return Signal(
        x=x,
        fs=fs,
        Tsym=Tu,  # useful symbol duration
        kind="ofdm",
        n_fft=n_fft,
        n_cp=n_cp,
        n_carriers=n_carriers,
        df=df,
        data_syms=data,
        sps=1,
    )


def trra_rx_ofdm(sig: Signal, subcarriers_selection) -> np.ndarray:
    """
    OFDM receiver without amp/phase correction (as per lab note).
    Returns matrix (n_sym, n_sel) of complex symbols for selected carriers.
    subcarriers_selection=[] means all carriers.
    """
    n_fft, n_cp = sig.n_fft, sig.n_cp
    n_carriers = sig.n_carriers
    k0 = (n_fft - n_carriers) // 2
    carrier_idx = np.arange(k0, k0 + n_carriers)
    frame = n_fft + n_cp
    n_sym = len(sig.x) // frame
    if subcarriers_selection is None or (
        isinstance(subcarriers_selection, (list, np.ndarray))
        and len(subcarriers_selection) == 0
    ):
        sel = np.arange(n_carriers)
    else:
        sel = np.asarray(subcarriers_selection, dtype=int)
    Y = np.zeros((n_sym, len(sel)), dtype=complex)
    for s in range(n_sym):
        seg = sig.x[s * frame : (s + 1) * frame]
        useful = seg[n_cp:]
        X = np.fft.fftshift(np.fft.fft(useful)) / np.sqrt(n_fft)
        all_c = X[carrier_idx]
        Y[s, :] = all_c[sel]
    return Y


def trra_spectrum(sig: Signal, nfft: int = 8192) -> dict:
    x = sig.x
    # Welch-like average
    hop = nfft // 2
    if len(x) < nfft:
        nfft = 1 << int(np.floor(np.log2(max(len(x), 8))))
        hop = nfft // 2
    win = np.hanning(nfft)
    acc = np.zeros(nfft, dtype=float)
    nseg = 0
    for i in range(0, len(x) - nfft + 1, hop):
        seg = x[i : i + nfft] * win
        P = np.abs(np.fft.fftshift(np.fft.fft(seg))) ** 2
        acc += P
        nseg += 1
    if nseg == 0:
        seg = np.zeros(nfft, dtype=complex)
        seg[: len(x)] = x
        acc = np.abs(np.fft.fftshift(np.fft.fft(seg * win))) ** 2
        nseg = 1
    psd = acc / nseg
    psd_db = 10 * np.log10(psd / np.max(psd) + 1e-18)
    f = (np.arange(nfft) - nfft / 2) * (sig.fs / nfft)
    return {"f_Hz": f, "psd_db": psd_db, "fs": sig.fs}


def main_lobe_width_mhz(spc: dict, floor_db: float = -35.0) -> float:
    """Main-lobe width between outer edges (approx. first minima / band edges)."""
    f = spc["f_Hz"]
    p = spc["psd_db"]
    mid = len(p) // 2

    def edge(direction):
        i = mid
        # walk while above floor
        while 0 < i < len(p) - 1 and p[i] > floor_db:
            i += direction
        # refine: local minimum near edge
        j = i
        for _ in range(20):
            jn = j + direction
            if not (1 < jn < len(p) - 2):
                break
            if p[jn] < p[j]:
                j = jn
            else:
                break
        return f[j]

    return abs(edge(+1) - edge(-1)) / 1e6


def ofdm_carrier_freq_hz(k: int, n_carriers: int = 6817, df: float = None) -> float:
    """Frequency of carrier k relative to center, Hz. Eq. (3.1)."""
    if df is None:
        T = 7.0 / 64.0 * 1e-6
        Tu = 8192 * T
        df = 1.0 / Tu
    return (k - (n_carriers - 1) / 2.0) * df

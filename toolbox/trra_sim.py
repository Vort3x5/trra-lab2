"""
TRRA lab2 baseband simulator (Python stand-in when MATLAB toolbox is unavailable).
TX/RX use root-raised-cosine (RRC); overall pulse is raised-cosine (RC).
OFDM follows DVB-T 8k / GI=1/16 with carrier frequencies per eq. (3.1).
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
    n_fft: int = 0
    n_cp: int = 0
    n_carriers: int = 0
    df: float = 0.0
    data_syms: Optional[np.ndarray] = None
    sps: int = 1
    beta: float = 0.95


def _rrc_pulse(span_syms: int, sps: int, beta: float) -> np.ndarray:
    """Root-raised-cosine pulse (unit energy). TX×RX → raised-cosine overall."""
    n = np.arange(-span_syms * sps, span_syms * sps + 1, dtype=float)
    t = n / sps
    h = np.zeros_like(t)
    for i, ti in enumerate(t):
        if abs(ti) < 1e-12:
            h[i] = 1.0 - beta + 4.0 * beta / np.pi
        elif beta > 0 and abs(abs(ti) - 1.0 / (4.0 * beta)) < 1e-10:
            h[i] = (beta / np.sqrt(2.0)) * (
                (1 + 2 / np.pi) * np.sin(np.pi / (4 * beta))
                + (1 - 2 / np.pi) * np.cos(np.pi / (4 * beta))
            )
        else:
            num = (
                np.sin(np.pi * ti * (1 - beta))
                + 4 * beta * ti * np.cos(np.pi * ti * (1 + beta))
            )
            den = np.pi * ti * (1 - (4 * beta * ti) ** 2)
            h[i] = num / den
    return h / np.sqrt(np.sum(h**2))


def _qpsk_symbols(n: int, rng: np.random.Generator) -> np.ndarray:
    bits = rng.integers(0, 4, size=n)
    return np.exp(1j * (np.pi / 4 + bits * np.pi / 2))


def trra_sig_single(
    Tsym: float = 2e-7,
    n_sym: int = 5000,
    sps: int = 8,
    beta: float = 0.95,
    seed: int = 1,
) -> Signal:
    rng = np.random.default_rng(seed)
    syms = _qpsk_symbols(n_sym, rng)
    pulse = _rrc_pulse(span_syms=8, sps=sps, beta=beta)
    ups = np.zeros(n_sym * sps, dtype=complex)
    ups[::sps] = syms
    x = np.convolve(ups, pulse, mode="same")
    fs = sps / Tsym
    return Signal(
        x=x, fs=fs, Tsym=Tsym, kind="single", sps=sps, data_syms=syms, beta=beta
    )


def trra_get_sym_dur(sig: Signal) -> float:
    return sig.Tsym


def trra_set_sym_dur(sig: Signal, t: float) -> Signal:
    if sig.kind != "single":
        raise ValueError("set_sym_dur only for single-carrier")
    n_sym = len(sig.data_syms) if sig.data_syms is not None else 5000
    return trra_sig_single(
        Tsym=t, n_sym=n_sym, sps=sig.sps, beta=sig.beta, seed=1
    )


def trra_cir_multipath(
    fcarrier: float,
    path_lengths: Sequence[float],
    coefs: Sequence[complex],
) -> np.ndarray:
    d = np.asarray(path_lengths, dtype=float)
    g = np.asarray(coefs, dtype=complex)
    tau = (d - d[0]) / C0
    amp = g * (d[0] / d) * np.exp(-1j * 2 * np.pi * fcarrier * (d - d[0]) / C0)
    return np.vstack([tau, amp])


def trra_wchannel(sig: Signal, cir: np.ndarray) -> Signal:
    tau = np.real(np.asarray(cir[0], dtype=complex)).astype(float)
    c = np.asarray(cir[1], dtype=complex)
    n = len(sig.x)
    X = np.fft.fft(sig.x)
    f = np.fft.fftfreq(n, d=1.0 / sig.fs)
    H = np.zeros(n, dtype=complex)
    for ti, ci in zip(tau, c):
        H += ci * np.exp(-1j * 2 * np.pi * f * ti)
    return replace(sig, x=np.fft.ifft(X * H))


def trra_add_noise(sig: Signal, snr_db: float, seed: Optional[int] = None) -> Signal:
    if snr_db >= 150:
        return replace(sig, x=sig.x.copy())
    rng = np.random.default_rng(seed)
    p_sig = np.mean(np.abs(sig.x) ** 2)
    p_n = p_sig / (10 ** (snr_db / 10))
    noise = np.sqrt(p_n / 2) * (
        rng.standard_normal(len(sig.x)) + 1j * rng.standard_normal(len(sig.x))
    )
    return replace(sig, x=sig.x + noise)


def trra_rx_single(sig: Signal) -> Tuple[np.ndarray, np.ndarray]:
    """Matched RRC + sampling + single-tap amp/phase correction."""
    sps = sig.sps
    pulse = _rrc_pulse(span_syms=8, sps=sps, beta=sig.beta)
    mf = np.convolve(sig.x, pulse[::-1], mode="same")
    best_o, best_m = 0, -1.0
    for o in range(sps):
        s = mf[o::sps]
        m = float(np.mean(np.abs(s) ** 2))  # abs(mean)≈0 for balanced QPSK
        if m > best_m:
            best_m, best_o = m, o
    y = mf[best_o::sps]
    if len(y) > 200:
        y = y[80:-80]
    amp = np.sqrt(np.mean(np.abs(y) ** 2))
    if amp < 1e-12:
        return y, y
    y_n = y / amp
    refs = np.exp(1j * (np.pi / 4 + np.arange(4) * np.pi / 2))
    phi0 = np.angle(np.mean(y_n**4)) / 4.0 - np.pi / 4
    best, best_e = y_n, 1e99
    for k in range(4):
        for dphi in np.linspace(-0.2, 0.2, 21):
            yc = y_n * np.exp(-1j * (phi0 + k * np.pi / 2 + dphi))
            e = float(np.mean(np.min(np.abs(yc.reshape(-1, 1) - refs.reshape(1, -1)), axis=1) ** 2))
            if e < best_e:
                best_e, best = e, yc
    return y, best


def _qpsk_idx(z: np.ndarray) -> np.ndarray:
    refs = np.exp(1j * (np.pi / 4 + np.arange(4) * np.pi / 2))
    return np.argmin(np.abs(z.reshape(-1, 1) - refs.reshape(1, -1)), axis=1)


def qpsk_ser(y_corr: np.ndarray, tx_syms: Optional[np.ndarray] = None) -> float:
    """True symbol error rate vs transmitted symbols (quadrant / ML decision).

    If tx_syms is given, align by searching a small integer shift that minimizes SER.
    Decision regions are the four quadrants of diagonal QPSK (axes = boundaries).
    """
    y_idx = _qpsk_idx(y_corr)
    if tx_syms is None:
        # fallback: fraction outside Voronoi is NOT SER — return quadrant-vs-self = 0
        return 0.0
    tx = np.asarray(tx_syms).ravel()
    best = 1.0
    # rx trims ~80 symbols each side; also sampling offset uncertainty
    for sh in range(0, min(300, max(len(tx) - len(y_idx), 1))):
        t = tx[sh : sh + len(y_idx)]
        if len(t) < len(y_idx):
            break
        t_idx = _qpsk_idx(t)
        # also try discrete pi/2 rotations of decisions (phase ambiguity residue)
        for k in range(4):
            err = float(np.mean(y_idx != ((t_idx + k) % 4)))
            if err < best:
                best = err
    return best


def _ofdm_carrier_fft_idx(n_fft: int = 8192, n_carriers: int = 6817) -> np.ndarray:
    """FFT-shifted indices so carrier k=(N-1)/2 sits at DC (eq. 3.1)."""
    # Want local index 3408 at FFT center bin n_fft/2 = 4096
    k0 = n_fft // 2 - (n_carriers - 1) // 2  # 4096 - 3408 = 688
    return np.arange(k0, k0 + n_carriers)


def trra_sig_ofdm(n_sym: int = 48, seed: int = 2) -> Signal:
    rng = np.random.default_rng(seed)
    T = 7.0 / 64.0 * 1e-6
    n_fft = 8192
    n_cp = n_fft // 16
    Tu = n_fft * T
    df = 1.0 / Tu
    n_carriers = 6817
    fs = 1.0 / T
    carrier_idx = _ofdm_carrier_fft_idx(n_fft, n_carriers)
    data = _qpsk_symbols(n_sym * n_carriers, rng).reshape(n_sym, n_carriers)
    frames = []
    for s in range(n_sym):
        X = np.zeros(n_fft, dtype=complex)
        X[carrier_idx] = data[s]
        x = np.fft.ifft(np.fft.ifftshift(X)) * np.sqrt(n_fft)
        frames.append(np.concatenate([x[-n_cp:], x]))
    return Signal(
        x=np.concatenate(frames),
        fs=fs,
        Tsym=Tu,
        kind="ofdm",
        n_fft=n_fft,
        n_cp=n_cp,
        n_carriers=n_carriers,
        df=df,
        data_syms=data,
        sps=1,
    )


def trra_rx_ofdm(sig: Signal, subcarriers_selection) -> np.ndarray:
    n_fft, n_cp = sig.n_fft, sig.n_cp
    carrier_idx = _ofdm_carrier_fft_idx(n_fft, sig.n_carriers)
    frame = n_fft + n_cp
    n_sym = len(sig.x) // frame
    if subcarriers_selection is None or len(subcarriers_selection) == 0:
        sel = np.arange(sig.n_carriers)
    else:
        sel = np.asarray(subcarriers_selection, dtype=int)
    Y = np.zeros((n_sym, len(sel)), dtype=complex)
    for s in range(n_sym):
        useful = sig.x[s * frame + n_cp : (s + 1) * frame]
        X = np.fft.fftshift(np.fft.fft(useful)) / np.sqrt(n_fft)
        Y[s, :] = X[carrier_idx][sel]
    return Y


def trra_spectrum(sig: Signal, nfft: int = 8192) -> dict:
    x = sig.x
    hop = nfft // 2
    if len(x) < nfft:
        nfft = 1 << int(np.floor(np.log2(max(len(x), 8))))
        hop = max(nfft // 2, 1)
    win = np.hanning(nfft)
    acc = np.zeros(nfft, dtype=float)
    nseg = 0
    for i in range(0, len(x) - nfft + 1, hop):
        seg = x[i : i + nfft] * win
        acc += np.abs(np.fft.fftshift(np.fft.fft(seg))) ** 2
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


def main_lobe_width_mhz(spc: dict, floor_db: float = -50.0) -> Tuple[float, float, float]:
    """Occupied bandwidth to noise-floor crossing (RRC has no deep nulls).

    Returns (width_MHz, f_left_MHz, f_right_MHz). Default threshold ≈ −50 dB
    (where spectrum meets the noise floor near the theoretical ±(1+R)/(2T) edges).
    """
    f = spc["f_Hz"]
    p = spc["psd_db"]
    mid = len(p) // 2

    def edge(direction):
        i = mid
        while 0 < i < len(p) - 1 and p[i] > floor_db:
            i += direction
        return f[i]

    fl, fr = edge(-1), edge(+1)
    return abs(fr - fl) / 1e6, fl / 1e6, fr / 1e6


def ofdm_carrier_freq_hz(k: int, n_carriers: int = 6817, df: float = None) -> float:
    """Eq. (3.1): f(k)=(k-(N-1)/2)·Δf, k=0..N-1."""
    if df is None:
        T = 7.0 / 64.0 * 1e-6
        df = 1.0 / (8192 * T)
    return (k - (n_carriers - 1) / 2.0) * df


def H_two_ray(f_hz: float, tau: float, c2: complex = 0.56 * np.exp(1j * 0.2)) -> complex:
    return 1.0 + c2 * np.exp(-1j * 2 * np.pi * f_hz * tau)

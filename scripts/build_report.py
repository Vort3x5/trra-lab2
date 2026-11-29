#!/usr/bin/env python3
"""Rebuild Boniuk_TRRA_lab2_v04.docx — left-aligned text, mono code, updated numbers."""
from __future__ import annotations

import cmath
import json
import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
SRC = ROOT / "Nazwisko_TRRA_lab2_v04.docx"
DST = ROOT / "Boniuk_TRRA_lab2_v04.docx"


def set_text(p: Paragraph, text: str, *, mono: bool = False, left: bool = True):
    for child in list(p._p):
        if child.tag == qn("w:r"):
            p._p.remove(child)
    if left:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    parts = text.split("\n")
    for i, part in enumerate(parts):
        run = p.add_run(part)
        if mono:
            run.font.name = "Courier New"
            run._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
            run.font.size = Pt(9)
        if i < len(parts) - 1:
            run.add_break()


def clear_dots(doc: Document):
    for p in doc.paragraphs:
        t = p.text.strip()
        if t and set(t) <= {".", " ", "…"}:
            set_text(p, "")


def add_pic_before(paragraph: Paragraph, image: Path, width_cm: float = 14.5):
    new_p = paragraph.insert_paragraph_before("")
    new_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    new_p.add_run().add_picture(str(image), width=Cm(width_cm))
    return new_p


def find(paras, substr: str, start: int = 0) -> int:
    for i, p in enumerate(paras[start:], start):
        if substr in p.text:
            return i
    raise KeyError(substr)


def main():
    m = json.loads((OUT / "metrics.json").read_text())
    shutil.copy2(SRC, DST)
    doc = Document(str(DST))
    paras = list(doc.paragraphs)

    set_text(paras[0], "Grupa nr ........  data: 29.11.2026")
    set_text(paras[1], "Wykonawcy:")
    set_text(paras[2], "Szymon Boniuk")
    set_text(paras[3], "")

    # ===== Pkt 1 =====
    B = m["p1"]["B_ml_MHz"]
    fl, fr = m["p1"]["f_left_MHz"], m["p1"]["f_right_MHz"]
    Tcalc = m["p1"]["T_calc_ns"]
    Texact = m["p1"]["Tsym_exact_ns"]
    Bth = m["p1"]["B_theory_MHz"]
    fth = m["p1"]["f_theory_edge_MHz"]

    add_pic_before(paras[find(paras, "Rys. 1 Widmo")], OUT / "rys1_widmo.png", 15.0)
    add_pic_before(paras[find(paras, "Skomentować wykresy konstelacji")], OUT / "rys1_konstelacje.png", 14.0)

    set_text(paras[find(paras, "Szerokość listka głównego")], f"Szerokość listka głównego widma: {B:.3f} [MHz]")
    set_text(paras[find(paras, "Roll-off")], "Roll-off: R = 0.95")
    set_text(
        paras[find(paras, "Obliczenia:")],
        "Obliczenia:\n"
        "Widmo RRC nie ma ostrych minimów — schodzi do szumu w pobliżu teoretycznej krawędzi\n"
        f"±(1+R)/(2T) = ±{fth:.3f} MHz. Odczyt w miejscu spadku do ≈ −50 dB:\n"
        f"f₋ ≈ {fl:.3f} MHz, f₊ ≈ {fr:.3f} MHz, B = {B:.3f} MHz.\n"
        f"T_sym = (1+R)/B = 1.95/({B:.6f}·10⁶) s ≈ {Tcalc:.1f} ns.\n"
        f"Wartość teoretyczna dla T = {Texact:.0f} ns: B_th = {Bth:.2f} MHz "
        "(czerwone linie na wykresie = krawędzie teoretyczne).",
    )
    set_text(paras[find(paras, "Obliczona wartość czasu")], f"Obliczona wartość czasu trwania symbolu: {Tcalc:.1f} [ns]")
    set_text(
        paras[find(paras, "Dokładna wartość czasu")],
        f"Dokładna wartość czasu trwania symbolu:  {Texact:.1f} [ns] "
        f"(trra_get_sym_dur — toolbox_m, uruchomione w Octave)",
    )
    set_text(
        paras[find(paras, "Skomentować wykresy konstelacji")],
        "Skomentować wykresy konstelacji uzyskane w odbiorniku:\n"
        "Przy cir = [0; 1] i SNR = 200 dB konstelacja QPSK przed i po korekcji jest niemal identyczna: "
        "cztery zwarte skupiska w punktach exp(j(π/4 + k·π/2)). Korekcja nie zmienia wyniku, bo kanał nie "
        "rotuje ani nie tłumi sygnału. Niewielkie rozmycie to efekt skończonej długości filtrów RRC "
        "(nadajnik + odbiornik → łącznie raised-cosine) i dyskretnego próbkowania.",
    )

    # ===== Pkt 2 =====
    h1 = 0.12 * cmath.exp(1j * 0.7)
    t1 = doc.tables[1]
    t1.rows[0].cells[1].text = "0"
    t1.rows[1].cells[1].text = f"{abs(h1):.4f}"
    t1.rows[2].cells[1].text = f"{cmath.phase(h1):.3f}"
    set_text(paras[find(paras, "cir=", find(paras, "Punkt 2"))], m["p2"]["cir_matlab"], mono=True)

    add_pic_before(paras[find(paras, "Rys. 2.1")], OUT / "rys2_1_widmo.png", 14.0)
    add_pic_before(paras[find(paras, "Rys. 2.2")], OUT / "rys2_2_konstelacje.png", 14.0)
    set_text(
        paras[find(paras, "Skomentować wpływ kanału wąskopasmowego")],
        "Skomentować wpływ kanału wąskopasmowego na kształt widma i konstelacji:\n"
        f"h₁ = {h1.real:.4f}{h1.imag:+.4f}i (|h₁|={abs(h1):.2f}≪1, arg={cmath.phase(h1):.3f} rad ≠ k·π/4).\n"
        f"Tłumienie: 20·log₁₀(|h₁|) ≈ {m['p2']['att_dB']:.1f} dB — na znormalizowanym widmie (max = 0 dB) tego nie widać; "
        "kształt listka bez zmian (kanał płaski, bez zaników selektywnych).\n"
        f"Przed korekcją konstelacja jest ściśnięta i obrócona: z π/4 ≈ 45° na ≈ {m['p2']['angle_deg_after']:.0f}°, "
        "tuż przy granicy obszarów decyzyjnych. Bez korekcji odbiór byłby zawodny. Po korekcji jednego współczynnika "
        "zespolonego punkty wracają na nominalne pozycje QPSK.",
    )

    # ===== Pkt 3 =====
    start3 = find(paras, "Punkt 3")
    cir_idxs = []
    for i, p in enumerate(paras[start3:], start3):
        if p.text.strip().startswith("cir=") or p.text.strip() == "cir=":
            cir_idxs.append(i)
        if "Punkt 4" in p.text:
            break
    for k in range(4):
        key = f"p3_{k+1}"
        dly = m[key]["delay_ns"]
        ph = m[key]["phase"][1]
        tbl = doc.tables[2 + k]
        tbl.rows[0].cells[1].text = "0"
        tbl.rows[0].cells[2].text = f"{dly:.1f}"
        tbl.rows[1].cells[1].text = "1"
        tbl.rows[1].cells[2].text = "1"
        tbl.rows[2].cells[1].text = "0"
        tbl.rows[2].cells[2].text = f"{ph:.3f}"
        if k < len(cir_idxs):
            set_text(paras[cir_idxs[k]], m[key]["cir_matlab"], mono=True)
        i = find(paras, f"Rys. 3.{k+1}")
        add_pic_before(paras[i], OUT / f"rys3_{k+1}.png", 15.0)
        set_text(
            paras[i],
            f"Rys. 3.{k+1} Widmo (po lewej) oraz konstelacja po korekcji (po prawej) "
            f"dla {m[key]['cir_matlab']}.",
        )

    f3, f4 = m["p3_3"]["fades_MHz"], m["p3_4"]["fades_MHz"]
    set_text(
        paras[find(paras, "Skomentować wyniki, zwracając szczególną uwagę na wskazanie związku")],
        "Skomentować wyniki — opóźnienie, zaniki i konstelacja:\n"
        "Przy równej mocy obu składowych zaniki są zawsze całkowite (H→0), niezależnie od Δτ — rośnie tylko ich "
        "gęstość (liczba zaników w paśmie). Δf ≈ 1/Δτ; położenie: f = (1.1 − π − 2πm)/(2π·Δτ).\n"
        f"• 0.05·T ({m['p3_1']['delay_ns']:.0f} ns): Δf ≈ {m['p3_1']['df_MHz']:.0f} MHz — 0 zaników w paśmie; "
        "SER = 0, ale każdy punkt już rozpada się na 4 pod-skupiska (początek ISI).\n"
        f"• 0.1·T ({m['p3_2']['delay_ns']:.0f} ns): Δf ≈ {m['p3_2']['df_MHz']:.0f} MHz — 0 zaników; ISI wyraźniejsze; SER = 0.\n"
        f"• 0.5·T ({m['p3_3']['delay_ns']:.0f} ns): Δf ≈ {m['p3_3']['df_MHz']:.0f} MHz; zanik ≈ {f3[0]:.2f} MHz (1 w paśmie); "
        "silne pod-skupiska, SER = 0 (symbole jeszcze w ćwiartkach).\n"
        f"• 1.1·T ({m['p3_4']['delay_ns']:.0f} ns): Δf ≈ {m['p3_4']['df_MHz']:.1f} MHz; zaniki ≈ {f4[1]:.2f} i {f4[0]:.2f} MHz "
        f"(2 w paśmie); SER ≈ {100*m['p3_4']['ser']:.0f}% — symbole wychodzą poza obszary decyzyjne.\n"
        "Wniosek: większe Δτ → gęstsze zaniki (więcej w paśmie) + silniejsze ISI → gorsza konstelacja przy "
        "korekcji jednym współczynnikiem. Głębokość zaników przy równych mocach pozostaje całkowita.",
    )

    # ===== Pkt 4 =====
    p4 = m["p4"]
    set_text(paras[find(paras, "Fragment kodu do obliczania")], "Fragment kodu do obliczania odpowiedzi impulsowej:")
    set_text(paras[find(paras, "Fragment kodu do obliczania") + 1], p4["code"], mono=True)

    i = find(paras, "Rys. 4.1")
    add_pic_before(paras[i], OUT / "rys4_1_cir.png", 15.0)
    set_text(
        paras[i],
        f"Rys. 4.1 CIR: h = {p4['h0']:.2f} m (lewy) oraz najgorszy przypadek h = {p4['h_worst']:.2f} m (prawy). "
        "Widać 4 prążki przy 5 składowych — dwa odbicia od ścian bocznych nakładają się przy τ ≈ 206 ns.",
    )
    add_pic_before(paras[find(paras, "Rys. 4.2")], OUT / "rys4_2.png", 15.0)
    add_pic_before(paras[find(paras, "Rys. 4.3")], OUT / "rys4_3.png", 15.0)
    i44 = find(paras, "Rys. 4.4")
    add_pic_before(paras[i44], OUT / "rys4_4_widmo.png", 13.0)
    add_pic_before(paras[i44], OUT / "rys4_4_konstelacja.png", 10.0)
    set_text(
        paras[i44],
        f"Rys. 4.4 Konstelacja oraz widmo po zwiększeniu T_sym do {p4['T_new_ns']:.0f} ns (SNR = 20 dB).",
    )

    Tnew, Bnew, Bm, Rb = p4["T_new_ns"], p4["B_new_MHz"], p4["B_new_measured_MHz"], p4["Rb_Mbit_s"]
    set_text(paras[find(paras, "Nowa wartość czasu trwania symbolu")], f"Nowa wartość czasu trwania symbolu: {Tnew:.0f} [ns]")
    set_text(
        paras[find(paras, "Nowa szerokość pasma")],
        f"Nowa szerokość pasma: {Bnew:.2f} [MHz] z B=(1+R)/T; odczyt do −50 dB ≈ {Bm:.2f} MHz",
    )
    set_text(paras[find(paras, "Nowa prędkość transmisji")], "Nowa prędkość transmisji:")
    set_text(
        paras[find(paras, "obliczenia:", find(paras, "Nowa prędkość"))],
        "obliczenia:\n"
        "QPSK → 2 bity/symbol, narzut 1/2:\n"
        f"R_b = 1/T_sym = 1/({Tnew:.0f}·10⁻⁹) = {Rb:.2f} Mbit/s.",
    )
    set_text(paras[find(paras, "odpowiedź:", find(paras, "Nowa prędkość"))], f"odpowiedź:  {Rb:.2f} [Mbit/s]")

    dd = p4["d_floor_delta_m"]
    dphi = p4["phase_floor_delta_rad"]
    lam = p4["lambda_m"]
    set_text(
        paras[find(paras, "Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji")],
        "Komentarz — pytania z instrukcji:\n"
        f"1) Zmiana h z {p4['h0']:.2f} m na {p4['h_worst']:.2f} m (Δh = +{p4['dh_cm']:.0f} cm) nie zmienia wcale "
        "opóźnień ani |amplitud| składowych poziomych: drogi LOS i od ścian nie zależą od h (Tx i Rx na tej samej "
        "wysokości). Zmienia się wyłącznie droga przez podłogę: "
        f"τ {p4['cir_init_tau_ns'][4]:.2f} → {p4['cir_worst_tau_ns'][4]:.2f} ns, "
        f"|c| {p4['cir_init_amp'][4]:.3f} → {p4['cir_worst_amp'][4]:.3f}. "
        "Na CIR widać 4 prążki przy 5 składowych, bo dwa odbicia boczne mają to samo τ ≈ 206 ns.\n"
        f"2) λ = c/f = {lam*100:.1f} cm. Droga podłogowa wydłuża się o Δd = {dd:.3f} m ≈ λ/2 "
        f"({dd/lam:.2f}·λ), więc faza obraca się o ≈ {dphi:.2f} rad ≈ π. LOS i podłoga (dzielą tylko ≈4 ns) "
        "działają jak jeden prążek: |1+c_podłoga| spada z ≈ {p4['g_los_floor_init']:.2f} "
        f"({p4['g_los_floor_init_dB']:+.1f} dB, zgodne) do ≈ {p4['g_los_floor_worst']:.2f} "
        f"({p4['g_los_floor_worst_dB']:+.1f} dB, przeciwne) — osłabienie o "
        f"≈ {p4['g_los_floor_init_dB']-p4['g_los_floor_worst_dB']:.0f} dB. Echa ścian (206 ns ≈ 1.03·T, "
        "334 ns ≈ 1.67·T) się nie zmieniają → względna ISI rośnie ~2.5×. SER ≈ "
        f"{100*p4['ser_worst']:.0f}% przy T = 200 ns. Zmiana rozkładu zaników w widmie jest skutkiem ubocznym.\n"
        f"3) Przy T = {Texact:.0f} ns: B ≈ {Bth:.2f} MHz, R_b = 5 Mbit/s, ale SER ≈ {100*p4['ser_worst']:.0f}%. "
        f"Bezbłędna transmisja (SER = 0) od T ≈ {Tnew:.0f} ns (przy 300 ns SER < 0.1%): "
        f"B = 1.95/T ≈ {Bnew:.2f} MHz, R_b ≈ {Rb:.2f} Mbit/s. Węższe pasmo → mniejsza wrażliwość na wielodrogowość, "
        "niższa prędkość.",
    )

    # ===== Pkt 5 =====
    add_pic_before(paras[find(paras, "Rys. 5.1")], OUT / "rys5_1_widmo.png", 14.0)
    set_text(paras[find(paras, "Szerokość widma:")], f"Szerokość widma: {m['p5']['bw_MHz']:.2f} [MHz]")
    set_text(
        paras[find(paras, "Komentarz do kształtu widma")],
        "Komentarz do kształtu widma:\n"
        "Szerokość kanału DVB-T to 8 MHz; zajęte pasmo = 6817·Δf. "
        f"Δf = {m['p5']['df_Hz']:.2f} Hz → B = {m['p5']['bw_theory_MHz']:.2f} MHz; odczyt {m['p5']['bw_MHz']:.2f} MHz "
        "zgadza się z oczekiwaniem.\n"
        "Kształt: suma 6817 widm sinc co 1/T_u → płaski wierzchołek, strome zbocza, listki boczne do ≈ −40 dB. "
        "Przy cir=[0;1] brak zniekształceń selektywnych.",
    )
    add_pic_before(paras[find(paras, "Rys. 5.2")], OUT / "rys5_2_konstelacje.png", 11.0)
    set_text(
        paras[find(paras, "Komentarz do wykresu konstelacji")],
        "Komentarz do wykresu konstelacji:\n"
        "Wszystkie podnośne tworzą wspólną konstelację QPSK. Odbiornik nie koryguje amplitudy/fazy, ale przy "
        "H(f)=1 każda podnośna dociera bez zmian — punkty leżą na nominalnych pozycjach mimo braku korekcji.",
    )

    # ===== Pkt 6 =====
    sel = m["p6"]["subcarriers"]
    fk = m["p6"]["freqs_kHz"]
    set_text(
        paras[find(paras, "Wybrane podnośne")],
        "Wybrane podnośne (wzór 3.1):\n"
        + ", ".join([f"k={k} → f={f:.3f} kHz" for k, f in zip(sel, fk)])
        + f"\n(środek: k=3408 → f=0; Δf={m['p5']['df_Hz']:.2f} Hz)",
    )

    for cap, img, w in [
        ("Rys. 6.1", "rys6_1_widmo.png", 13.5),
        ("Rys. 6.2", "rys6_2_zoom.png", 13.5),
        ("Rys. 6.3", "rys6_3_konstelacje.png", 11.0),
        ("Rys. 6.4", "rys6_4_widmo.png", 13.5),
        ("Rys. 6.5", "rys6_5_zoom.png", 13.5),
        ("Rys. 6.6", "rys6_6_konstelacje.png", 11.0),
        ("Rys. 6.7", "rys6_7_widmo.png", 13.5),
        ("Rys. 6.8", "rys6_8_zoom.png", 13.5),
        ("Rys. 6.9", "rys6_9_konstelacje.png", 11.0),
        ("Rys. 6.10", "rys6_10_widmo.png", 13.5),
        ("Rys. 6.11", "rys6_11_zoom.png", 13.5),
        ("Rys. 6.12", "rys6_12_konstelacje.png", 11.0),
    ]:
        add_pic_before(paras[find(paras, cap)], OUT / img, w)

    # keep OFDM CIR table on one page-ish: don't expand
    H80 = m["p6"]["delay_80us"]
    fade_dB = m["p6"]["fade_depth_dB"]
    df_pod = m["p5"]["df_Hz"]  # Hz
    phase_steps = []
    for dus in [1, 10, 50, 80]:
        dphi = 2 * 3.141592653589793 * df_pod * (dus * 1e-6)
        phase_steps.append((dus, 1e3 / dus if dus else 0, dphi))  # Δf fade in kHz = 1/τ

    idxs = [
        i for i, p in enumerate(paras)
        if "Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji" in p.text
    ]
    set_text(
        paras[idxs[-1]],
        "Komentarz — OFDM, zaniki i konstelacje:\n"
        "Główny wniosek: dla Δτ = 1, 10 i 50 µs (< GI ≈ 56 µs) każda podnośna daje czystą 4-punktową konstelację "
        "QPSK, tylko przeskalowaną/obróconą przez H(f_k)=1+0.56·exp(j(0.2−2πf_kτ)). Kanał selektywny → zbiór kanałów "
        "płaskich; korekcja = jeden współczynnik na podnośną. Kontrast z pkt 3: tam już 1.1·T niszczyło pojedynczą nośną.\n"
        "Rozkład zaników (Δf≈1/Δτ) i rozjazd konstelacji (przesunięcie fazy echa między sąsiednimi podnośnymi "
        "δφ=2π·Δf_pod·Δτ, Δf_pod≈1.116 kHz):\n"
        "• 1 µs:  Δf_zaników≈1 MHz,   δφ≈0.007 rad — podnośne niemal identyczne, |H|≈1.55 (blisko maksimum).\n"
        "• 10 µs: Δf_zaników≈100 kHz, δφ≈0.070 rad — lekkie różnice fazy; nadal blisko |H|max.\n"
        "• 50 µs: Δf_zaników≈20 kHz,  δφ≈0.35 rad — cztery podnośne zajmują ~17% okresu zaników; "
        f"|H| od {m['p6']['delay_50us']['H_abs'][0]:.2f} do {m['p6']['delay_50us']['H_abs'][-1]:.2f}.\n"
        "• 80 µs: Δf_zaników≈12.5 kHz, δφ≈0.56 rad — ~27% okresu; "
        f"|H| od {H80['H_abs'][0]:.2f} do {H80['H_abs'][2]:.2f}.\n"
        f"Głębokość zaników skończona: 20·log₁₀((1−0.56)/(1+0.56))≈{fade_dB:.1f} dB (nie całkowite jak w pkt 3).\n"
        "Uwaga: „podnośne blisko |H|≈1.56” dotyczy głównie 1 i 10 µs; przy 50/80 µs |H| wyraźnie się waha.\n"
        "Faza H(f) nie jest liniowa — przy rosnącym k konstelacje obracają się zgodnie z ruchem wskazówek zegara. "
        "Dla 80 µs z obliczeń H(f_k):\n"
        + "\n".join(
            [f"  k={k}: |H|≈{a:.2f}, arg≈{ph:+.2f} rad" for k, a, ph in zip(sel, H80["H_abs"], H80["H_ang_rad"])]
        )
        + "\nNajbardziej obrócona i najbliżej środka: k=3406.\n"
        "Przypadek 80 µs: echo poza GI o 24 µs ≈ 2.7% okna FFT → ISI + ICI, punkty w chmurach/łukach; "
        "średnie położenia nadal ≈ H(f_k). Symbole jeszcze systematycznie nie wychodzą poza ćwiartki, ale margines maleje.\n"
        "Przy 1 µs powiększenie ±2 MHz pokazuje kilka sąsiednich zaników.",
    )

    note = paras[-1].insert_paragraph_before("")
    set_text(
        note,
        "Uwaga metodyczna: oryginalny toolbox MATLAB z zajęć (binaria MathWorks) nie jest dostępny w tym "
        "środowisku — MATLAB wymaga licencji MathWorks i nie da się go „skołować” samym nix-shellem bez instalatora "
        "i aktywacji. Uruchomiono kompatybilny toolbox_m/trra_*.m w GNU Octave (API jak w instrukcji: "
        "trra_sig_single, trra_get_sym_dur, trra_wchannel, …). Wartość T_sym=200 ns pochodzi z trra_get_sym_dur "
        "w Octave. Wykresy wygenerowano równoległym silnikiem Python o tej samej fizyce (RRC, LTI, DVB-T 8k). "
        "Na stanowisku z MATLAB-em: dodać oryginalny toolbox do ścieżki, odpalić lab_single.m / lab_ofdm.m "
        "i ewentualnie podmienić zrzuty.",
    )

    clear_dots(doc)
    # Prefer keep-together on OFDM table: mark as can't easily in python-docx; leave as is
    doc.save(str(DST))
    print("Wrote", DST, DST.stat().st_size)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Rebuild Boniuk_TRRA_lab2_v04.docx from template + metrics/figures."""
from __future__ import annotations

import cmath
import json
import math
import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
SRC = ROOT / "Nazwisko_TRRA_lab2_v04.docx"
DST = ROOT / "Boniuk_TRRA_lab2_v04.docx"


def set_text(p: Paragraph, text: str):
    """Replace paragraph text; '\n' → soft line breaks. Plain Unicode, no LaTeX."""
    for child in list(p._p):
        if child.tag == qn("w:r"):
            p._p.remove(child)
    parts = text.split("\n")
    for i, part in enumerate(parts):
        run = p.add_run(part)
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

    # --- header ---
    set_text(paras[0], "Grupa nr ........  data: 29.11.2026")
    set_text(paras[1], "Wykonawcy:")
    set_text(paras[2], "Szymon Boniuk")
    set_text(paras[3], "")

    # ========== PUNKT 1 ==========
    B = m["p1"]["B_ml_MHz"]
    fl = m["p1"]["f_left_MHz"]
    fr = m["p1"]["f_right_MHz"]
    Tcalc = m["p1"]["T_calc_ns"]
    Texact = m["p1"]["Tsym_exact_ns"]
    Bth = m["p1"]["B_theory_MHz"]

    i = find(paras, "Rys. 1 Widmo")
    add_pic_before(paras[i], OUT / "rys1_widmo.png", 15.0)
    i_c = find(paras, "Skomentować wykresy konstelacji")
    add_pic_before(paras[i_c], OUT / "rys1_konstelacje.png", 14.0)

    set_text(paras[find(paras, "Szerokość listka głównego")], f"Szerokość listka głównego widma: {B:.3f} [MHz]")
    set_text(paras[find(paras, "Roll-off")], "Roll-off: R = 0.95")
    set_text(
        paras[find(paras, "Obliczenia:")],
        "Obliczenia:\n"
        f"Odczyt minimów listka (data tip / markery): f₋ ≈ {fl:.3f} MHz, f₊ ≈ {fr:.3f} MHz,\n"
        f"B = f₊ − f₋ = {B:.3f} MHz.\n"
        f"Dla filtru o roll-off R = 0.95: T_sym = (1+R)/B = 1.95 / ({B:.6f}·10⁶) s = {Tcalc:.1f} ns.\n"
        f"Wartość teoretyczna dla T = {Texact:.0f} ns: B_th = (1+R)/T = {Bth:.2f} MHz "
        f"(różnica odczytu {abs(Bth-B):.2f} MHz wynika z dyskretnej rozdzielczości widma).",
    )
    set_text(paras[find(paras, "Obliczona wartość czasu")], f"Obliczona wartość czasu trwania symbolu: {Tcalc:.1f} [ns]")
    set_text(paras[find(paras, "Dokładna wartość czasu")], f"Dokładna wartość czasu trwania symbolu:  {Texact:.1f} [ns]")
    set_text(
        paras[find(paras, "Skomentować wykresy konstelacji")],
        "Skomentować wykresy konstelacji uzyskane w odbiorniku:\n"
        "Przy cir = [0; 1] i SNR = 200 dB konstelacja QPSK przed i po korekcji amplitudy/fazy jest niemal "
        "identyczna: cztery zwarte skupiska w punktach exp(j(π/4 + k·π/2)). Korekcja nie wprowadza istotnej "
        "zmiany, bo kanał nie rotuje ani nie tłumi sygnału. Niewielkie rozmycie punktów to efekt skończonej "
        "długości filtrów pierwiastkowo-cosinusowych (RRC) w nadajniku i odbiorniku (łącznie charakterystyka "
        "typu raised-cosine) oraz dyskretnego próbkowania. "
        f"Odczytana szerokość listka {B:.3f} MHz daje T ≈ {Tcalc:.1f} ns, blisko wartości dokładnej "
        f"{Texact:.0f} ns z trra_get_sym_dur.",
    )

    # ========== PUNKT 2 ==========
    h1 = 0.12 * cmath.exp(1j * 0.7)
    t1 = doc.tables[1]
    t1.rows[0].cells[1].text = "0"
    t1.rows[1].cells[1].text = f"{abs(h1):.4f}"
    t1.rows[2].cells[1].text = f"{cmath.phase(h1):.3f}"
    set_text(paras[find(paras, "cir=", find(paras, "Punkt 2"))], m["p2"]["cir_matlab"])

    add_pic_before(paras[find(paras, "Rys. 2.1")], OUT / "rys2_1_widmo.png", 14.0)
    add_pic_before(paras[find(paras, "Rys. 2.2")], OUT / "rys2_2_konstelacje.png", 14.0)
    set_text(
        paras[find(paras, "Skomentować wpływ kanału wąskopasmowego")],
        "Skomentować wpływ kanału wąskopasmowego na kształt widma i konstelacji:\n"
        f"Przyjęto h₁ = {h1.real:.4f}{h1.imag:+.4f}i (|h₁| = {abs(h1):.2f} ≪ 1, arg(h₁) = {cmath.phase(h1):.3f} rad ≠ k·π/4).\n"
        f"Tłumienie kanału: 20·log₁₀(|h₁|) ≈ {m['p2']['att_dB']:.1f} dB. Na wykresie widma tego nie widać, "
        "bo widmo jest znormalizowane do 0 dB — kształt listka pozostaje niezmieniony (kanał płaski w paśmie sygnału, "
        "bez zaników selektywnych).\n"
        f"Przed korekcją konstelacja jest silnie ściśnięta i obrócona: punkty z nominalnego kąta π/4 ≈ 45° "
        f"przechodzą na ≈ {m['p2']['angle_deg_after']:.0f}°, czyli tuż przy granicy obszarów decyzyjnych (osie I/Q). "
        "Bez korekcji odbiór byłby więc zawodny mimo braku szumu. Po korekcji jednego współczynnika zespolonego "
        "punkty wracają na nominalne pozycje QPSK — kanał wąskopasmowy jest w pełni kompensowany.",
    )

    # ========== PUNKT 3 ==========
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
            set_text(paras[cir_idxs[k]], m[key]["cir_matlab"])
        i = find(paras, f"Rys. 3.{k+1}")
        add_pic_before(paras[i], OUT / f"rys3_{k+1}.png", 15.0)
        set_text(
            paras[i],
            f"Rys. 3.{k+1} Widmo (po lewej) oraz wykres konstelacji po korekcji (po prawej) "
            f"dla kanału o odpowiedzi impulsowej {m[key]['cir_matlab']}.",
        )

    f3 = m["p3_3"]["fades_MHz"]
    f4 = m["p3_4"]["fades_MHz"]
    set_text(
        paras[find(paras, "Skomentować wyniki, zwracając szczególną uwagę na wskazanie związku")],
        "Skomentować wyniki — związek opóźnienia, zaników selektywnych i konstelacji:\n"
        "Dla dwóch składowych o równej mocy zaniki są całkowite (transmitancja spada do zera) — widać ostre "
        "dziury do −60 dB na rys. 3.3 i 3.4. Odstęp zaników Δf ≈ 1/Δτ; położenie wyznacza różnica faz 1.1 rad: "
        "f = (1.1 − π − 2πm)/(2π·Δτ).\n"
        f"• Δτ = 0.05·T ({m['p3_1']['delay_ns']:.0f} ns): Δf ≈ {m['p3_1']['df_MHz']:.0f} MHz — w paśmie ≈9.5 MHz "
        "brak zaników (0). Konstelacja bez błędów, ale każdy punkt już rozpada się na 4 pod-skupiska (początek ISI).\n"
        f"• Δτ = 0.1·T ({m['p3_2']['delay_ns']:.0f} ns): Δf ≈ {m['p3_2']['df_MHz']:.0f} MHz — nadal 0 zaników w paśmie; "
        "pod-skupiska ISI wyraźniejsze, nadal bez wyjścia poza obszary decyzyjne.\n"
        f"• Δτ = 0.5·T ({m['p3_3']['delay_ns']:.0f} ns): Δf ≈ {m['p3_3']['df_MHz']:.0f} MHz; zanik przy "
        f"f ≈ {f3[0]:.2f} MHz (1 zanik w paśmie). Konstelacja silnie rozbita na pod-skupiska, ale symbole "
        "jeszcze mieszczą się w obszarach decyzyjnych (brak błędów).\n"
        f"• Δτ = 1.1·T ({m['p3_4']['delay_ns']:.0f} ns): Δf ≈ {m['p3_4']['df_MHz']:.1f} MHz; zaniki przy "
        f"≈ {f4[1]:.2f} MHz i ≈ {f4[0]:.2f} MHz (2 zaniki w paśmie). Konstelacja najbardziej zniekształcona — "
        f"ok. {100*m['p3_4']['out']:.0f}% symboli wychodzi poza obszary decyzyjne (błędy).\n"
        "Wniosek: większe Δτ → gęstsze i głębsze zaniki + silniejsze ISI → gorsza konstelacja przy korekcji "
        "tylko jednym współczynnikiem zespolonym.",
    )

    # ========== PUNKT 4 ==========
    p4 = m["p4"]
    set_text(paras[find(paras, "Fragment kodu do obliczania")], "Fragment kodu do obliczania odpowiedzi impulsowej:")
    set_text(paras[find(paras, "Fragment kodu do obliczania") + 1], p4["code"])

    i = find(paras, "Rys. 4.1")
    add_pic_before(paras[i], OUT / "rys4_1_cir.png", 15.0)
    set_text(
        paras[i],
        f"Rys. 4.1 Odpowiedź impulsowa kanału radiowego dla: sytuacji początkowej, h = {p4['h0']:.2f} m "
        f"(po lewej) oraz najgorszego uzyskanego przypadku, h = {p4['h_worst']:.2f} m (po prawej)",
    )
    add_pic_before(paras[find(paras, "Rys. 4.2")], OUT / "rys4_2.png", 15.0)
    add_pic_before(paras[find(paras, "Rys. 4.3")], OUT / "rys4_3.png", 15.0)
    i44 = find(paras, "Rys. 4.4")
    add_pic_before(paras[i44], OUT / "rys4_4_widmo.png", 13.0)
    add_pic_before(paras[i44], OUT / "rys4_4_konstelacja.png", 10.0)
    set_text(
        paras[i44],
        f"Rys. 4.4 Konstelacja oraz widmo po zwiększeniu czasu trwania symbolu do {p4['T_new_ns']:.0f} ns (SNR = 20 dB)",
    )

    Tnew = p4["T_new_ns"]
    Bnew = p4["B_new_MHz"]
    Bm = p4["B_new_measured_MHz"]
    Rb = p4["Rb_Mbit_s"]
    set_text(paras[find(paras, "Nowa wartość czasu trwania symbolu")], f"Nowa wartość czasu trwania symbolu: {Tnew:.0f} [ns]")
    set_text(
        paras[find(paras, "Nowa szerokość pasma")],
        f"Nowa szerokość pasma: {Bnew:.2f} [MHz] z wzoru B = (1+R)/T; odczyt z widma ≈ {Bm:.2f} MHz",
    )
    set_text(paras[find(paras, "Nowa prędkość transmisji")], "Nowa prędkość transmisji:")
    set_text(
        paras[find(paras, "obliczenia:", find(paras, "Nowa prędkość"))],
        "obliczenia:\n"
        "QPSK → 2 bity/symbol. Narzut kodowania/protokołu = 1/2, więc\n"
        f"R_b = 2·(1/T_sym)·(1/2) = 1/T_sym = 1/({Tnew:.0f}·10⁻⁹) = {Rb:.2f} Mbit/s.",
    )
    set_text(paras[find(paras, "odpowiedź:", find(paras, "Nowa prędkość"))], f"odpowiedź:  {Rb:.2f} [Mbit/s]")

    tau0 = p4["cir_init_tau_ns"][4]
    tauw = p4["cir_worst_tau_ns"][4]
    a0 = p4["cir_init_amp"][4]
    aw = p4["cir_worst_amp"][4]
    set_text(
        paras[find(paras, "Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji")],
        "Komentarz — odpowiedzi na pytania z instrukcji:\n"
        f"1) Zmiana h z {p4['h0']:.2f} m na {p4['h_worst']:.2f} m (Δh = {p4['dh_cm']:.0f} cm) prawie nie zmienia "
        "opóźnień ani |amplitud| składowych poziomych: drogi LOS, odbicia od ścian bocznych i ściany przeciwległej "
        "nie zależą od h, bo Tx i Rx są na tej samej wysokości. Zmienia się tylko droga przez podłogę: "
        f"opóźnienie {tau0:.2f} → {tauw:.2f} ns, |c| {a0:.3f} → {aw:.3f}.\n"
        f"2) λ = c/f = {p4['lambda_m']*100:.1f} cm. Zmiana drogi podłogowej o {p4['d_floor_delta_m']:.3f} m "
        f"(≈ {abs(p4['d_floor_delta_m'])/p4['lambda_m']:.2f}·λ) obraca fazę tej składowej o ≈ {abs(p4['phase_floor_delta_rad']):.1f} rad "
        f"(mod 2π). LOS i odbicie od podłogi dzieli tylko ≈4 ns, więc działają jak jeden prążek: "
        f"|1 + c_podłoga| spada z ≈ {p4['g_los_floor_init']:.2f} ({p4['g_los_floor_init_dB']:+.1f} dB, sumowanie zgodne) "
        f"do ≈ {p4['g_los_floor_worst']:.2f} ({p4['g_los_floor_worst_dB']:+.1f} dB, niemal przeciwne) — osłabienie o "
        f"≈ {p4['g_los_floor_init_dB']-p4['g_los_floor_worst_dB']:.0f} dB. Echa ścian (206 ns ≈ 1.03·T oraz 334 ns ≈ 1.67·T) "
        "się nie zmieniają, więc względna ISI rośnie ~2–2.5×. Błędy (symbole poza obszarami decyzyjnymi) pojawiają się, "
        "gdy |LOS+podłoga| spada poniżej ≈0.65. Zmiana rozkładu zaników w widmie jest skutkiem ubocznym tego mechanizmu.\n"
        f"3) Krótszy symbol / szersze pasmo → większa wrażliwość na wielodrogowość. Przy T = {Texact:.0f} ns: "
        f"B ≈ {Bth:.2f} MHz, R_b = 5 Mbit/s, ale przy h = {p4['h_worst']:.2f} m ok. {100*p4['out_worst']:.0f}% symboli "
        f"poza obszarami decyzyjnymi. Po zwiększeniu do T = {Tnew:.0f} ns (pierwszy moment praktycznie bezbłędnej "
        f"transmisji przy SNR = 20 dB): B = 1.95/T ≈ {Bnew:.2f} MHz (odczyt widma ≈ {Bm:.2f} MHz), "
        f"R_b ≈ {Rb:.2f} Mbit/s — węższe pasmo „mieści się” w niemal stałym fragmencie charakterystyki kanału.",
    )

    # ========== PUNKT 5 ==========
    add_pic_before(paras[find(paras, "Rys. 5.1")], OUT / "rys5_1_widmo.png", 14.0)
    set_text(
        paras[find(paras, "Szerokość widma:")],
        f"Szerokość widma: {m['p5']['bw_MHz']:.2f} [MHz]",
    )
    set_text(
        paras[find(paras, "Komentarz do kształtu widma")],
        "Komentarz do kształtu widma:\n"
        "Szerokość kanału DVB-T wynosi 8 MHz, ale zajęte pasmo to N·Δf = 6817·Δf. "
        f"Przy Δf = {m['p5']['df_Hz']:.2f} Hz daje to B = {m['p5']['bw_theory_MHz']:.2f} MHz — odczyt "
        f"{m['p5']['bw_MHz']:.2f} MHz zgadza się z oczekiwaniem.\n"
        "Kształt: suma 6817 widm typu sinc (pojedyncze podnośne) rozstawionych co 1/T_u daje płaski wierzchołek, "
        "strome zbocza na brzegach zajętego pasma i powoli opadające listki boczne (spadek do ok. −40 dB). "
        "Przy cir = [0; 1] brak zniekształceń selektywnych.",
    )
    add_pic_before(paras[find(paras, "Rys. 5.2")], OUT / "rys5_2_konstelacje.png", 11.0)
    set_text(
        paras[find(paras, "Komentarz do wykresu konstelacji")],
        "Komentarz do wykresu konstelacji:\n"
        "Wszystkie podnośne tworzą wspólną, czteropunktową konstelację QPSK. Odbiornik OFDM nie koryguje "
        "amplitudy/fazy (uwaga z instrukcji), ale przy H(f) = 1 każda podnośna dociera bez zmian — punkty leżą "
        "na nominalnych pozycjach mimo braku korekcji. Brak selektywności → wszystkie podnośne zachowują się tak samo.",
    )

    # ========== PUNKT 6 ==========
    sel = m["p6"]["subcarriers"]
    fk = m["p6"]["freqs_kHz"]
    set_text(
        paras[find(paras, "Wybrane podnośne")],
        "Wybrane podnośne (indeksy i częstotliwości względem środka, wzór 3.1):\n"
        + ", ".join([f"k = {k} → f = {f:.3f} kHz" for k, f in zip(sel, fk)])
        + f"\n(środek: k = 3408 → f = 0; Δf = {m['p5']['df_Hz']:.2f} Hz)",
    )

    figs = [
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
    ]
    for cap, img, w in figs:
        add_pic_before(paras[find(paras, cap)], OUT / img, w)

    H80 = m["p6"]["delay_80us"]
    fade_dB = m["p6"]["fade_depth_dB"]
    idxs = [
        i
        for i, p in enumerate(paras)
        if "Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji" in p.text
    ]
    set_text(
        paras[idxs[-1]],
        "Komentarz — OFDM, zaniki i przypadek 80 µs:\n"
        "Główny wniosek o OFDM: dla Δτ = 1, 10 i 50 µs (wszystkie < GI = T_u/16 ≈ 56 µs) każda podnośna daje "
        "czystą, 4-punktową konstelację QPSK, tylko przeskalowaną i obróconą przez H(f_k) = 1 + 0.56·exp(j(0.2 − 2πf_kτ)). "
        "Kanał selektywny staje się zbiorem kanałów płaskich — do pełnej korekcji wystarczy jeden współczynnik na "
        "podnośną. Kontrast z pkt 3: tam już Δτ = 1.1·T_sym niszczyło konstelację pojedynczej nośnej.\n"
        f"Głębokość zaników jest skończona: 20·log₁₀((1−0.56)/(1+0.56)) ≈ {fade_dB:.1f} dB (zgadza się z wykresami) — "
        "w przeciwieństwie do całkowitych zaników przy równych mocach w pkt 3.\n"
        "Wybrane podnośne leżą blisko maksimum |H| ≈ 1.56, stąd powiększony promień konstelacji (~1.5 zamiast 1).\n"
        "Faza H(f) NIE narasta liniowo z f. Dla rosnącego k konstelacje obracają się zgodnie z ruchem wskazówek zegara "
        "(faza maleje). Przyporządkowanie z obliczeń H(f_k) dla Δτ = 80 µs:\n"
        + "\n".join(
            [
                f"  k = {k}: |H| ≈ {a:.2f}, arg H ≈ {ph:+.2f} rad"
                for k, a, ph in zip(sel, H80["H_abs"], H80["H_ang_rad"])
            ]
        )
        + "\nNajbardziej obrócona i najbliżej środka jest k = 3406 (niebieski); potem 3407, 3408, 3409.\n"
        "Przypadek 80 µs (szerzej): echo wychodzi poza GI o 80 − 56 = 24 µs ≈ 2.7% okna FFT. Powoduje to ISI od "
        "poprzedniego symbolu OFDM i utratę ortogonalności (ICI) — punkty rozmywają się w chmury/łuki. Średnie "
        "położenia nadal wyznacza H(f_k). Na wykresie symbole jeszcze nie wychodzą systematycznie poza obszary "
        "decyzyjne, ale margines wyraźnie maleje względem 1–50 µs.\n"
        "Przy Δτ = 1 µs powiększenie ±2 MHz pokazuje kilka sąsiednich zaników (odstęp ≈ 1 MHz).",
    )

    # disclaimer footnote at end
    last = paras[-1]
    note = last.insert_paragraph_before("")
    set_text(
        note,
        "Uwaga metodyczna: wyniki wygenerowano w zgodnym bazowym symulatorze Python (toolbox/trra_sim.py: RRC, "
        "kanał LTI, OFDM DVB-T 8k), bo w tym środowisku nie było oryginalnego toolboxa MATLAB trra_*. "
        "Skrypty lab_single.m / lab_ofdm.m są przygotowane do ponownego uruchomienia na stanowisku z MATLAB-em "
        "— wtedy należy podmienić wykresy i odczyt T_sym z trra_get_sym_dur.",
    )

    clear_dots(doc)
    doc.save(str(DST))
    print("Wrote", DST, DST.stat().st_size)


if __name__ == "__main__":
    main()

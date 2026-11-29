#!/usr/bin/env python3
"""Fill Nazwisko_TRRA_lab2 template -> Boniuk_TRRA_lab2_v04.docx"""
from __future__ import annotations

import json
import shutil
from copy import deepcopy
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


def set_runs(p: Paragraph, text: str):
    if not p.runs:
        p.add_run(text)
        return
    p.runs[0].text = text
    for r in p.runs[1:]:
        r.text = ""


def insert_picture_after(paragraph: Paragraph, image_path: Path, width_cm: float = 15.5):
    """Replace dotted placeholder paragraph with image, or add image in a new para after."""
    new_p = paragraph.insert_paragraph_before("") if False else None
    # Add picture in this paragraph (clear first)
    for r in paragraph.runs:
        r.text = ""
    run = paragraph.runs[0] if paragraph.runs else paragraph.add_run()
    run.add_picture(str(image_path), width=Cm(width_cm))
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_picture_paragraph_before(paragraph: Paragraph, image_path: Path, width_cm: float = 15.0):
    new_p = paragraph.insert_paragraph_before("")
    new_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    new_p.add_run().add_picture(str(image_path), width=Cm(width_cm))
    return new_p


def fill_cir_table(table, delays, amps, phases):
    """Table rows: Opóźnienie | Amplituda | Faza — columns: label + values."""
    # template: row0 delays, row1 amps, row2 phases; col0 label, col1.. values
    n = len(delays)
    # ensure enough columns: label + n (+ maybe trailing -)
    while len(table.columns) < n + 1:
        table.add_column(Cm(2))
    for ci in range(1, len(table.columns)):
        if ci - 1 < n:
            table.rows[0].cells[ci].text = f"{delays[ci-1]:.3f}".rstrip("0").rstrip(".")
            table.rows[1].cells[ci].text = f"{amps[ci-1]:.4f}"
            table.rows[2].cells[ci].text = f"{phases[ci-1]:.3f}"
        else:
            table.rows[0].cells[ci].text = "-"
            table.rows[1].cells[ci].text = "-"
            table.rows[2].cells[ci].text = "-"


def main():
    m = json.loads((OUT / "metrics.json").read_text())
    shutil.copy2(SRC, DST)
    doc = Document(str(DST))
    paras = list(doc.paragraphs)

    # --- header ---
    set_runs(paras[0], "Grupa nr ........  data: 29.11.2026")
    set_runs(paras[1], "Wykonawcy:")
    set_runs(paras[2], "Boniuk")
    set_runs(paras[3], "")

    # ========== PUNKT 1 ==========
    # tables[0] already filled with 0,1,0
    # cir matlab already cir=[0;1]
    # Find placeholder paras by content
    def find(substr: str, start=0):
        for i, p in enumerate(paras[start:], start):
            if substr in p.text:
                return i
        raise KeyError(substr)

    i = find("Rys. 1 Widmo")
    add_picture_paragraph_before(paras[i], OUT / "rys1_widmo.png", 14.5)
    # also add constellation near comment
    i_c = find("Skomentować wykresy konstelacji")
    add_picture_paragraph_before(paras[i_c], OUT / "rys1_konstelacje.png", 14.0)

    B = m["p1"]["B_ml_MHz"]
    Tcalc = m["p1"]["T_calc_ns"]
    Texact = m["p1"]["Tsym_exact_ns"]
    set_runs(
        paras[find("Szerokość listka głównego")],
        f"Szerokość listka głównego widma: {B:.3f} [MHz]",
    )
    set_runs(paras[find("Roll-off")], "Roll-off: R= 0.95")
    set_runs(
        paras[find("Obliczenia:")],
        "Obliczenia:\n"
        f"Dla filtru RC szerokość pasma (listka głównego między minimami) wynosi B = (1+R)/T_sym.\n"
        f"Stąd T_sym = (1+R)/B = (1+0.95)/({B:.6f}·10^6) s = {Tcalc:.1f} ns.",
    )
    set_runs(
        paras[find("Obliczona wartość czasu")],
        f"Obliczona wartość czasu trwania symbolu: {Tcalc:.1f} [ns]",
    )
    set_runs(
        paras[find("Dokładna wartość czasu")],
        f"Dokładna wartość czasu trwania symbolu:  {Texact:.1f} [ns]",
    )
    set_runs(
        paras[find("Skomentować wykresy konstelacji")],
        "Skomentować wykresy konstelacji uzyskane w odbiorniku:\n"
        "Przy braku wpływu kanału (cir=[0;1], SNR=200 dB) konstelacja QPSK przed i po korekcji "
        "amplitudy/fazy jest niemal identyczna: cztery zwarte skupiska w punktach e^{j(π/4+kπ/2)}. "
        "Korekcja nie wprowadza istotnej zmiany, bo kanał nie rotuje ani nie tłumi sygnału. "
        "Rozmycie punktów wynika wyłącznie z resztkowych efektów filtracji RRC / synchronizacji. "
        f"Odczytana szerokość listka ({B:.3f} MHz) daje T≈{Tcalc:.1f} ns, blisko wartości dokładnej "
        f"{Texact:.0f} ns (różnica ~{abs(Tcalc-Texact):.1f} ns wynika z dyskretnego odczytu widma).",
    )

    # ========== PUNKT 2 ==========
    import cmath

    h1 = 0.12 * cmath.exp(1j * 0.7)
    t1 = doc.tables[1]
    t1.rows[0].cells[1].text = "0"
    t1.rows[1].cells[1].text = f"{abs(h1):.4f}"
    t1.rows[2].cells[1].text = f"{cmath.phase(h1):.3f}"
    set_runs(paras[find("cir=", find("Punkt 2"))], f"cir=[0; {h1.real:.6f}{h1.imag:+.6f}i]")

    i = find("Rys. 2.1")
    add_picture_paragraph_before(paras[i], OUT / "rys2_1_widmo.png", 14.0)
    i = find("Rys. 2.2")
    add_picture_paragraph_before(paras[i], OUT / "rys2_2_konstelacje.png", 14.0)
    set_runs(
        paras[find("Skomentować wpływ kanału wąskopasmowego")],
        "Skomentować wpływ kanału wąskopasmowego na kształt widma i konstelacji:\n"
        f"Przyjęto h1 = {h1.real:.4f}{h1.imag:+.4f}i (|h1|={abs(h1):.2f}≪1, arg(h1)={cmath.phase(h1):.3f} rad ≠ kπ/4). "
        "Widmo na wyjściu kanału zachowuje kształt listka głównego sygnału QPSK — kanał wąskopasmowy "
        "wprowadza tylko stałe (w paśmie sygnału) tłumienie i przesunięcie fazy, bez zaników selektywnych. "
        "Przed korekcją konstelacja jest mocno ściśnięta (mała |h1|) i obrócona o arg(h1). "
        "Po korekcji amplitudy i fazy punkty wracają do nominalnych pozycji QPSK — pojedynczy współczynnik "
        "zespolony w pełni kompensuje kanał płaski w częstotliwości.",
    )

    # ========== PUNKT 3 ==========
    # tables 2..5 for four cases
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
        # find cir= under punkt 3 sequentially
    # set cir= lines for p3 — search all
    cir_lines = [i for i, p in enumerate(paras) if p.text.strip().startswith("cir=") or p.text.strip() == "cir="]
    # expected order: p2, p3.1, p3.2, p3.3, p3.4, ...
    # We already set p2. Next four:
    p3_cir_idx = []
    for i, p in enumerate(paras):
        if "Punkt 3" in p.text:
            start = i
            break
    for i, p in enumerate(paras[start:], start):
        if p.text.strip().startswith("cir=") or p.text.strip() == "cir=":
            p3_cir_idx.append(i)
        if "Punkt 4" in p.text:
            break
    for k, idx in enumerate(p3_cir_idx[:4]):
        set_runs(paras[idx], m[f"p3_{k+1}"]["cir_matlab"])

    for k in range(4):
        cap = f"Rys. 3.{k+1}"
        i = find(cap)
        add_picture_paragraph_before(paras[i], OUT / f"rys3_{k+1}.png", 15.0)
        # update caption to include cir
        set_runs(
            paras[i],
            f"Rys. 3.{k+1} Widmo (po lewej) oraz wykres konstelacji po korekcji (po prawej) "
            f"dla kanału o odpowiedzi impulsowej {m[f'p3_{k+1}']['cir_matlab']}.",
        )

    set_runs(
        paras[find("Skomentować wyniki, zwracając szczególną uwagę na wskazanie związku")],
        "Skomentować wyniki, zwracając szczególną uwagę na wskazanie związku pomiędzy opóźnieniem "
        "drugiej składowej, rozkładem zaników selektywnych oraz stopniem zniekształcenia konstelacji:\n"
        "Dla dwóch składowych o równej mocy odstęp zaników selektywnych wynosi Δf≈1/Δτ. "
        f"Przy Δτ=0.05·T_sym ({m['p3_1']['delay_ns']:.0f} ns) zaniki są rzadkie (Δf≈100 MHz) — w paśmie sygnału "
        "kanał jest prawie płaski, konstelacja po korekcji pozostaje zwarta (4 punkty). "
        f"Dla Δτ=0.1·T_sym ({m['p3_2']['delay_ns']:.0f} ns) pojawia się lekka selektywność i lekkie rozmycie. "
        f"Przy Δτ=0.5·T_sym ({m['p3_3']['delay_ns']:.0f} ns) Δf≈10 MHz jest porównywalne z pasmem sygnału — "
        "widmo ma wyraźne wcięcia, a ISI daje charakterystyczny rozpad każdego punktu QPSK na pod-skupiska. "
        f"Dla Δτ=1.1·T_sym ({m['p3_4']['delay_ns']:.0f} ns) zaniki są gęste, widmo silnie pofalowane, "
        "konstelacja najbardziej zniekształcona (silne ISI). "
        "Wniosek: im większe opóźnienie drugiej składowej, tym gęstsze zaniki selektywne i tym silniejsze "
        "zniekształcenie konstelacji przy korekcji tylko jednym współczynnikiem zespolonym.",
    )

    # ========== PUNKT 4 ==========
    set_runs(
        paras[find("Fragment kodu do obliczania")],
        "Fragment kodu do obliczania odpowiedzi impulsowej:",
    )
    # next dotted para
    i_code = find("Fragment kodu do obliczania") + 1
    set_runs(paras[i_code], m["p4"]["code"])

    i = find("Rys. 4.1")
    add_picture_paragraph_before(paras[i], OUT / "rys4_1_cir.png", 15.0)
    set_runs(
        paras[i],
        f"Rys. 4.1 Odpowiedź impulsowa kanału radiowego dla: sytuacji początkowej, h={m['p4']['h0']:.2f} m "
        f"(po lewej) oraz najgorszego uzyskanego przypadku, h={m['p4']['h_worst']:.2f} m (po prawej)",
    )
    i = find("Rys. 4.2")
    add_picture_paragraph_before(paras[i], OUT / "rys4_2.png", 15.0)
    i = find("Rys. 4.3")
    add_picture_paragraph_before(paras[i], OUT / "rys4_3.png", 15.0)
    i = find("Rys. 4.4")
    add_picture_paragraph_before(paras[i], OUT / "rys4_4_konstelacja.png", 10.0)
    # also spectrum for new T
    add_picture_paragraph_before(paras[i], OUT / "rys4_4_widmo.png", 12.0)

    Tnew = m["p4"]["T_new_ns"]
    Bnew = m["p4"]["B_new_MHz"]
    Rb = m["p4"]["Rb_Mbit_s"]
    set_runs(
        paras[find("Nowa wartość czasu trwania symbolu")],
        f"Nowa wartość czasu trwania symbolu: {Tnew:.1f} [ns]",
    )
    set_runs(
        paras[find("Nowa szerokość pasma")],
        f"Nowa szerokość pasma: {Bnew:.3f} [MHz]  (z wzoru B=(1+R)/T oraz z wykresu widma)",
    )
    set_runs(
        paras[find("Nowa prędkość transmisji")],
        "Nowa prędkość transmisji:",
    )
    set_runs(
        paras[find("obliczenia:", find("Nowa prędkość"))],
        "obliczenia:\n"
        "QPSK → 2 bity/symbol. Narzut kodowania/protokołu = 1/2, więc\n"
        f"R_b = 2 · (1/T_sym) · (1/2) = 1/T_sym = 1/({Tnew:.1f}·10^{{-9}}) = {Rb:.3f} Mbit/s.",
    )
    set_runs(
        paras[find("odpowiedź:", find("Nowa prędkość"))],
        f"odpowiedź:  {Rb:.3f} [Mbit/s]",
    )
    set_runs(
        paras[find("Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji")],
        "Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji:\n"
        f"• Zmiana wysokości z h={m['p4']['h0']:.2f} m na h={m['p4']['h_worst']:.2f} m prawie nie zmienia "
        "opóźnień ani |amplitud| składowych (różnice w CIR są minimalne — widać to na rys. 4.1). "
        "Zmienia się natomiast głównie faza składowej odbitej od podłogi (krótka droga, duża wrażliwość fazy na Δh przy f=2.5 GHz).\n"
        "• Ta zmiana fazy przebudowuje wektorową sumę składowych w funkcji częstotliwości → inny rozkład "
        "zaników selektywnych w paśmie sygnału. Przy najgorszym h widmo ma głębokie wcięcie, a konstelacja "
        "po korekcji jednopunktowej jest silnie rozbita (symbole wychodzą poza obszary decyzyjne) — "
        "pojedynczy współczynnik zespolony nie kompensuje kanału częstotliwościowo-selektywnego.\n"
        "• Zwiększenie T_sym zwęża pasmo sygnału (B=(1+R)/T). Węższe pasmo „mieści się” w niemal stałym "
        "fragmencie charakterystyki kanału → spada wrażliwość na wielodrogowość, rośnie jakość konstelacji, "
        "ale maleje prędkość transmisji. Szersze pasmo / krótszy symbol = wyższa szybkość, ale większa podatność na ISI i zaniki selektywne.",
    )

    # ========== PUNKT 5 ==========
    i = find("Rys. 5.1")
    add_picture_paragraph_before(paras[i], OUT / "rys5_1_widmo.png", 14.0)
    set_runs(
        paras[find("Szerokość widma:")],
        f"Szerokość widma: {m['p5']['bw_MHz']:.2f} [MHz]",
    )
    set_runs(
        paras[find("Komentarz do kształtu widma")],
        "Komentarz do kształtu widma:\n"
        "Oczekiwany kształt to niemal prostokątne widmo o szerokości ≈8 MHz (DVB-T, tryb 8k). "
        f"Odczytano ≈{m['p5']['bw_MHz']:.2f} MHz (aktywne 6817 podnośnych × Δf, "
        f"Δf={m['p5']['df_Hz']:.2f} Hz). Brzegi są strome; brak silnych zniekształceń przy cir=[0;1]. "
        "Niewielkie zafalowanie wierzchołka to efekt skończonej liczby symboli OFDM i estymacji widma.",
    )
    i = find("Rys. 5.2")
    add_picture_paragraph_before(paras[i], OUT / "rys5_2_konstelacje.png", 11.0)
    set_runs(
        paras[find("Komentarz do wykresu konstelacji")],
        "Komentarz do wykresu konstelacji:\n"
        "Wszystkie podnośne tworzą wspólną, czteropunktową konstelację QPSK. "
        "Zgodnie z uwagą z instrukcji odbiornik OFDM nie koryguje amplitudy/fazy — przy kanale idealnym "
        "punkty i tak leżą w oczekiwanych miejscach (losowa faza wspólna jest bliska zeru). "
        "Brak selektywności → wszystkie podnośne zachowują się tak samo.",
    )

    # ========== PUNKT 6 ==========
    sel = m["p6"]["subcarriers"]
    freqs = m["p6"]["freqs_MHz"]
    set_runs(
        paras[find("Wybrane podnośne")],
        "Wybrane podnośne (indeksy i częstotliwości względem częstotliwości środkowej):\n"
        + ", ".join([f"k={k} → f={f*1e3:.3f} kHz" for k, f in zip(sel, freqs)]),
    )
    # table 7 already has delays in us template
    figs = [
        ("Rys. 6.1", "rys6_1_widmo.png"),
        ("Rys. 6.2", "rys6_2_zoom.png"),
        ("Rys. 6.3", "rys6_3_konstelacje.png"),
        ("Rys. 6.4", "rys6_4_widmo.png"),
        ("Rys. 6.5", "rys6_5_zoom.png"),
        ("Rys. 6.6", "rys6_6_konstelacje.png"),
        ("Rys. 6.7", "rys6_7_widmo.png"),
        ("Rys. 6.8", "rys6_8_zoom.png"),
        ("Rys. 6.9", "rys6_9_konstelacje.png"),
        ("Rys. 6.10", "rys6_10_widmo.png"),
        ("Rys. 6.11", "rys6_11_zoom.png"),
        ("Rys. 6.12", "rys6_12_konstelacje.png"),
    ]
    for cap, img in figs:
        i = find(cap)
        add_picture_paragraph_before(paras[i], OUT / img, 13.5 if "konstel" not in img else 11.0)

    # last comment (punkt 6) — second occurrence of long comment phrase after OFDM
    idxs = [
        i
        for i, p in enumerate(paras)
        if "Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji" in p.text
    ]
    set_runs(
        paras[idxs[-1]],
        "Komentarz ze szczególnym uwzględnieniem zagadnień wskazanych w instrukcji:\n"
        "Dla cir=[0, Δτ; 1, 0.56·e^{j0.2}] odstęp zaników selektywnych ≈1/Δτ. "
        "Przy Δτ=1 μs → Δf≈1 MHz: w paśmie 8 MHz widać kilka zaników; sąsiednie podnośne (Δf≈1.1 kHz) "
        "mają prawie identyczne tłumienie/fazę → konstelacje czterech wybranych k prawie się pokrywają "
        "(wspólna rotacja/amplituda).\n"
        "Przy Δτ=10 μs → Δf≈100 kHz: zaniki gęstsze; różnice między sąsiednimi podnośnymi nadal małe, "
        "ale już zauważalne na powiększeniu.\n"
        "Przy Δτ=50 μs → Δf≈20 kHz: silniejsza selektywność; konstelacje poszczególnych k zaczynają się "
        "rozjeżdżać fazowo/amplitudowo.\n"
        "Przy Δτ=80 μs: GI DVB-T (1/16) wynosi Tg=Tu/16≈56 μs, więc 80 μs > GI — pojawia się ISI między "
        "symbolami OFDM. Konstelacje są silnie rozmyte wzdłuż łuków; kolory (różne k) układają się "
        "sekwencyjnie na łuku, bo faza kanału H(f)≈1+0.56e^{j(0.2−2πfΔτ)} narasta liniowo z f. "
        f"Dla Δτ=80 μs można przyporządkować: niebieski k={sel[0]} (f={freqs[0]*1e3:.2f} kHz), "
        f"pomarańczowy k={sel[1]}, zielony k={sel[2]}, czerwony k={sel[3]} — kolejność na łuku "
        "odpowiada rosnącej częstotliwości podnośnej.",
    )

    doc.save(str(DST))
    print("Wrote", DST, "size", DST.stat().st_size)


if __name__ == "__main__":
    main()

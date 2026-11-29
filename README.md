# trra-lab2

TRRA (Transmisja radiowa) — laboratorium 2: propagacja wielodrogowa (QPSK + OFDM).

## Zawartość

- `Boniuk_TRRA_lab2_v04.docx` — sprawozdanie
- `TRRA_2_instrukcja_v04.pdf` — instrukcja
- `lab_single.m` / `lab_ofdm.m` — skrypty MATLAB
- `toolbox/` + `scripts/` — symulator i generowanie wyników
- `out/` — wykresy i `metrics.json`

## Uruchomienie symulacji (Python)

```bash
nix-shell -p python3Packages.numpy python3Packages.matplotlib python3Packages.scipy --run \
  'python3 scripts/run_lab2.py'
```

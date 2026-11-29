# trra-lab2

TRRA (Transmisja radiowa) — laboratorium 2: propagacja wielodrogowa (QPSK + OFDM).

## Zawartość

- `Boniuk_TRRA_lab2_v04.docx` — sprawozdanie
- `TRRA_2_instrukcja_v04.pdf` — instrukcja
- `lab_single.m` / `lab_ofdm.m` — skrypty MATLAB
- `toolbox/` + `scripts/` — symulator i generowanie wyników
- `out/` — wykresy i `metrics.json`

## Uruchomienie

### Octave (API `trra_*` jak w instrukcji)

```bash
nix-shell -p octave --run 'octave -q scripts/verify_octave.m'
# lab_single.m / lab_ofdm.m:
nix-shell -p octave --run 'octave -q --eval "addpath(\"toolbox_m\"); lab_single"'
```

Na stanowisku z MATLAB-em: podmień `toolbox_m` na oryginalny toolbox z zajęć.

### Wykresy + sprawozdanie (Python)

```bash
nix-shell -p python3Packages.numpy python3Packages.matplotlib python3Packages.scipy \
  python3Packages.python-docx --run 'python3 scripts/run_lab2.py && python3 scripts/build_report.py'
```

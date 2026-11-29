# trra-lab2

TRRA (Transmisja radiowa) — laboratorium 2: propagacja wielodrogowa (QPSK + OFDM).

## Zawartość

- `Boniuk_TRRA_lab2_v04.docx` — sprawozdanie
- `TRRA_2_instrukcja_v04.pdf` — instrukcja
- `lab_single.m` / `lab_ofdm.m` — szablony jak w instrukcji
- `scripts/run_all_lab2.m` — pełna generacja wykresów + `out/metrics.json`
- `toolbox_m/` — **tylko 14 oficjalnych** funkcji `trra_*` (API jak w instrukcji)
- `scripts/` — helpery sprawozdania (`band_edges`, `hall_cir`, `qpsk_ser`, `save_fig`, …) — zostają przy podmianie toolboxa
- `scripts/build_report.py` — tylko wkleja PNG + liczby do docx
- `out/` — wykresy PNG i metrics

## Pipeline (Octave → Word)

```bash
cd lab2
nix-shell -p octave xvfb-run ghostscript --run \
  'xvfb-run -a octave -q --eval "run('"'"'scripts/run_all_lab2.m'"'"')"'

nix-shell -p python3Packages.python-docx --run \
  'python3 scripts/build_report.py'
```

Na stanowisku MATLAB w `run_all_lab2.m` / `lab_*.m` podmień tylko:

```matlab
TOOLBOX = fullfile(ROOT, 'toolbox_m');
% na:
TOOLBOX = '/sciezka/do/oryginalnego/toolboxa_trra';
```

`addpath(HERE)` (katalog `scripts/`) zostaje — helpery sprawozdania nie znikają.

## Test przed labem (mock 14 funkcji)

```bash
bash scripts/mock_official_toolbox_test.sh
```

Kopiuje `toolbox_m` do `out/_mock_toolbox` z wyłącznie 14 oficjalnymi plikami i odpala `run_all_lab2.m`.

# trra-lab2

TRRA (Transmisja radiowa) — laboratorium 2: propagacja wielodrogowa (QPSK + OFDM).

## Zawartość

- `Boniuk_TRRA_lab2_v04.docx` — sprawozdanie
- `TRRA_2_instrukcja_v04.pdf` — instrukcja
- `lab_single.m` / `lab_ofdm.m` — szablony jak w instrukcji (podmiana `addpath` na labie)
- `scripts/run_all_lab2.m` — **pełna generacja wykresów + `out/metrics.json`** (Octave/MATLAB)
- `toolbox_m/` — implementacja API `trra_*` zgodna z instrukcją
- `scripts/build_report.py` — tylko wkleja gotowe PNG + liczby do docx
- `out/` — wykresy PNG i metrics

## Pipeline (Octave → Word)

Wszystkie wyniki i wykresy powstają w Octave/MATLAB z tych samych skryptów, które odpalisz na labie:

```bash
cd lab2
nix-shell -p octave xvfb-run ghostscript --run \
  'xvfb-run -a octave -q --eval "cd(pwd); run('"'"'scripts/run_all_lab2.m'"'"')"'

nix-shell -p python3Packages.python-docx --run \
  'python3 scripts/build_report.py'
```

Na stanowisku MATLAB: w `run_all_lab2.m` / `lab_*.m` podmień

```matlab
TOOLBOX = fullfile(ROOT, 'toolbox_m');
```

na ścieżkę oryginalnego toolboxa z zajęć i odpal te same skrypty. Porównujesz te same przypadki, nie dwa różne programy.

## Szybki test toolboxa

```bash
nix-shell -p octave --run 'octave -q scripts/verify_octave.m'
```

#!/usr/bin/env bash
# Kopiuje toolbox_m z tylko 14 oficjalnymi funkcjami i odpala run_all_lab2.m.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MOCK="$ROOT/out/_mock_toolbox"
rm -rf "$MOCK"
mkdir -p "$MOCK" "$ROOT/out"
OFFICIAL=(
  trra_add_noise.m trra_cir_multipath.m trra_constellation_axes.m
  trra_get_sym_dur.m trra_marker.m trra_plot_cir.m trra_plot_spectrum.m
  trra_rx_ofdm.m trra_rx_single.m trra_set_sym_dur.m trra_sig_ofdm.m
  trra_sig_single.m trra_spectrum.m trra_wchannel.m
)
for f in "${OFFICIAL[@]}"; do
  cp "$ROOT/toolbox_m/$f" "$MOCK/"
done
echo "Mock toolbox: $(ls "$MOCK" | wc -l) files (expect 14)"
printf '%s\n' "$MOCK" > "$ROOT/out/_toolbox_override.txt"
cd "$ROOT"
cleanup() { rm -f "$ROOT/out/_toolbox_override.txt"; }
trap cleanup EXIT
nix-shell -p octave xvfb-run ghostscript --run \
  "xvfb-run -a octave -q --eval \"run('scripts/run_all_lab2.m');\""
echo "MOCK TEST OK"

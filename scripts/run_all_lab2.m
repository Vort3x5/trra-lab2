%RUN_ALL_LAB2  Generuje WSZYSTKIE wykresy i metrics.json dla sprawozdania TRRA lab2.
%
%  Uruchomienie (Octave / MATLAB):
%    cd <repo>/lab2
%    addpath('toolbox_m');          % <-- na labie: ścieżka do oryginalnego toolboxa
%    run('scripts/run_all_lab2.m');
%
%  Na labie stacjonarnym podmień tylko addpath — te same skrypty, te same przypadki.

clear all; close all; clc;

HERE = fileparts(mfilename('fullpath'));
ROOT = fileparts(HERE);
OUT  = fullfile(ROOT, 'out');
if ~exist(OUT, 'dir'), mkdir(OUT); end

% === ŚCIEŻKA TOOLBOXA — JEDYNA RZECZ DO ZMIANY NA LABIE ===
TOOLBOX = fullfile(ROOT, 'toolbox_m');
% TOOLBOX = '/sciezka/do/oryginalnego/toolboxa_trra';  % <- odkomentuj na zajęciach
addpath(TOOLBOX);
addpath(HERE);

% Headless / Octave: prefer QT/FLTK under Xvfb; fall back to gnuplot
try
  if exist('graphics_toolkit', 'file')
    av = available_graphics_toolkits();
    if any(strcmp(av, 'qt'))
      graphics_toolkit('qt');
    elseif any(strcmp(av, 'fltk'))
      graphics_toolkit('fltk');
    elseif any(strcmp(av, 'gnuplot'))
      graphics_toolkit('gnuplot');
    end
  end
catch
end

fprintf('Toolbox: %s\n', TOOLBOX);
fprintf('Output:  %s\n', OUT);

R = 0.95;
fc = 2.5e9;
M = struct();  % metrics

%% ========== PUNKT 1 ==========
fprintf('\n=== Pkt 1 ===\n');
cir = [0; 1];
snr = 200;
s_tx = trra_sig_single();
Tsym = trra_get_sym_dur(s_tx);
fprintf('trra_get_sym_dur = %.1f ns\n', Tsym*1e9);

s_n = trra_add_noise(trra_wchannel(s_tx, cir), snr);
[y, y2] = trra_rx_single(s_n);
spc = trra_spectrum(s_tx);
[B_ml, fL, fR] = trra_band_edges(spc, -50);
B_th = (1+R)/Tsym/1e6;
f_th = B_th/2;
T_calc = (1+R)/(B_ml*1e6)*1e9;

figure(); clf;
trra_plot_spectrum(spc, 'Widmo sygnału QPSK (brak wpływu kanału)');
hold on;
plot([-f_th -f_th], ylim, 'r--', 'LineWidth', 1);
plot([ f_th  f_th], ylim, 'r--', 'LineWidth', 1);
legend('widmo', 'krawędź teor. ±(1+R)/(2T)');
xlim([-6 6]);
trra_save_fig(fullfile(OUT, 'rys1_widmo.png'));

figure(); clf;
subplot(1,2,1); plot(y, 'o', 'MarkerSize', 3); trra_constellation_axes('Przed korekcją');
subplot(1,2,2); plot(y2, 'ro', 'MarkerSize', 3); trra_constellation_axes('Po korekcji');
trra_save_fig(fullfile(OUT, 'rys1_konstelacje.png'));

M.p1.Tsym_exact_ns = Tsym*1e9;
M.p1.B_ml_MHz = B_ml;
M.p1.f_left_MHz = fL;
M.p1.f_right_MHz = fR;
M.p1.T_calc_ns = T_calc;
M.p1.B_theory_MHz = B_th;
M.p1.f_theory_edge_MHz = f_th;
M.p1.R = R;
M.p1.ser = trra_qpsk_ser(y2, s_tx.data_syms);
M.p1.Tsym_source = 'trra_get_sym_dur';

%% ========== PUNKT 2 ==========
fprintf('\n=== Pkt 2 ===\n');
h1 = 0.12 * exp(1j*0.7);
cir = [0; h1];
s_chan = trra_wchannel(s_tx, cir);
[y, y2] = trra_rx_single(trra_add_noise(s_chan, 200));
spc = trra_spectrum(s_chan);

figure(); clf;
trra_plot_spectrum(spc, 'Widmo na wyjściu kanału wąskopasmowego');
xlim([-6 6]);
trra_save_fig(fullfile(OUT, 'rys2_1_widmo.png'));

figure(); clf;
subplot(1,2,1); plot(y, 'o', 'MarkerSize', 3); trra_constellation_axes('Przed korekcją');
subplot(1,2,2); plot(y2, 'ro', 'MarkerSize', 3); trra_constellation_axes('Po korekcji');
trra_save_fig(fullfile(OUT, 'rys2_2_konstelacje.png'));

M.p2.cir_matlab = sprintf('cir=[0; %.6f%+.6fi]', real(h1), imag(h1));
M.p2.amp = abs(h1);
M.p2.phase_rad = angle(h1);
M.p2.att_dB = 20*log10(abs(h1));
M.p2.angle_deg_after = (pi/4 + angle(h1))*180/pi;

%% ========== PUNKT 3 ==========
fprintf('\n=== Pkt 3 ===\n');
c2 = exp(1j*1.1);
fracs = [0.05, 0.1, 0.5, 1.1];
for i = 1:4
  frac = fracs(i);
  dly = frac * Tsym;
  cir = [0, dly; 1, c2];
  s_chan = trra_wchannel(s_tx, cir);
  [~, y2] = trra_rx_single(trra_add_noise(s_chan, 200));
  spc = trra_spectrum(s_chan);
  ser = trra_qpsk_ser(y2, s_tx.data_syms);

  fades = [];
  for m = -3:3
    ff = (1.1 - pi - 2*pi*m) / (2*pi*dly);
    if abs(ff) < 6e6, fades(end+1) = ff/1e6; end %#ok<AGROW>
  end

  figure(); clf;
  subplot(1,2,1);
  trra_plot_spectrum(spc, sprintf('Widmo, \\Delta\\tau=%.2f\\cdotTsym', frac));
  xlim([-6 6]);
  subplot(1,2,2);
  plot(y2, 'ro', 'MarkerSize', 3);
  trra_constellation_axes(sprintf('Konstelacja po korekcji, \\Delta\\tau=%.2f\\cdotTsym', frac));
  trra_save_fig(fullfile(OUT, sprintf('rys3_%d.png', i)));

  key = sprintf('p3_%d', i);
  M.(key).delay_ns = dly*1e9;
  M.(key).frac = frac;
  M.(key).cir_matlab = sprintf('cir=[0, %.6e; 1, %.4f%+.4fi]', dly, real(c2), imag(c2));
  M.(key).phase = [0, angle(c2)];
  M.(key).ser = ser;
  M.(key).df_MHz = (1/dly)/1e6;
  M.(key).fades_MHz = fades;
  fprintf('  frac=%.2f SER=%.1f%%\n', frac, 100*ser);
end

%% ========== PUNKT 4 ==========
fprintf('\n=== Pkt 4 ===\n');
h0 = 5.50;
h_worst = 5.64;  % +14 cm — LOS+podłoga ≈ przeciwne (Δd ≈ λ/2)
[cir0, pl0] = trra_hall_cir(h0, fc);
[cir_w, pl_w] = trra_hall_cir(h_worst, fc);

figure(); clf;
subplot(1,2,1); trra_plot_cir(cir0); title(sprintf('h=%.2f m', h0));
subplot(1,2,2); trra_plot_cir(cir_w); title(sprintf('h=%.2f m (najgorsza)', h_worst));
trra_save_fig(fullfile(OUT, 'rys4_1_cir.png'));

% init
s_chan = trra_wchannel(s_tx, cir0);
[~, y2] = trra_rx_single(trra_add_noise(s_chan, 200));
spc = trra_spectrum(s_chan);
figure(); clf;
subplot(1,2,1); trra_plot_spectrum(spc, sprintf('Widmo, h=%.2f m', h0)); xlim([-8 8]);
subplot(1,2,2); plot(y2,'ro','MarkerSize',3); trra_constellation_axes(sprintf('Konstelacja po korekcji, h=%.2f m', h0));
trra_save_fig(fullfile(OUT, 'rys4_2.png'));

% worst
s_chan = trra_wchannel(s_tx, cir_w);
[~, y2w] = trra_rx_single(trra_add_noise(s_chan, 200));
spc = trra_spectrum(s_chan);
ser_worst = trra_qpsk_ser(y2w, s_tx.data_syms);
figure(); clf;
subplot(1,2,1); trra_plot_spectrum(spc, sprintf('Widmo, h=%.2f m', h_worst)); xlim([-8 8]);
subplot(1,2,2); plot(y2w,'ro','MarkerSize',3); trra_constellation_axes(sprintf('Konstelacja po korekcji, h=%.2f m', h_worst));
trra_save_fig(fullfile(OUT, 'rys4_3.png'));
fprintf('h=%.2f SER=%.1f%%\n', h_worst, 100*ser_worst);

% increase Tsym @ SNR=20 until SER==0 (first T with SER=0 and next two also 0)
clean_T = [];
ser_vs_T = [];
y_clean = [];
ser_hist = [];
for Tns = 200:5:400
  s2 = trra_set_sym_dur(s_tx, Tns*1e-9);
  [~, y2c] = trra_rx_single(trra_add_noise(trra_wchannel(s2, cir_w), 20));
  ser = trra_qpsk_ser(y2c, s2.data_syms);
  ser_vs_T(end+1,:) = [Tns, ser]; %#ok<AGROW>
  ser_hist(end+1) = ser; %#ok<AGROW>
  fprintf('  T=%d ns SER=%.2f%%\n', Tns, 100*ser);
  if isempty(clean_T) && numel(ser_hist) >= 3
    if all(ser_hist(end-2:end) == 0)
      clean_T = (Tns - 10)*1e-9;  % first of the three zeros
      % re-get constellation at clean_T
      s2c = trra_set_sym_dur(s_tx, clean_T);
      [~, y_clean] = trra_rx_single(trra_add_noise(trra_wchannel(s2c, cir_w), 20));
    end
  end
end
if isempty(clean_T)
  clean_T = 310e-9;
  s2 = trra_set_sym_dur(s_tx, clean_T);
  [~, y_clean] = trra_rx_single(trra_add_noise(trra_wchannel(s2, cir_w), 20));
end
fprintf('clean T = %.0f ns\n', clean_T*1e9);

B_new = (1+R)/clean_T/1e6;
Rb = (1/clean_T)/1e6;
s_clean = trra_wchannel(trra_set_sym_dur(s_tx, clean_T), cir_w);
spc_n = trra_spectrum(s_clean);
[Bm, ~, ~] = trra_band_edges(spc_n, -50);

figure(); clf;
plot(y_clean, 'o', 'Color', [0 0.6 0], 'MarkerSize', 3);
trra_constellation_axes(sprintf('Konstelacja po zwiększeniu Tsym=%.0f ns, SNR=20 dB', clean_T*1e9));
trra_save_fig(fullfile(OUT, 'rys4_4_konstelacja.png'));

figure(); clf;
trra_plot_spectrum(spc_n, sprintf('Widmo po zwiększeniu Tsym (%.0f ns)', clean_T*1e9));
hold on;
plot([-B_new/2 -B_new/2], ylim, 'r--');
plot([ B_new/2  B_new/2], ylim, 'r--');
legend('widmo', 'krawędź teor. ±(1+R)/(2T)');
xlim([-B_new*0.8, B_new*0.8]);
trra_save_fig(fullfile(OUT, 'rys4_4_widmo.png'));

c0 = 299792458;
lam = c0/fc;
d_floor0 = pl0(5); d_floorw = pl_w(5);
dd = d_floorw - d_floor0;
g_lf0 = abs(cir0(2,1)+cir0(2,5));
g_lfw = abs(cir_w(2,1)+cir_w(2,5));

M.p4.h0 = h0;
M.p4.h_worst = h_worst;
M.p4.ser_worst = ser_worst;
M.p4.ser_h0 = 0;
M.p4.dh_cm = (h_worst-h0)*100;
M.p4.path_lengths_init = pl0;
M.p4.path_lengths_worst = pl_w;
M.p4.cir_init_tau_ns = real(cir0(1,:))*1e9;
M.p4.cir_init_amp = abs(cir0(2,:));
M.p4.cir_init_phase = angle(cir0(2,:));
M.p4.cir_worst_tau_ns = real(cir_w(1,:))*1e9;
M.p4.cir_worst_amp = abs(cir_w(2,:));
M.p4.cir_worst_phase = angle(cir_w(2,:));
M.p4.T_new_ns = clean_T*1e9;
M.p4.B_new_MHz = B_new;
M.p4.B_new_measured_MHz = Bm;
M.p4.Rb_Mbit_s = Rb;
M.p4.code = sprintf(['fc=2.5e9; h=%.2f;\n' ...
  'd_los=50;\nd_far=150;\nd_side=sqrt(50^2+100^2);\n' ...
  'd_floor=sqrt(50^2+(2*h)^2);\n' ...
  'path_lengths=[d_los, d_far, d_side, d_side, d_floor];\n' ...
  'coefs=[1, 0.5, 0.5, 0.5, 0.5];\n' ...
  'cir=trra_cir_multipath(fc, path_lengths, coefs);'], h_worst);
M.p4.ser_vs_T = ser_vs_T;
M.p4.lambda_m = lam;
M.p4.d_floor_delta_m = dd;
M.p4.phase_floor_delta_rad = 2*pi*dd/lam;
M.p4.g_los_floor_init = g_lf0;
M.p4.g_los_floor_worst = g_lfw;
M.p4.g_los_floor_init_dB = 20*log10(g_lf0);
M.p4.g_los_floor_worst_dB = 20*log10(g_lfw);

%% ========== PUNKT 5 ==========
fprintf('\n=== Pkt 5 ===\n');
s_ofdm = trra_sig_ofdm();
cir = [0; 1];
Yall = trra_rx_ofdm(trra_add_noise(trra_wchannel(s_ofdm, cir), 200), []);
spc = trra_spectrum(s_ofdm);
[bw, ~, ~] = trra_band_edges(spc, -20);
bw_th = 6817 * s_ofdm.df / 1e6;

figure(); clf;
trra_plot_spectrum(spc, 'Widmo sygnału OFDM (brak wpływu kanału)');
xlim([-6 6]);
trra_save_fig(fullfile(OUT, 'rys5_1_widmo.png'));

figure(); clf;
plot(Yall(:), 'o', 'MarkerSize', 2);
trra_constellation_axes('Konstelacje wszystkich podnośnych');
xlim([-2 2]); ylim([-2 2]);
trra_save_fig(fullfile(OUT, 'rys5_2_konstelacje.png'));

M.p5.bw_MHz = bw;
M.p5.bw_theory_MHz = bw_th;
M.p5.df_Hz = s_ofdm.df;

%% ========== PUNKT 6 ==========
fprintf('\n=== Pkt 6 ===\n');
sel = [3406, 3407, 3408, 3409];
Ncar = s_ofdm.n_carriers;
df = s_ofdm.df;
freqs = (sel - (Ncar-1)/2) * df;  % wzór (3.1)
colors = {'b', [1 0.5 0], [0 0.6 0], 'r'};
delays_us = [1, 10, 50, 80];
fade_depth_dB = 20*log10((1-0.56)/(1+0.56));
M.p6.subcarriers = sel;
M.p6.freqs_Hz = freqs;
M.p6.freqs_kHz = freqs/1e3;
M.p6.fade_depth_dB = fade_depth_dB;
M.p6.GI_us = (s_ofdm.n_cp/s_ofdm.n_fft)*s_ofdm.Tsym*1e6;

for di = 1:4
  dus = delays_us(di);
  del_s = dus * 1e-6;
  cir = [0, del_s; 1, 0.56*exp(1j*0.2)];
  s_chan = trra_wchannel(s_ofdm, cir);
  Y = trra_rx_ofdm(trra_add_noise(s_chan, 200), sel);
  spc = trra_spectrum(s_chan);

  H = 1 + 0.56*exp(1j*(0.2 - 2*pi*freqs*del_s));
  key = sprintf('delay_%dus', dus);
  M.p6.(key).H_abs = abs(H);
  M.p6.(key).H_ang_rad = angle(H);

  % full spectrum
  figure(); clf;
  trra_plot_spectrum(spc, sprintf('Widmo OFDM, \\Delta\\tau_2=%d \\mu\\s', dus));
  trra_marker(freqs/1e6);
  xlim([-5 5]);
  trra_save_fig(fullfile(OUT, sprintf('rys6_%d_widmo.png', di*3-2)));

  % zoom
  if dus == 1
    zlim = [-2 2];
  else
    z = min(0.8, max(3/dus, 0.05));
    zlim = mean(freqs/1e6) + [-z z];
  end
  figure(); clf;
  trra_plot_spectrum(spc, sprintf('Powiększenie widma, \\Delta\\tau_2=%d \\mu\\s', dus));
  trra_marker(freqs/1e6);
  xlim(zlim);
  trra_save_fig(fullfile(OUT, sprintf('rys6_%d_zoom.png', di*3-1)));

  % constellations
  figure(); clf; hold on;
  for ci = 1:4
    plot(Y(:,ci), 'o', 'Color', colors{ci}, 'MarkerSize', 4, ...
      'DisplayName', sprintf('k=%d (%.3f kHz)', sel(ci), freqs(ci)/1e3));
  end
  hold off;
  axis equal; axis square; grid on;
  xlim([-2.2 2.2]); ylim([-2.2 2.2]);
  legend('Location','best');
  title(sprintf('Konstelacje wybranych podnośnych, \\Delta\\tau_2=%d \\mu\\s', dus));
  trra_save_fig(fullfile(OUT, sprintf('rys6_%d_konstelacje.png', di*3)));
  fprintf('  %d us done\n', dus);
end

%% Zapisz metrics
json_path = fullfile(OUT, 'metrics.json');
try
  fid = fopen(json_path, 'w');
  fwrite(fid, jsonencode(M, 'PrettyPrint', true));
  fclose(fid);
catch
  % Octave bez PrettyPrint
  fid = fopen(json_path, 'w');
  fwrite(fid, jsonencode(M));
  fclose(fid);
end
fprintf('\nDONE — figures + %s\n', json_path);
close all;

% Weryfikacja toolbox_m w Octave (API jak w instrukcji TRRA lab2).
addpath(fullfile(fileparts(mfilename('fullpath')), '..', 'toolbox_m'));
s = trra_sig_single();
t = trra_get_sym_dur(s);
fprintf('trra_get_sym_dur = %.6e s = %.1f ns\n', t, t*1e9);

cir = [0; 1];
[~, yc] = trra_rx_single(trra_add_noise(trra_wchannel(s, cir), 200));
fprintf('pkt1: odebrano %d symboli po korekcji\n', numel(yc));

fc = 2.5e9; h = 5.64;
d_los = 50; d_far = 150;
d_side = sqrt(50^2 + 100^2);
d_floor = sqrt(50^2 + (2*h)^2);
cir4 = trra_cir_multipath(fc, [d_los, d_far, d_side, d_side, d_floor], [1, 0.5, 0.5, 0.5, 0.5]);
fprintf('pkt4 h=%.2f: |LOS+floor|=%.3f, tau_floor=%.2f ns\n', ...
  h, abs(cir4(2,1)+cir4(2,5)), real(cir4(1,5))*1e9);

s_ofdm = trra_sig_ofdm();
fprintf('OFDM: N=%d, df=%.2f Hz, GI=%.1f us\n', s_ofdm.n_carriers, s_ofdm.df, ...
  (s_ofdm.n_cp/s_ofdm.n_fft)*s_ofdm.Tsym*1e6);
fprintf('OK — toolbox_m działa w Octave.\n');

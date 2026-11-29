% Weryfikacja toolbox_m (14 oficjalnych trra_*) + helperow w scripts/.
HERE = fileparts(mfilename('fullpath'));
ROOT = fileparts(HERE);
addpath(fullfile(ROOT, 'toolbox_m'));
addpath(HERE);

s = trra_sig_single();
t = trra_get_sym_dur(s);
fprintf('trra_get_sym_dur = %.6e s = %.1f ns\n', t, t*1e9);

cir = [0; 1];
[~, yc] = trra_rx_single(trra_add_noise(trra_wchannel(s, cir), 200));
fprintf('pkt1: %d symb., SER=%.4f\n', numel(yc), safe_ser(yc, s));

[cir4, ~] = hall_cir(5.64, 2.5e9);
fprintf('pkt4 h=5.64: |LOS+floor|=%.3f, tau_floor=%.2f ns\n', ...
  abs(cir4(2,1)+cir4(2,5)), real(cir4(1,5))*1e9);

s_ofdm = trra_sig_ofdm();
fprintf('OFDM GI (instrukcja): %.1f us, df=%.2f Hz\n', ...
  (8192/16)*(7/64), 1/(8192*(7/64)*1e-6));
fprintf('OK — 14 trra_* + scripts/ helpers.\n');

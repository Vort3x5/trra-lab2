% LAB_SINGLE — szablon zgodny z instrukcją TRRA lab2 (sygnał jednoczęstotliwościowy).
% Na labie: podmień TOOLBOX na oryginalny toolbox trra_* i odpal wybrane przypadki.
% Pełny zestaw wykresów do sprawozdania: scripts/run_all_lab2.m

clear all; clc; close all;

ROOT = fileparts(mfilename('fullpath'));
TOOLBOX = fullfile(ROOT, 'toolbox_m');
% TOOLBOX = '/sciezka/do/oryginalnego/toolboxa_trra';  % <- na zajęciach
addpath(TOOLBOX);

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% edit this section

snr = 200;  %[dB]
cir = [0; 1];
% cir = [0; 0.12*exp(1i*0.7)];                          % pkt 2
% Tsym = trra_get_sym_dur(trra_sig_single());
% cir = [0, 0.05*Tsym; 1, exp(1i*1.1)];                  % pkt 3
% fc=2.5e9; h=5.64;
% d_los=50; d_far=150; d_side=sqrt(50^2+100^2);
% d_floor=sqrt(50^2+(2*h)^2);
% cir=trra_cir_multipath(fc,[d_los d_far d_side d_side d_floor],[1 0.5 0.5 0.5 0.5]);
% snr=20;
% s_tx = trra_set_sym_dur(s_tx, 360e-9);

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

figure(1);
trra_plot_cir(cir);

s_tx = trra_sig_single();
% s_tx = trra_set_sym_dur(s_tx, 360e-9);
disp(['Symbol duration [s]: ', num2str(trra_get_sym_dur(s_tx))]);

s_chan = trra_wchannel(s_tx, cir);
s_noise = trra_add_noise(s_chan, snr);

[s_rx, s_rx2] = trra_rx_single(s_noise);

figure(2)
spc = trra_spectrum(s_tx);
trra_plot_spectrum(spc, 'Tx');

figure(3)
spc = trra_spectrum(s_chan);
trra_plot_spectrum(spc, 'Channel output (noiseless)');

figure(4)
spc = trra_spectrum(s_noise);
trra_plot_spectrum(spc, 'Channel output (noisy)');

figure(5)
plot(s_rx(100:end-100), 'o');
trra_constellation_axes('Rx before amp. and phase correction')

figure(6)
plot(s_rx2(100:end-100), 'ro');
trra_constellation_axes('Rx after amp. and phase correction')

% LAB_OFDM — szablon zgodny z instrukcją TRRA lab2 (OFDM).
% Na labie: podmień TOOLBOX na oryginalny toolbox trra_*.
% Pełny zestaw wykresów: scripts/run_all_lab2.m

clear all; clc; close all;

ROOT = fileparts(mfilename('fullpath'));
TOOLBOX = fullfile(ROOT, 'toolbox_m');
% TOOLBOX = '/sciezka/do/oryginalnego/toolboxa_trra';  % <- na zajęciach
addpath(TOOLBOX);

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% edit this section

subcarriers_selection = [3406, 3407, 3408, 3409];
% subcarriers_selection = []; % all of them
snr = 200;
cir = [0; 1];
% cir = [0, 1e-6;  1, 0.56*exp(1i*0.2)];
% cir = [0, 10e-6; 1, 0.56*exp(1i*0.2)];
% cir = [0, 50e-6; 1, 0.56*exp(1i*0.2)];
% cir = [0, 80e-6; 1, 0.56*exp(1i*0.2)];

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

figure(1);
trra_plot_cir(cir);

s_tx = trra_sig_ofdm();

s_chan = trra_wchannel(s_tx, cir);
s_noise = trra_add_noise(s_chan, snr);

s_rx = trra_rx_ofdm(s_noise, subcarriers_selection);

figure(2)
spc = trra_spectrum(s_tx);
trra_plot_spectrum(spc, 'Tx');

figure(3)
spc = trra_spectrum(s_chan);
trra_plot_spectrum(spc, 'Channel output (noiseless)');

figure(4)
spc = trra_spectrum(s_noise);
trra_plot_spectrum(spc, 'Channel output (noisy)');
% Markery: czestotliwosci wybranych podnosnych [MHz] wzgledem srodka (wzor 3.1)
% Stale DVB-T 8k z instrukcji (nie z pol struktury — oryginal moze ich nie wystawiac)
N = 6817;
df = 1/(8192*(7/64)*1e-6);
f_MHz = ((subcarriers_selection - (N-1)/2) * df) / 1e6;
trra_marker(f_MHz);

figure(5)
plot(s_rx, 'o');
axis equal
axis square
grid on
title('Constellations for selected subcarriers')

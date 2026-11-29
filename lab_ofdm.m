clear all
clc
close all

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Parametry użyte w sprawozdaniu (Boniuk) — lab2 OFDM

% Wybrane 4 sąsiadujące podnośne (ok. środka pasma):
subcarriers_selection=[3406, 3407, 3408, 3409];
% subcarriers_selection=[]; % wszystkie

snr=200;  %[dB]

% --- Punkt 5: brak wpływu kanału ---
% cir=[0;1];

% --- Punkt 6: dwa promienie, Δτ = 1/10/50/80 us ---
% cir=[0, 1e-6;  1, 0.56*exp(1i*0.2)];
% cir=[0, 10e-6; 1, 0.56*exp(1i*0.2)];
% cir=[0, 50e-6; 1, 0.56*exp(1i*0.2)];
% cir=[0, 80e-6; 1, 0.56*exp(1i*0.2)];

cir=[0;1];

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%


figure(1);
trra_plot_cir(cir); 

s_tx=trra_sig_ofdm();

s_chan=trra_wchannel(s_tx,cir);
s_noise=trra_add_noise(s_chan,snr);

s_rx=trra_rx_ofdm(s_noise,subcarriers_selection);

figure(2)
spc=trra_spectrum(s_tx);
trra_plot_spectrum(spc,'Tx');

figure(3)
spc=trra_spectrum(s_chan);
trra_plot_spectrum(spc,'Channel output (noiseless)');

figure(4)
spc=trra_spectrum(s_noise);
trra_plot_spectrum(spc,'Channel output (noisy)');
% Markery na wybranych podnośnych (częstotliwości w MHz względem środka):
% Δf ≈ 1.116 kHz; k=3406..3409 → ok. -0.0022 … +0.0011 MHz
trra_marker([-0.002232, -0.001116, 0.0, 0.001116]);

figure(5)
plot(s_rx,'o');
axis equal
axis square
grid on
title('Constellations for selected subcarriers')

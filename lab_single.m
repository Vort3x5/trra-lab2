clear vars
clc
close all

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%
% Parametry użyte w sprawozdaniu (Boniuk) — lab2
% Uwaga: wartości dobrane zgodnie z instrukcją TRRA_2 v04.

snr=200;  %[dB] szum pomijalny (pkt 1–3); w pkt 4: snr=20

% --- Punkt 1 / 5: brak wpływu kanału ---
% cir=[0;1];

% --- Punkt 2: kanał wąskopasmowy ---
% cir=[0; 0.091781+0.077306i];

% --- Punkt 3: dwa promienie, równa moc, Δτ = {0.05,0.1,0.5,1.1}*Tsym ---
% Tsym odczytane z trra_get_sym_dur (tu ok. 200 ns)
% cir=[0, 0.05*Tsym; 1, exp(1i*1.1)];
% cir=[0, 0.1*Tsym;  1, exp(1i*1.1)];
% cir=[0, 0.5*Tsym;  1, exp(1i*1.1)];
% cir=[0, 1.1*Tsym;  1, exp(1i*1.1)];

% --- Punkt 4: hala 100x100x10, f=2.5 GHz, wsp. odbicia 0.5 ---
% fc=2.5e9; h=5.50;          % sytuacja początkowa
% h=5.05;                    % najgorszy przypadek (max. udział symboli poza obszarami decyzyjnymi)
% d_los=50;
% d_far=150;
% d_side=sqrt(50^2+100^2);
% d_floor=sqrt(50^2+(2*h)^2);
% path_lengths=[d_los, d_far, d_side, d_side, d_floor];
% coefs=[1, 0.5, 0.5, 0.5, 0.5];
% cir=trra_cir_multipath(fc, path_lengths, coefs);
% snr=20;
% s_tx = trra_set_sym_dur(s_tx, 280e-9);  % pierwszy T z praktycznie bezbłędną transmisją

% aktywny przypadek (domyślnie pkt 1):
cir=[0;1];
snr=200;

%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%%

figure(1);
trra_plot_cir(cir); 

s_tx=trra_sig_single();
% s_tx = trra_set_sym_dur(s_tx, 450e-9); % pkt 4 — zwiększenie Tsym
disp(['Symbol duration [s]: ',num2str(trra_get_sym_dur(s_tx))]);

s_chan=trra_wchannel(s_tx,cir);
s_noise=trra_add_noise(s_chan,snr);

[s_rx,s_rx2]=trra_rx_single(s_noise);

figure(2)
spc=trra_spectrum(s_tx);
trra_plot_spectrum(spc,'Tx');

figure(3)
spc=trra_spectrum(s_chan);
trra_plot_spectrum(spc,'Channel output (noiseless)');

figure(4)
spc=trra_spectrum(s_noise);
trra_plot_spectrum(spc,'Channel output (noisy)');

figure(5)
plot(s_rx(100:end-100),'o');
trra_constellation_axes('Rx before amp. and phase correction')

figure(6)
plot(s_rx2(100:end-100),'ro');
trra_constellation_axes('Rx after amp. and phase correction')

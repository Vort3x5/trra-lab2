function trra_plot_spectrum(spc, ftitle)
  plot(spc.f/1e6, spc.psd_db, 'LineWidth', 1);
  xlabel('Częstotliwość względem nośnej [MHz]');
  ylabel('Widmo [dB]');
  title(ftitle);
  grid on;
  ylim([-60 5]);
end

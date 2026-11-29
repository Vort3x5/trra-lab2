function trra_plot_spectrum(spc, ftitle)
% ASCII labels — Ghostscript/FLTK nie radza sobie z polskimi znakami.
  if isfield(spc, 'f')
    f = spc.f;
  elseif isfield(spc, 'freq')
    f = spc.freq;
  else
    f = spc.freqs;
  end
  if isfield(spc, 'psd_db')
    p = spc.psd_db;
  elseif isfield(spc, 'Pdb')
    p = spc.Pdb;
  else
    p = spc.psd;
  end
  if max(abs(f)) > 100
    fplot = f / 1e6;
  else
    fplot = f;
  end
  plot(fplot, p, 'LineWidth', 1);
  xlabel('Frequency vs carrier [MHz]');
  ylabel('Spectrum [dB]');
  title(ftitle);
  grid on;
  ylim([-60 5]);
end

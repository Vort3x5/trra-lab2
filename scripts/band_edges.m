function [B_MHz, fL_MHz, fR_MHz] = band_edges(spc, floor_db)
%BAND_EDGES  Szerokosc widma do poziomu floor_db (domyslnie -50 dB).
%  Akceptuje spc.f / spc.psd_db (toolbox_m) lub frekwentne warianty pol.
  if nargin < 2, floor_db = -50; end
  if isfield(spc, 'f')
    f = spc.f;
  elseif isfield(spc, 'freq')
    f = spc.freq;
  elseif isfield(spc, 'freqs')
    f = spc.freqs;
  else
    error('band_edges: spectrum struct has no frequency field (f/freq/freqs)');
  end
  if isfield(spc, 'psd_db')
    p = spc.psd_db;
  elseif isfield(spc, 'Pdb')
    p = spc.Pdb;
  elseif isfield(spc, 'psd')
    p = spc.psd;
    if max(p) > 0, p = 10*log10(p/max(p) + 1e-18); end
  else
    error('band_edges: spectrum struct has no PSD field (psd_db/Pdb/psd)');
  end
  f = f(:); p = p(:);
  mid = floor(numel(p)/2) + 1;
  iL = mid;
  while iL > 1 && p(iL) > floor_db
    iL = iL - 1;
  end
  iR = mid;
  while iR < numel(p) && p(iR) > floor_db
    iR = iR + 1;
  end
  % f moze byc w Hz lub juz w MHz
  if max(abs(f)) > 100
    fL_MHz = f(iL) / 1e6;
    fR_MHz = f(iR) / 1e6;
  else
    fL_MHz = f(iL);
    fR_MHz = f(iR);
  end
  B_MHz = abs(fR_MHz - fL_MHz);
end

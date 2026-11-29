function [B_MHz, fL_MHz, fR_MHz] = trra_band_edges(spc, floor_db)
%TRRA_BAND_EDGES  Szerokość widma do poziomu floor_db (domyślnie -50 dB).
  if nargin < 2, floor_db = -50; end
  f = spc.f;
  p = spc.psd_db;
  mid = floor(numel(p)/2) + 1;
  iL = mid;
  while iL > 1 && p(iL) > floor_db
    iL = iL - 1;
  end
  iR = mid;
  while iR < numel(p) && p(iR) > floor_db
    iR = iR + 1;
  end
  fL_MHz = f(iL) / 1e6;
  fR_MHz = f(iR) / 1e6;
  B_MHz = abs(fR_MHz - fL_MHz);
end

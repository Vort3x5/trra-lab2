function [cir, path_lengths] = trra_hall_cir(h, fc)
%TRRA_HALL_CIR  CIR hali 100x100x10 m (pkt 4 instrukcji).
  if nargin < 2, fc = 2.5e9; end
  d_los = 50;
  d_far = 150;
  d_side = sqrt(50^2 + 100^2);
  d_floor = sqrt(50^2 + (2*h)^2);
  path_lengths = [d_los, d_far, d_side, d_side, d_floor];
  coefs = [1, 0.5, 0.5, 0.5, 0.5];
  cir = trra_cir_multipath(fc, path_lengths, coefs);
end

function cir = trra_cir_multipath(fcarrier, path_lengths, coefs)
  c0 = 299792458;
  d = path_lengths(:).';
  g = coefs(:).';
  tau = (d - d(1)) / c0;
  amp = g .* (d(1) ./ d) .* exp(-1j * 2 * pi * fcarrier * (d - d(1)) / c0);
  cir = [tau; amp];
end

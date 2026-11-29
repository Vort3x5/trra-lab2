function ser = ofdm_ser(Y, tx_syms)
%OFDM_SER  SER po trra_rx_ofdm vs nadane data_syms.
  if nargin < 2 || isempty(tx_syms)
    ser = NaN;
    return;
  end
  Y = Y(:);
  tx = tx_syms(:);
  n = min(numel(Y), numel(tx));
  Y = Y(1:n); tx = tx(1:n);
  refs = exp(1j * (pi/4 + (0:3)*pi/2));
  [~, yi] = min(abs(Y - refs), [], 2); yi = yi - 1;
  [~, ti] = min(abs(tx - refs), [], 2); ti = ti - 1;
  best = 1;
  for k = 0:3
    err = mean(yi ~= mod(ti + k, 4));
    if err < best, best = err; end
  end
  ser = best;
end

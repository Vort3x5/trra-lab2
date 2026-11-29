function ser = qpsk_ser(y_corr, tx_syms)
%QPSK_SER  Stopa bledow symbolowych vs nadane symbole QPSK.
  if nargin < 2 || isempty(tx_syms)
    ser = NaN;
    return;
  end
  y = y_corr(:);
  tx = tx_syms(:);
  y_idx = local_idx(y);
  best = 1;
  max_sh = min(300, max(numel(tx) - numel(y), 1));
  for sh = 0:max_sh-1
    t = tx(1+sh : sh+numel(y));
    if numel(t) < numel(y), break; end
    t_idx = local_idx(t);
    for k = 0:3
      err = mean(y_idx ~= mod(t_idx + k, 4));
      if err < best, best = err; end
    end
  end
  ser = best;
end

function idx = local_idx(z)
  refs = exp(1j * (pi/4 + (0:3)*pi/2));
  d = abs(z(:) - refs);
  [~, idx] = min(d, [], 2);
  idx = idx - 1;
end

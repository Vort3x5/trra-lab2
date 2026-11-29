function ser = trra_qpsk_ser(y_corr, tx_syms)
%TRRA_QPSK_SER  Stopa błędów symbolowych vs nadane symbole QPSK.
%   Obszary decyzyjne = ćwiartki (osie I/Q) dla konstelacji na przekątnych.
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
  idx = idx - 1; % 0..3
end

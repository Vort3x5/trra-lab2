function y = trra_rx_ofdm(sig, C)
  n_fft = sig.n_fft;
  n_cp = sig.n_cp;
  n_carriers = sig.n_carriers;
  k0 = n_fft/2 - (n_carriers-1)/2;
  carrier_idx = k0 + (0:n_carriers-1);
  frame = n_fft + n_cp;
  n_sym = floor(numel(sig.x) / frame);
  if isempty(C)
    sel = 1:n_carriers;
  else
    sel = C + 1; % C is 0-based carrier index as in lab scripts
  end
  y = zeros(n_sym, numel(sel));
  for s = 1:n_sym
    seg = sig.x((s-1)*frame + 1 : s*frame);
    useful = seg(n_cp+1:end);
    X = fftshift(fft(useful)) / sqrt(n_fft);
    all_c = X(carrier_idx+1);
    y(s, :) = all_c(sel).';
  end
end

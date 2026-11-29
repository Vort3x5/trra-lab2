function sig_out = trra_add_noise(sig_in, snr)
  sig_out = sig_in;
  if snr >= 150
    return;
  end
  p_sig = mean(abs(sig_in.x).^2);
  p_n = p_sig / (10^(snr/10));
  noise = sqrt(p_n/2) * (randn(size(sig_in.x)) + 1j*randn(size(sig_in.x)));
  sig_out.x = sig_in.x + noise;
end

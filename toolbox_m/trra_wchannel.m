function sig_out = trra_wchannel(sig_in, cir)
  tau = real(cir(1, :));
  c = cir(2, :);
  n = numel(sig_in.x);
  X = fft(sig_in.x);
  f = (0:n-1);
  f(f >= ceil(n/2)) = f(f >= ceil(n/2)) - n;
  f = f * (sig_in.fs / n);
  H = zeros(1, n);
  for k = 1:numel(tau)
    H = H + c(k) * exp(-1j * 2 * pi * f * tau(k));
  end
  y = ifft(X .* H.');
  sig_out = sig_in;
  sig_out.x = y;
end

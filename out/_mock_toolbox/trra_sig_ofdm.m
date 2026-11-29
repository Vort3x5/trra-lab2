function sig = trra_sig_ofdm()
  T = 7/64 * 1e-6;
  n_fft = 8192;
  n_cp = n_fft / 16;
  Tu = n_fft * T;
  df = 1 / Tu;
  n_carriers = 6817;
  fs = 1 / T;
  n_sym = 40;
  k0 = n_fft/2 - (n_carriers-1)/2; % 688 → k=3408 at DC
  carrier_idx = k0 + (0:n_carriers-1);
  if exist('rng', 'builtin') || exist('rng', 'file')
    try, rng(2, 'twister'); catch, rand('seed', 2); randn('seed', 2); end %#ok<*RAND>
  else
    rand('seed', 2); randn('seed', 2); %#ok<*RAND>
  end
  bits = randi([0 3], n_sym, n_carriers);
  data = exp(1j * (pi/4 + bits * pi/2));
  frames = [];
  for s = 1:n_sym
    X = zeros(n_fft, 1);
    X(carrier_idx+1) = data(s, :).'; % 1-based
    x = ifft(ifftshift(X)) * sqrt(n_fft);
    frames = [frames; x(end-n_cp+1:end); x]; %#ok<AGROW>
  end
  sig.x = frames;
  sig.fs = fs;
  sig.Tsym = Tu;
  sig.kind = 'ofdm';
  sig.n_fft = n_fft;
  sig.n_cp = n_cp;
  sig.n_carriers = n_carriers;
  sig.df = df;
  sig.data_syms = data;
  sig.sps = 1;
  sig.beta = 0;
end

function sig_out = trra_set_sym_dur(sig_in, t)
  % Zmiana czasu trwania symbolu — przebudowa sygnału z tym samym seedem.
  Tsym = t;
  sps = sig_in.sps;
  beta = sig_in.beta;
  n_sym = numel(sig_in.data_syms);
  if exist('rng', 'builtin') || exist('rng', 'file')
    try, rng(1, 'twister'); catch, rand('seed', 1); randn('seed', 1); end %#ok<*RAND>
  else
    rand('seed', 1); randn('seed', 1); %#ok<*RAND>
  end
  bits = randi([0 3], n_sym, 1);
  syms = exp(1j * (pi/4 + bits * pi/2));
  % rrc
  span = 8;
  n = (-span*sps:span*sps).';
  tt = n / sps;
  h = zeros(size(tt));
  for i = 1:numel(tt)
    ti = tt(i);
    if abs(ti) < 1e-12
      h(i) = 1 - beta + 4*beta/pi;
    elseif beta > 0 && abs(abs(ti) - 1/(4*beta)) < 1e-10
      h(i) = (beta/sqrt(2)) * ((1+2/pi)*sin(pi/(4*beta)) + (1-2/pi)*cos(pi/(4*beta)));
    else
      num = sin(pi*ti*(1-beta)) + 4*beta*ti*cos(pi*ti*(1+beta));
      den = pi*ti*(1 - (4*beta*ti)^2);
      h(i) = num / den;
    end
  end
  h = h / sqrt(sum(h.^2));
  ups = zeros(n_sym * sps, 1);
  ups(1:sps:end) = syms;
  x = conv(ups, h, 'same');
  sig_out = sig_in;
  sig_out.x = x;
  sig_out.Tsym = Tsym;
  sig_out.fs = sps / Tsym;
  sig_out.data_syms = syms;
end

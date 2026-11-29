function sig = trra_sig_single()
  % Generator sygnału jednoczęstotliwościowego QPSK (RRC, R=0.95).
  Tsym = 2e-7;
  sps = 8;
  beta = 0.95;
  n_sym = 5000;
  local_seed(1);
  bits = randi([0 3], n_sym, 1);
  syms = exp(1j * (pi/4 + bits * pi/2));
  pulse = local_rrc(8, sps, beta);
  ups = zeros(n_sym * sps, 1);
  ups(1:sps:end) = syms;
  x = conv(ups, pulse, 'same');
  sig.x = x;
  sig.fs = sps / Tsym;
  sig.Tsym = Tsym;
  sig.kind = 'single';
  sig.sps = sps;
  sig.beta = beta;
  sig.data_syms = syms;
end

function local_seed(seed)
  if exist('rng', 'builtin') || exist('rng', 'file')
    try, rng(seed, 'twister'); return; catch, end
  end
  rand('seed', seed); %#ok<*RAND>
  randn('seed', seed);
end

function h = local_rrc(span, sps, beta)
  n = (-span*sps:span*sps).';
  t = n / sps;
  h = zeros(size(t));
  for i = 1:numel(t)
    ti = t(i);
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
end

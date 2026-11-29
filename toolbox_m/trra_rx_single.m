function [y, y_corr] = trra_rx_single(sig)
  sps = sig.sps;
  beta = sig.beta;
  span = 8;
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
  mf = conv(sig.x, flipud(h(:)), 'same');
  % Timing: mean(|s|^2) — abs(mean(s))≈0 dla zrównoważonego QPSK i jest niestabilne.
  best_o = 0; best_m = -1;
  for o = 0:sps-1
    s = mf(1+o:sps:end);
    m = mean(abs(s).^2);
    if m > best_m
      best_m = m; best_o = o;
    end
  end
  y = mf(1+best_o:sps:end);
  if numel(y) > 200
    y = y(81:end-80);
  end
  amp = sqrt(mean(abs(y).^2));
  y_n = y / amp;
  refs = exp(1j * (pi/4 + (0:3)*pi/2));
  phi0 = angle(mean(y_n.^4)) / 4 - pi/4;
  best = y_n; best_e = 1e99;
  for k = 0:3
    for dphi = linspace(-0.2, 0.2, 21)
      yc = y_n * exp(-1j * (phi0 + k*pi/2 + dphi));
      d = abs(yc(:) - refs);
      e = mean(min(d, [], 2).^2);
      if e < best_e
        best_e = e; best = yc;
      end
    end
  end
  y_corr = best;
end

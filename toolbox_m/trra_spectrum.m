function spc = trra_spectrum(sig)
  nfft = 8192;
  x = sig.x(:);
  if numel(x) < nfft
    nfft = 2^floor(log2(max(numel(x), 8)));
  end
  hop = floor(nfft/2);
  if exist('hanning', 'file')
    win = hanning(nfft);
  else
    win = hann(nfft);
  end
  acc = zeros(nfft, 1);
  nseg = 0;
  for i = 1:hop:(numel(x)-nfft+1)
    seg = x(i:i+nfft-1) .* win;
    P = abs(fftshift(fft(seg))).^2;
    acc = acc + P;
    nseg = nseg + 1;
  end
  if nseg == 0
    seg = zeros(nfft, 1);
    seg(1:numel(x)) = x;
    acc = abs(fftshift(fft(seg .* win))).^2;
    nseg = 1;
  end
  psd = acc / nseg;
  psd_db = 10*log10(psd / max(psd) + 1e-18);
  f = ((0:nfft-1) - nfft/2).' * (sig.fs / nfft);
  spc.f = f;
  spc.psd_db = psd_db;
  spc.fs = sig.fs;
end

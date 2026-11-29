function rng_seed(seed)
%RNG_SEED  Kompatybilny seed dla Octave i MATLAB (helper sprawozdania).
  if exist('rng', 'builtin') || exist('rng', 'file')
    try
      rng(seed, 'twister');
      return;
    catch
    end
  end
  rand('seed', seed); %#ok<*RAND>
  randn('seed', seed);
end

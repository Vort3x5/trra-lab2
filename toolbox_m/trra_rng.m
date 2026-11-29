function trra_rng(seed)
%TRRA_RNG  Kompatybilny seed dla Octave i MATLAB.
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

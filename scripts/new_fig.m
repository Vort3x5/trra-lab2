function new_fig(wide)
%NEW_FIG  Nowa figura; wide=true -> proporcje pod dwa subploty.
  if nargin < 1, wide = false; end
  figure();
  if wide
    set(gcf, 'Position', [40 80 1100 420]);
  else
    set(gcf, 'Position', [40 80 700 480]);
  end
end

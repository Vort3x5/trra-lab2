function save_fig(path)
%SAVE_FIG  Zapis biezacej figury do PNG (Octave/MATLAB, ASCII-safe).
  set(gcf, 'Visible', 'on');
  drawnow;
  set(gcf, 'PaperPositionMode', 'auto');
  print(gcf, path, '-dpng', '-r150');
  close(gcf);
end

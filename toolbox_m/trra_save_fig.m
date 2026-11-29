function trra_save_fig(path)
%TRRA_SAVE_FIG  Zapis bieżącej figury do PNG (Octave/MATLAB).
%  FLTK wymaga widocznej figury — pod Xvfb ustaw Visible=on przed print.
  set(gcf, 'Visible', 'on');
  drawnow;
  set(gcf, 'PaperPositionMode', 'auto');
  print(gcf, path, '-dpng', '-r150');
  close(gcf);
end

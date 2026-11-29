function trra_marker(fMHz)
  hold on;
  for f = fMHz(:).'
    plot([f f], ylim, 'r--', 'LineWidth', 0.9);
  end
  hold off;
end

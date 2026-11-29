function trra_constellation_axes(ftitle)
  axis equal; axis square; grid on;
  xlim([-1.8 1.8]); ylim([-1.8 1.8]);
  xlabel('I'); ylabel('Q');
  title(ftitle);
end

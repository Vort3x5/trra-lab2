function trra_plot_cir(cir)
  stem(real(cir(1,:))*1e9, abs(cir(2,:)), 'filled');
  xlabel('Delay [ns]');
  ylabel('|c|');
  title('Channel impulse response');
  grid on;
  xticks(0:100:400);
end

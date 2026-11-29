function trra_plot_cir(cir)
  stem(real(cir(1,:))*1e9, abs(cir(2,:)), 'filled');
  xlabel('Opóźnienie [ns]');
  ylabel('|c|');
  title('Odpowiedź impulsowa');
  grid on;
end

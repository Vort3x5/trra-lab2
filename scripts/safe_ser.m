function ser = safe_ser(y, sig)
%SAFE_SER  qpsk_ser jesli sig ma data_syms, inaczej NaN.
  if isstruct(sig) && isfield(sig, 'data_syms') && ~isempty(sig.data_syms)
    ser = qpsk_ser(y, sig.data_syms);
  else
    ser = NaN;
  end
end

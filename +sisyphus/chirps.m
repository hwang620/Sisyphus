function [data, helper] = chirps(symbols, c, shiftHz)
%CHIRPS Column vectors of consecutive, unit-amplitude complex baseband symbols.
% Eq. (3)-(5). The transmitter knows i. The receiver only sees the mixer output.
arguments
    symbols (:,1) double {mustBeInteger,mustBeNonnegative,mustBeNonempty}
    c struct
    shiftHz (1,1) double {mustBeFinite} = 0
end
assert(all(symbols < c.n), 'sisyphus:Symbol', 'Symbols must be in [0, 2^SF-1].');
assert(1.5*c.bw + abs(shiftHz) < c.fs/2, 'sisyphus:Aliasing', 'Increase oversampling.');
% Time in chips, phase in cycles. One column per symbol, no endpoint sample.
u = (0:c.length-1)' / c.os;
i = symbols.';
phase = u.*(i/c.n - 0.5) + u.^2/(2*c.n);
wrap = max(0, u - (c.n-i));
data = reshape(exp(2i*pi*(phase-wrap)), [], 1);
helper = reshape(exp(2i*pi*phase), [], 1);
if shiftHz ~= 0
    helper = helper .* exp(2i*pi*shiftHz*(0:numel(helper)-1)'/c.fs);
end
end

function [symbols, widths] = decode_pwm(pwm, c)
%DECODE_PWM Decode complete symbol windows at a known payload boundary.
% Return NaN for a missing pulse. A full-width pulse encodes symbol zero.
arguments
    pwm (:,1) {mustBeNonempty,mustBeMember(pwm,[0 1])}
    c struct
end
assert(mod(numel(pwm),c.length)==0, 'sisyphus:Length', 'Incomplete symbol.');
blocks = reshape(logical(pwm),c.length,[]);
% First falling edge; a sentinel handles the all-high symbol.
[~, edge] = max([~blocks; true(1,size(blocks,2))],[],1);
widths = edge.'-1;
symbols = c.n-round(widths/c.os);
symbols(symbols==c.n) = NaN;
end

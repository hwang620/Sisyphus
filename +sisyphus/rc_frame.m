function [pwm,env] = rc_frame(symbols,c,delay,snr,stream)
%RC_FRAME Continuous frame through a first-order RC and one-bit comparator.
% Extra idle ticks retain the last edge after causal filter delay.
arguments
    symbols (:,1) double
    c struct
    delay (1,1) double {mustBeInteger,mustBeFinite} = 0
    snr (1,1) double {mustBeReal,mustBePositive} = Inf
    stream (1,1) RandStream = RandStream('mt19937ar','Seed',123)
end
assert(abs(delay)<c.length,'sisyphus:Delay','Delay must be shorter than one symbol.');
[d,h] = sisyphus.frame(symbols,c);
idle = zeros(c.length,1);
d = [idle; d; idle];
h = [idle; h; idle];
% Zero extension, not circular wrap.
idx = (1:numel(h))'-delay;
keep = idx>=1 & idx<=numel(h);
h(keep) = h(idx(keep));
h(~keep) = 0;
if isfinite(snr)
    scale = 10^(-snr/20)/sqrt(2);
    noise = @() scale*complex(randn(stream,size(d)),randn(stream,size(d)));
    d = d+noise();
    h = h+noise();
end
[pwm,env] = sisyphus.frontend(h.*conj(d),c,"rc");
end

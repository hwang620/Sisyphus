function [symbols, mismatch, candidate] = fit_pwm(pwm, c)
%FIT_PWM Minimize disagreements with a high prefix and a low suffix.
% Include the all-low template as an erasure. For equal scores choose the
% shortest high interval, including zero. This needs only high/low run lengths.
arguments
    pwm (:,1) {mustBeNonempty,mustBeMember(pwm,[0 1])}
    c struct
end
assert(mod(numel(pwm),c.length)==0,'sisyphus:Length','Incomplete PWM window.');
% Relative to all-low, extending the prefix by one chip corrects every high
% tick and introduces an error at every low tick of that chip.
high = reshape(sum(reshape(pwm,c.os,[]),1),c.n,[]);
score = cumsum(2*high-c.os,1);
[best,width] = max(score,[],1);
candidate = c.n-width.'; % Best physically valid prefix, even when all-low wins.
symbols = candidate;
symbols(best<=0) = NaN;
mismatch = (sum(high,1)-max(best,0)).';
end

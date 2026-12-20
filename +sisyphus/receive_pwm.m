function rx = receive_pwm(pwm,c,count)
%RECEIVE_PWM Decode one frame with the network IDs in sisyphus.frame.
% Use the falling edge before SFD as the clock reference. A delayed helper
% may move the first rising edge, especially at the first payload symbol.
arguments
    pwm (:,1) {mustBeNonempty,mustBeMember(pwm,[0 1])}
    c struct
    count (1,1) double {mustBePositive,mustBeInteger,mustBeFinite}
end
assert(c.sf>=7,'sisyphus:FrameSF','Expected SF >= 7 and network IDs 24, 32.');
rx = struct('status',"no_sfd",'first',NaN,'rise',NaN,'symbols',nan(count,1), ...
    'mismatch',nan(count,1),'candidate',nan(count,1),'complete',0);
% NetID 32 contributes 32 low chips immediately before the 2.25-symbol SFD.
expected = 32*c.os + 9*c.length/4;
tolerance = floor(c.length/8);
% A short positive excursion during the SFD must not reset the clock.
% Accumulate high ticks since the last sustained high-to-low transition.
limit = floor(c.length/16);
changes = [1;find(diff(double(pwm))~=0)+1];
fall = NaN;
spikes = 0;
for k = 2:numel(changes)
    edge = changes(k);
    if ~pwm(edge)
        dt = edge-changes(k-1);
        if dt>=limit
            fall = edge;
            spikes = 0;
        else
            spikes = spikes+dt;
        end
    elseif spikes<limit && abs(edge-fall-expected)<=tolerance
        rx.first = fall+expected;
        rx.rise = edge;
        break
    end
end
if isnan(rx.first), return; end
rx.complete = min(count,max(0,floor((numel(pwm)-rx.first+1)/c.length)));
rx.status = "truncated";
if rx.complete==0, return; end
last = rx.first+rx.complete*c.length-1;
idx = 1:rx.complete;
[rx.symbols(idx),rx.mismatch(idx),rx.candidate(idx)] = sisyphus.fit_pwm(pwm(rx.first:last),c);
if rx.complete==count, rx.status = "ok"; end
end

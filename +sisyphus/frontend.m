function [pwm, envelope] = frontend(lsb, c, mode)
%FRONTEND Two explicitly different LPF approximations for the complex LSB.
arguments
    lsb (:,1) double {mustBeFinite,mustBeNonempty}
    c struct
    mode (1,1) string {mustBeMember(mode,["chip","rc"])} = "chip"
end
assert(c.threshold > 0 && c.threshold < 1, 'sisyphus:Threshold', 'Use 0 < threshold < 1.');
if mode == "chip"
    % Synchronous integrate-and-dump. A full BW cycle cancels within a chip.
    assert(mod(numel(lsb),c.os)==0, 'sisyphus:Length', 'Incomplete chip.');
    envelope = repelem(abs(mean(reshape(lsb,c.os,[]),1)).', c.os);
else
    % Causal first-order equivalent RC, zero initial state, continuous across symbols.
    assert(c.rcHz>0 && c.rcHz<c.fs/2,'sisyphus:Cutoff','Invalid RC cutoff.');
    pole = exp(-2*pi*c.rcHz/c.fs);
    envelope = abs(filter(1-pole,[1 -pole],lsb));
end
pwm = envelope >= c.threshold;
end

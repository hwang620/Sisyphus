function c = config(sf, bw, os)
%CONFIG Spreading factor, bandwidth in Hz, and samples per chip.
arguments
    sf (1,1) double {mustBeInteger,mustBeInRange(sf,5,12)} = 7
    bw (1,1) double {mustBePositive,mustBeFinite} = 125e3
    os (1,1) double {mustBeInteger,mustBeGreaterThanOrEqual(os,4)} = 8
end
c.sf = sf;
c.bw = bw;
c.os = os;
c.n = 2^sf;
c.fs = os*bw;
c.length = os*c.n;
c.ts = c.n/bw;
c.cf = 433e6;        % RF metadata only
c.rcHz = 1.3e3;     % initial LPF setting in Sec. VIII
c.threshold = 0.5;  % normalized amplitude, modeling choice
end

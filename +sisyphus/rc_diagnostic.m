function [stats,detail] = rc_diagnostic()
%RC_DIAGNOSTIC Probe isolated SF7 symbols with a causal RC and edge timer.
% One low-signal guard after each symbol gives the capacitor time to discharge.
c = sisyphus.config();
sent = (0:c.n-1)';
[d,h] = sisyphus.chirps(sent,c);
mix = reshape(h.*conj(d),c.length,[]);
guard = zeros(2*c.length,c.n);
z = [mix;guard];
cutoff_Hz = [c.rcHz; 5000; 10000; 20000; 40000];
missing = zeros(size(cutoff_Hz));
correct = missing;
rows = cell(numel(cutoff_Hz),1);
for k = 1:numel(cutoff_Hz)
    c.rcHz = cutoff_Hz(k);
    pwm = reshape(sisyphus.frontend(z(:),c,'rc'),size(z));
    edges = diff([zeros(1,c.n); double(pwm)]);
    width = nan(c.n,1);
    pulses = sum(edges==1,1)';
    for j = 1:c.n
        rise = find(edges(:,j)==1,1);
        fall = find(edges(:,j)==-1,1);
        if ~isempty(rise) && ~isempty(fall) && fall>rise
            width(j) = fall-rise;
        end
    end
    estimate = c.n-round(width/c.os);
    estimate(estimate<0 | estimate>=c.n) = NaN;
    missing(k) = sum(isnan(estimate));
    correct(k) = sum(estimate==sent);
    rows{k} = table(repmat(c.rcHz,c.n,1),sent,pulses,width*1e6/c.fs,estimate, ...
        'VariableNames',{'cutoff_Hz','symbol','pulses','first_width_us','estimate'});
end
detail = vertcat(rows{:});
stats = table(cutoff_Hz,correct,missing,c.n-correct-missing, ...
    'VariableNames',{'cutoff_Hz','correct','erased','wrong'});
end

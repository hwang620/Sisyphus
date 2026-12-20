function first = find_payload(pwm, c)
%FIND_PAYLOAD Rising edge after at least two low symbols (Sec. VII-C).
% A preceding high avoids locking on idle. The last NetID may extend the low.
arguments
    pwm (:,1) {mustBeNonempty,mustBeMember(pwm,[0 1])}
    c struct
end
edges = diff(double(pwm));
fall = find(edges==-1)+1;
rise = find(edges==1)+1;
if ~isempty(rise) && ~isempty(fall) && rise(1)<fall(1)
    rise(1) = [];
end
count = min(numel(fall),numel(rise));
idx = find(rise(1:count)-fall(1:count)>=2*c.length,1);
assert(~isempty(idx),'sisyphus:NoSFD','No complete SFD followed by a payload pulse.');
first = rise(idx);
end

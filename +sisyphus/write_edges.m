function write_edges(file,pwm)
%WRITE_EDGES One row at tick 0, transitions, and an exclusive terminal row.
arguments
    file (1,1) string
    pwm (:,1) {mustBeNonempty,mustBeMember(pwm,[0 1])}
end
idx = [1; find(diff(double(pwm))~=0)+1];
tick = [idx-1; numel(pwm)];
level = double([pwm(idx); pwm(end)]);
writetable(table(tick,level),file);
end

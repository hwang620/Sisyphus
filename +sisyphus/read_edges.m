function [pwm, firstTick] = read_edges(file)
%READ_EDGES Load a single active-high comparator capture. Final tick is exclusive.
arguments
    file (1,1) string
end
[fid,msg] = fopen(file,'rt');
assert(fid>=0,'sisyphus:Read','%s',msg);
cleanup = onCleanup(@() fclose(fid));
assert(strcmp(fgetl(fid),'tick,level'),'sisyphus:EdgeFormat','Expected tick,level CSV.');
% Reject skipped fields, invalid rows and nonnumeric input rather than
% silently swallowing a malformed transition in a laboratory capture.
lines = readlines(file,'EmptyLineRule','skip');
lines = lines(2:end);
assert(numel(lines)>=2 && all(~cellfun('isempty',regexp(cellstr(lines), ...
    '^[0-9]+,[01]$','once'))),'sisyphus:EdgeFormat','Expected unsigned tick and binary level.');
rows = str2double(split(lines,','));
ticks = rows(:,1);
levels = rows(:,2);
dt = diff(ticks);
assert(all(ticks<=4294967295) && all(dt>0) && all(diff(levels(1:end-1))~=0) && ...
    levels(end)==levels(end-1),'sisyphus:EdgeFormat', ...
    'Use increasing uint32 ticks, transitions only, and an exclusive end row.');
assert(ticks(end)-ticks(1)<=1e7,'sisyphus:EdgeLength','Split captures above 10 million ticks.');
firstTick = ticks(1);
pwm = repelem(logical(levels(1:end-1)),dt);
end

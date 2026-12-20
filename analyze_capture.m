function [rows,rx] = analyze_capture(file,c,count,reference)
%ANALYZE_CAPTURE Decode one tick,level CSV. Reference affects scoring only.
% Example: rows = analyze_capture('edges.csv',sisyphus.config(7,125e3,8),64)
arguments
    file (1,1) string
    c struct
    count (1,1) double {mustBeInteger,mustBePositive,mustBeFinite}
    reference (:,1) double {mustBeNonnegative,mustBeInteger} = []
end
assert(count*c.length<=1e7,'sisyphus:EdgeLength','Requested frame is too long.');
[pwm,t0] = sisyphus.read_edges(file);
rx = sisyphus.receive_pwm(pwm,c,count);
index = (1:count)';
startTick = t0+rx.first-1+(index-1)*c.length;
startTick(index>rx.complete) = NaN;
rows = table(index,startTick,rx.symbols,rx.mismatch,rx.candidate, ...
    'VariableNames',{'index','start_tick','symbol','mismatch_ticks','candidate'});
if ~isempty(reference)
    assert(numel(reference)==count && all(reference<c.n),'sisyphus:Reference', ...
        'Supply one valid reference symbol per requested window.');
    rows.reference = reference;
    rows.error = reference~=rx.symbols;
    rx.ser = mean(rows.error); % Missing windows and erasures count as errors.
end
end

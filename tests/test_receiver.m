function tests = test_receiver
tests = functiontests(localfunctions);
end

function setupOnce(t)
root = fileparts(fileparts(mfilename('fullpath')));
t.applyFixture(matlab.unittest.fixtures.PathFixture(root));
end

function testTemplateSearch(t)
c = sisyphus.config(7,125e3,5);
s = RandStream('mt19937ar','Seed',11);
p = rand(s,c.length,30)>0.48;
p(:,1:3) = [false(c.length,1) true(c.length,1) (1:c.length)'<=c.os];
[rx,cost,candidate] = sisyphus.fit_pwm(p(:),c);
templates = (1:c.length)' <= (0:c.os:c.length);
for j = 1:size(p,2)
    [v,k] = min(sum(templates~=p(:,j),1));
    verifyEqual(t,cost(j),v);
    [~,valid] = min(sum(templates(:,2:end)~=p(:,j),1));
    verifyEqual(t,candidate(j),c.n-valid);
    if k==1
        verifyTrue(t,isnan(rx(j)));
    else
        verifyEqual(t,rx(j),c.n-k+1);
    end
end
end

function testGlitchesAndRepeats(t)
c = sisyphus.config();
sent = [50; 0; 0; 127; 126; 64];
[d,h] = sisyphus.frame(sent,c);
p = sisyphus.frontend(h.*conj(d),c);
first = 12.25*c.length+1;
p(11*c.length+(1:7)) = true;
p(first:first+9) = false;
p(first+90:first+95) = false;
rx = sisyphus.receive_pwm(p,c,numel(sent));
verifyEqual(t,rx.first,first);
verifyEqual(t,rx.rise-first,10);
verifyEqual(t,rx.symbols,sent);
verifyEqual(t,rx.mismatch(1),16);
verifyTrue(t,isnan(sisyphus.decode_pwm(p(first:first+c.length-1),c)));
end

function testLosses(t)
c = sisyphus.config();
[d,h] = sisyphus.frame([7;33;64],c);
p = sisyphus.frontend(h.*conj(d),c);
rx = sisyphus.receive_pwm(p(1:end-1),c,3);
verifyEqual(t,rx.status,"truncated");
verifyEqual(t,rx.complete,2);
verifyTrue(t,isnan(rx.symbols(3)));
rx = sisyphus.receive_pwm([false(3*c.length,1);true(2*c.length,1)],c,2);
verifyEqual(t,rx.status,"no_sfd");
verifyTrue(t,all(isnan(rx.symbols)));
end

function testRCAndCSV(t)
c = sisyphus.config();
c.rcHz = 20e3;
c.threshold = 0.6;
sent = [22;44;0;0;5;90];
p = sisyphus.rc_frame(sent,c);
file = [tempname '.csv'];
sisyphus.write_edges(file,p);
cleanup = onCleanup(@() delete(file));
verifyEqual(t,sisyphus.read_edges(file),p);
[rows,rx] = analyze_capture(file,c,6,sent);
verifyEqual(t,rows.symbol,sent);
verifyEqual(t,rx.ser,0);
[x,wrongRef] = analyze_capture(file,c,6,sent+1);
verifyEqual(t,x.symbol,rows.symbol);
verifyEqual(t,wrongRef.ser,1);
verifyError(t,@() analyze_capture(file,c,6,sent(1:4)),'sisyphus:Reference');
end

function testInvalidTicks(t)
file = [tempname '.csv'];
cleanup = onCleanup(@() delete(file));
bad = {["0,1";"1,0"],["12,1";"12,1"],["8,0";"3,0"],["0,1";"5,2"], ...
    ["0,1";"1,1";"5,1"],["0,0";"oops";"3,0"],["0,0";"4294967296,0"]};
for k = 1:numel(bad)
    writelines(["tick,level";bad{k}],file);
    verifyError(t,@() sisyphus.read_edges(file),'sisyphus:EdgeFormat');
end
writelines(["tick,level";"100,0";"10000101,0"],file);
verifyError(t,@() sisyphus.read_edges(file),'sisyphus:EdgeLength');
writelines(["tick,level";"123,0";"125,1";"129,1"],file);
[p,tick] = sisyphus.read_edges(file);
verifyEqual(t,tick,123);
verifyEqual(t,p,logical([0 0 1 1 1 1]'));
end

function testRCReproducible(t)
c = sisyphus.config();
c.rcHz = 20000;
s = (1:8)';
[p,y] = sisyphus.rc_frame(s,c,20,12);
[q,z] = sisyphus.rc_frame(s,c,20,12);
verifyEqual(t,p,q);
verifyEqual(t,y,z);
verifyNotEqual(t,p,sisyphus.rc_frame(s,c,-20,12));
end

function tests = test_link
tests = functiontests(localfunctions);
end

function setupOnce(t)
root = fileparts(fileparts(mfilename('fullpath')));
t.applyFixture(matlab.unittest.fixtures.PathFixture(root));
end

function testAlphabet(t)
for sf = 5:12
    c = sisyphus.config(sf,125e3,5);
    x = unique([0 1 2^(sf-1) c.n-1])';
    if sf <= 8, x = (0:c.n-1)'; end
    [d,h] = sisyphus.chirps(x,c);
    verifySize(t,d,[numel(x)*c.length 1]);
    verifyEqual(t,abs(d),ones(size(d)),'AbsTol',1e-12);
    [rx,width] = sisyphus.decode_pwm(sisyphus.frontend(h.*conj(d),c),c);
    verifyEqual(t,rx,x);
    verifyEqual(t,width,(c.n-x)*c.os);
end
end

function testFrequencyAndShift(t)
c = sisyphus.config(7,500e3,6);
[d,h] = sisyphus.chirps(31,c,800);
z = h.*conj(d);
f = angle(z(2:end).*conj(z(1:end-1)))*c.fs/(2*pi);
k = (c.n-31)*c.os;
verifyEqual(t,f,[800*ones(k,1); (800+c.bw)*ones(numel(f)-k,1)],'AbsTol',1e-5);
verifyEqual(t,sisyphus.decode_pwm(sisyphus.frontend(z,c),c),31);
end

function testFrame(t)
c = sisyphus.config();
sent = [127; 0; 0; 1; 55; 110; 127];
[d,h] = sisyphus.frame(sent,c);
p = sisyphus.frontend(h.*conj(d),c);
verifyFalse(t,any(p(10*c.length+1:12.25*c.length)));
idle = false(3*c.length,1);
p = [idle; p];
first = sisyphus.find_payload(p,c);
verifyEqual(t,first,15.25*c.length+1);
verifyEqual(t,sisyphus.decode_pwm(p(first:end),c),sent);
end

function testBadInputs(t)
c = sisyphus.config();
verifyError(t,@() sisyphus.chirps(c.n,c),'sisyphus:Symbol');
verifyError(t,@() sisyphus.chirps(12,c,c.fs),'sisyphus:Aliasing');
verifyError(t,@() sisyphus.frontend(ones(7,1),c),'sisyphus:Length');
verifyError(t,@() sisyphus.decode_pwm(true(c.length-1,1),c),'sisyphus:Length');
verifyTrue(t,isnan(sisyphus.decode_pwm(false(c.length,1),c)));
verifyError(t,@() sisyphus.find_payload([1;zeros(2*c.length-1,1);1],c),'sisyphus:NoSFD');
verifyError(t,@() sisyphus.find_payload(zeros(3*c.length,1),c),'sisyphus:NoSFD');
end

function testRC(t)
c = sisyphus.config();
[~,step] = sisyphus.frontend(ones(c.length,1),c,'rc');
verifyEqual(t,step,1-exp(-2*pi*c.rcHz*(1:c.length)'/c.fs),'AbsTol',1e-12);
[~,tone] = sisyphus.frontend(exp(2i*pi*(1:c.length)'/c.os),c,'rc');
verifyLessThan(t,tone(end),0.02);
end

function testIQ(t)
file = [tempname '.raw'];
x = [1+2i; -0.1-4i];
sisyphus.write_iq(file,x);
cleanup = onCleanup(@() delete(file));
verifyEqual(t,sisyphus.read_iq(file),double(single(x)));
fid = fopen(file,'rb','ieee-le');
v = fread(fid,Inf,'single=>single');
fclose(fid);
verifyEqual(t,v,single([1;2;-0.1;-4]));
fid = fopen(file,'ab');
fwrite(fid,1,'uint8');
fclose(fid);
verifyError(t,@() sisyphus.read_iq(file),'sisyphus:Length');
end

function testAnalogLimits(t)
[stats,detail] = sisyphus.rc_diagnostic();
verifyEqual(t,sum(stats{:,2:4},2),128*ones(5,1));
verifyGreaterThan(t,stats.erased(1),0);
verifyTrue(t,isnan(detail.estimate(128)));
verifyEqual(t,detail.estimate(49),48);
end

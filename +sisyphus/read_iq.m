function samples = read_iq(filename)
%READ_IQ Interleaved little-endian float32 I,Q.
[fid,msg] = fopen(filename,'rb','ieee-le');
assert(fid>=0,'sisyphus:Read','%s',msg);
cleanup = onCleanup(@() fclose(fid));
fseek(fid,0,'eof');
nbytes = ftell(fid);
assert(nbytes>0 && mod(nbytes,8)==0,'sisyphus:Length','Expected nonempty whole IQ pairs.');
frewind(fid);
a = fread(fid,[2 Inf],'single=>double');
assert(numel(a)*4==nbytes && all(isfinite(a(:))),'sisyphus:Read','Invalid IQ data.');
samples = complex(a(1,:),a(2,:)).';
end

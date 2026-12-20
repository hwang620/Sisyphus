function write_iq(filename, samples)
%WRITE_IQ Interleaved little-endian float32 I,Q, no header or scaling.
arguments
    filename (1,1) string
    samples (:,1) double {mustBeNonempty,mustBeFinite}
end
[fid,msg] = fopen(filename,'wb','ieee-le');
assert(fid>=0,'sisyphus:Write','%s',msg);
cleanup = onCleanup(@() fclose(fid));
count = fwrite(fid,[real(samples).'; imag(samples).'],'single');
assert(count==2*numel(samples),'sisyphus:Write','Incomplete IQ file.');
end

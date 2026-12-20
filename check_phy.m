function result = check_phy()
%CHECK_PHY Offline LoRaPHY interoperability and byte/CRC round trip.
root = fileparts(mfilename('fullpath'));
oldpath = path;
cleanup = onCleanup(@() path(oldpath));
vendor = fullfile(root,'third_party','LoRaPHY');
addpath(vendor,'-begin');
assert(strcmpi(which('LoRaPHY'),fullfile(vendor,'LoRaPHY.m')), ...
    'sisyphus:Path','A different LoRaPHY shadows the local copy.');
c = sisyphus.config();
payload = uint8((0:15)');
phy = LoRaPHY(c.cf,c.sf,c.bw,c.fs);
phy.preamble_len = 8;
phy.has_header = 1;
phy.crc = 1;
cr = (1:4)';
symbolCount = zeros(4,1);
maxError = zeros(4,1);
crcOK = false(4,1);
for k = 1:4
    phy.cr = k;
    sent = double(phy.encode(payload));
    [d,h] = sisyphus.frame(sent,c);
    reference = phy.modulate(sent);
    maxError(k) = max(abs(d-reference));
    assert(maxError(k)<1e-9,'Waveform mismatch with LoRaPHY.');
    pwm = sisyphus.frontend(h.*conj(d),c);
    first = sisyphus.find_payload(pwm,c);
    recovered = sisyphus.decode_pwm(pwm(first:end),c);
    assert(isequal(recovered,sent),'Symbol mismatch.');
    [bytes,crc] = phy.decode(recovered);
    symbolCount(k) = numel(recovered);
    crcOK(k) = isequal(bytes(end-1:end),crc) && isequal(bytes(1:end-2),payload);
    assert(crcOK(k),'Payload or CRC mismatch.');
end
result = table(cr,symbolCount,maxError,crcOK);
disp(result);
end

function [summary,packets] = coded_trials(c)
%CODED_TRIALS Keep application bytes out of clock recovery and demodulation.
root = fileparts(fileparts(mfilename('fullpath')));
oldpath = path;
cleanup = onCleanup(@() path(oldpath));
vendor = fullfile(root,'third_party','LoRaPHY');
addpath(vendor,'-begin');
assert(strcmpi(which('LoRaPHY'),fullfile(vendor,'LoRaPHY.m')), ...
    'sisyphus:Path','A different LoRaPHY shadows the local copy.');
tx = LoRaPHY(c.cf,c.sf,c.bw,c.fs);
decoder = LoRaPHY(c.cf,c.sf,c.bw,c.fs);
tx.preamble_len = 8;
tx.has_header = 1;
tx.crc = 1;
s = RandStream('mt19937ar','Seed',10101);
payload = uint8(randi(s,[0 255],16,16));
conditions = [0 Inf;0 12;20 12;0 6];
n = size(payload,2)*4*size(conditions,1);
metrics = zeros(n,10);
state = strings(n,1);
k = 0;
for cr = 1:4
    tx.cr = cr;
    for j = 1:size(payload,2)
        ref = payload(:,j);
        symbols = double(tx.encode(ref));
        for trial = conditions.'
            k = k+1;
            stream = RandStream('mt19937ar','Seed',10200+100*cr+j);
            p = sisyphus.rc_frame(symbols,c,trial(1),trial(2),stream);
            rx = sisyphus.receive_pwm(p,c,numel(symbols));
            metrics(k,1:6) = [cr j trial.' numel(symbols) sum(rx.symbols~=symbols)];
            metrics(k,10) = sum(isnan(rx.symbols(1:rx.complete)));
            if rx.status~="ok"
                state(k) = rx.status;
            elseif ~decoder.parse_header(rx.candidate(1:8)) || decoder.payload_len~=16 || ...
                    decoder.cr~=cr || decoder.crc~=1
                state(k) = "header";
            else
                [bytes,crc] = decoder.decode(rx.candidate);
                errors = bitxor(bytes(1:16),ref);
                metrics(k,7:9) = [128 sum(sum(dec2bin(errors,8)=='1')) ...
                    isequal(bytes(end-1:end),crc)];
                if ~metrics(k,9)
                    state(k) = "crc";
                elseif metrics(k,8)>0
                    state(k) = "undetected";
                else
                    state(k) = "delivered";
                end
            end
        end
    end
end
packets = array2table(metrics,'VariableNames',{'CR','packet','delay_ticks','SNR_dB', ...
    'symbols','strict_symbol_errors','decoded_bits','bit_errors','crc_pass','erasures'});
packets.status = state;
packets.policy = repmat("candidate",n,1);
strict = packets;
strict.policy(:) = "strict";
dropped = strict.erasures>0 & ~ismember(state,["no_sfd","truncated"]);
strict.status(dropped) = "erasure";
strict{dropped,7:9} = zeros(nnz(dropped),3);
summary = [aggregate(strict,conditions); aggregate(packets,conditions)];
packets = [strict;packets];
end

function summary = aggregate(packets,conditions)
rows = zeros(4*size(conditions,1),12);
k = 0;
for cr = 1:4
    for trial = conditions.'
        k = k+1;
        m = packets.CR==cr & packets.delay_ticks==trial(1) & packets.SNR_dB==trial(2);
        st = packets.status(m);
        rows(k,:) = [cr trial.' sum(m) sum(st=="no_sfd" | st=="truncated") ...
            sum(st=="erasure") sum(st=="header") sum(st=="crc") sum(st=="undetected") ...
            sum(st=="delivered") sum(packets.decoded_bits(m)) sum(packets.bit_errors(m))];
    end
end
summary = array2table(rows,'VariableNames',{'CR','delay_ticks','SNR_dB','frames', ...
    'sync_or_length','erasure','header','crc_fail','undetected','delivered', ...
    'decoded_bits','bit_errors'});
summary.decoded_BER = summary.bit_errors./summary.decoded_bits;
summary.delivery_rate = summary.delivered./summary.frames;
summary.policy = repmat(packets.policy(1),height(summary),1);
assert(all(sum(rows(:,5:10),2)==rows(:,4)),'Unaccounted packet.');
end

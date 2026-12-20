function [data, helper] = frame(symbols, c)
%FRAME Eight preamble chirps and LoRaPHY network IDs, 2.25 downchirps, payload.
assert(c.sf >= 7, 'sisyphus:FrameSF', 'LoRaPHY frame example needs SF >= 7.');
[pre, preH] = sisyphus.chirps([zeros(8,1); 24; 32], c);
[up, ~] = sisyphus.chirps(0, c);
sfd = conj([up; up; up(1:c.length/4)]);
sfdH = sfd .* exp(2i*pi*(0:numel(sfd)-1)'/c.os); % +BW (Fig. 12)
[pay, payH] = sisyphus.chirps(symbols, c);
data = [pre; sfd; pay];
helper = [preH; sfdH; payH];
end

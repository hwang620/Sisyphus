function summary = simulate_link(out)
% Independent symbol-domain experiment. Do not use as measured RF performance.
c = sisyphus.config();
sent = (0:c.n-1)';
[data,helper] = sisyphus.frame(sent,c);
sisyphus.write_iq(fullfile(out,'data.raw'),data);
sisyphus.write_iq(fullfile(out,'helper.raw'),helper);
% Exercise the actual serialized float32 pair, including SFD search.
d = sisyphus.read_iq(fullfile(out,'data.raw'));
h = sisyphus.read_iq(fullfile(out,'helper.raw'));
lsb = h.*conj(d);
pwm = sisyphus.frontend(lsb,c);
first = sisyphus.find_payload(pwm,c);
[received,width] = sisyphus.decode_pwm(pwm(first:end),c);
assert(isequal(sent,received),'Ideal baseband round trip failed.');
tsh_us = (c.n-sent)*1e6/c.bw;
measured_us = width*1e6/c.fs;
helper_delta_Hz = sent*c.bw/c.n; % relative to the base chirp at the same carrier
writetable(table(sent,tsh_us,measured_us,received,helper_delta_Hz),fullfile(out,'symbols.csv'));
summary = table(c.sf,c.bw,c.fs,c.length,first,numel(sent),sum(sent~=received), ...
    'VariableNames',{'SF','BW_Hz','sample_rate_Hz','samples_per_symbol', ...
    'first_payload_sample','symbol_count','errors'});
writetable(summary,fullfile(out,'frame.csv'));
writetable(struct2table(c),fullfile(out,'config.csv'));
plot_link(c,out);
[rcStats,rcDetail] = sisyphus.rc_diagnostic();
writetable(rcStats,fullfile(out,'rc_summary.csv'));
writetable(rcDetail,fullfile(out,'rc_symbols.csv'));
sweep = timing_sweep(c);
writetable(sweep,fullfile(out,'timing_ser.csv'));
end

function sweep = timing_sweep(c)
% Continuous multi-symbol stream. Positive offset delays helper alone.
% First symbol is a guard. The data clock stays aligned in this experiment.
stream = RandStream('mt19937ar','Seed',42);
sent = randi(stream,[0 c.n-1],64*16+1,1);
[d,h] = sisyphus.chirps(sent,c);
target_pct = (0:0.5:3)';
delay_samples = round(c.length*target_pct/100);
actual_pct = 100*delay_samples/c.length;
snr = [Inf 12 6];
ser = zeros(numel(delay_samples),numel(snr));
fit = ser;
% Same independent complex noise traces at each delay for paired comparisons.
noise = @() complex(randn(stream,size(d)),randn(stream,size(d)))/sqrt(2);
nd = noise(); nh = noise();
idx = (c.length+1:numel(d))';
for j = 1:numel(snr)
    scale = 10^(-snr(j)/20);
    noisyD = d(idx)+scale*nd(idx);
    for k = 1:numel(delay_samples)
        noisyH = h(idx-delay_samples(k))+scale*nh(idx);
        p = sisyphus.frontend(noisyH.*conj(noisyD),c);
        rx = sisyphus.decode_pwm(p,c);
        ser(k,j) = mean(rx~=sent(2:end)); % NaN erasures count as errors
        fit(k,j) = mean(sisyphus.fit_pwm(p,c)~=sent(2:end));
    end
end
assert(ser(1,1)==0);
sweep = table(target_pct,delay_samples,actual_pct,ser(:,1),ser(:,2),ser(:,3), ...
    'VariableNames',{'target_pct','delay_samples','actual_pct','SER_clean','SER_12dB','SER_6dB'});
sweep.fit_clean = fit(:,1);
sweep.fit_12dB = fit(:,2);
sweep.fit_6dB = fit(:,3);
end

function plot_link(c,out)
example = 48;
[d,h] = sisyphus.chirps(example,c);
z = h.*conj(d);
[pwm,chip] = sisyphus.frontend(z,c);
[rcPwm,rc] = sisyphus.frontend(z,c,'rc');
t = (0:c.length-1)'*1e6/c.fs;
inst = @(a) angle(a(2:end).*conj(a(1:end-1)))*c.fs/(2*pi*1e3);
tsh = (c.n-example)*1e6/c.bw;
writetable(table(t,real(z),imag(z),chip,pwm,rc,rcPwm,'VariableNames', ...
    {'time_us','lsb_I','lsb_Q','chip_envelope','chip_pwm','rc_envelope','rc_pwm'}), ...
    fullfile(out,'symbol48.csv'));
f = figure('Visible','off','Color','w','Position',[50 50 900 675]);
cleanup = onCleanup(@() close(f));
colors = [26 61 98; 12 136 135; 204 90 49]/255;
tl = tiledlayout(f,3,1,'TileSpacing','compact','Padding','compact');
title(tl,'Sisyphus   /   SF 7     125 kHz     symbol 48','FontSize',16);
a = nexttile;
curves = plot(a,t(1:end-1),[inst(d) inst(h)],'LineWidth',2);
curves(1).Color = colors(1,:);
curves(2).Color = colors(2,:);
curves(2).LineStyle = '--';
ylabel(a,'Frequency (kHz)');
legend(a,{'Data','Helper'},'Location','northwest','NumColumns',2);
ylim(a,[-80 135]);
b = nexttile;
plot(b,t(1:end-1),inst(z),'Color',colors(1,:),'LineWidth',2);
ylabel(b,'Difference (kHz)');
ylim(b,[-15 150]); yticks(b,[0 125]);
text(b,20,65,'DC before wrap','Color',colors(1,:));
text(b,700,65,'One BW after wrap','Color',colors(1,:));
e = nexttile;
plot(e,t,[chip rc],'LineWidth',2);
colororder(e,colors([2 3],:));
yline(e,c.threshold,':','Comparator','LabelHorizontalAlignment','left','HandleVisibility','off');
ylabel(e,'Normalized envelope');
ylim(e,[-0.1 1.4]); yticks(e,[0 0.5 1]);
xlabel(e,'Time (\mus)');
legend(e,{'Chip average','1.3 kHz RC'},'Location','northwest','NumColumns',2);
for ax = [a b e]
    xline(ax,tsh,'--','Color',[0.44 0.49 0.53],'HandleVisibility','off');
    set(ax,'XLim',[0 c.ts*1e6],'XTick',[0 256 512 tsh 768 1024], ...
        'Box','off','YGrid','on','GridAlpha',0.18,'FontSize',11);
end
exportgraphics(f,fullfile(out,'signal_chain.png'),'Resolution',150);
end

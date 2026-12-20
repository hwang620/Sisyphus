function report = run_receiver()
%RUN_RECEIVER Calibrate on known symbols and evaluate on independent frames.
root = fileparts(mfilename('fullpath'));
out = fullfile(root,'results','receiver');
if ~isfolder(out), mkdir(out); end
base = sisyphus.config();
% Choose once, using separate calibration frames and paired noise traces.
cal = calibrate(base);
[~,selected] = min(cal.errors);
cal.selected = false(height(cal),1);
cal.selected(selected) = true;
tuned = base;
tuned.rcHz = cal.cutoff_Hz(selected);
tuned.threshold = cal.threshold(selected);
writetable(cal,fullfile(out,'calibration.csv'));

% Every condition sees the same held-out 16 frames and noise realizations.
stream = RandStream('mt19937ar','Seed',9201);
test = randi(stream,[0 base.n-1],64,16);
trials = evaluate([base tuned],test);
writetable(trials,fullfile(out,'continuous.csv'));
sent = test(:,1);
pwm = sisyphus.rc_frame(sent,tuned);
capture = fullfile(out,'example_edges.csv');
sisyphus.write_edges(capture,pwm);
[rows,rx] = analyze_capture(capture,tuned,numel(sent),sent);
assert(rx.status=="ok",'Example capture did not lock.');
writetable(rows,fullfile(out,'example_decoded.csv'));
report = struct('config',tuned,'calibration',cal,'continuous',trials,'example',rx);
if ~isempty(ver('comm')) && license('test','Communication_Toolbox')
    [report.coded,packets] = coded_trials(tuned);
    writetable(report.coded,fullfile(out,'coded_summary.csv'));
    writetable(packets,fullfile(out,'coded_packets.csv'));
else
    fprintf('Communications Toolbox unavailable. Skipped coded packet trials.\n');
end
plot_receiver(cal,trials,out);
fprintf('Held-out RC trial: %.1f kHz, threshold %.2f, 16 x 64 symbols per condition.\n', ...
    tuned.rcHz/1e3,tuned.threshold);
disp(trials);
end

function cal = calibrate(c)
s = RandStream('mt19937ar','Seed',7101);
% Two permutations, four packets total. Every symbol occurs exactly twice.
training = reshape([randperm(s,c.n),randperm(s,c.n)]-1,64,[]);
[f,level] = meshgrid([1300 5000 10000 20000 40000],[0.5 0.4 0.6]);
cutoff_Hz = f(:);
threshold = level(:);
errors = zeros(numel(f),1);
lost = errors;
for k = 1:numel(f)
    c.rcHz = f(k);
    c.threshold = level(k);
    for j = 1:size(training,2)
        noise = RandStream('mt19937ar','Seed',7200+j);
        delay = 5*mod(j,2);
        p = sisyphus.rc_frame(training(:,j),c,delay,12,noise);
        rx = sisyphus.receive_pwm(p,c,64);
        errors(k) = errors(k)+sum(rx.symbols~=training(:,j));
        lost(k) = lost(k)+(rx.status~="ok");
    end
end
cal = table(cutoff_Hz,threshold,errors,lost,errors/numel(training), ...
    'VariableNames',{'cutoff_Hz','threshold','errors','incomplete_frames','SER'});
end

function trials = evaluate(configs,test)
conditions = [0 Inf;0 12;5 12;20 12;-20 12;0 6];
records = zeros(numel(configs)*size(conditions,1),12);
k = 0;
for profile = 1:numel(configs)
    c = configs(profile);
    for pair = conditions.'
        k = k+1;
        delay = pair(1);
        snr = pair(2);
        missed = 0; truncated = 0; missing = 0; erased = 0; wrong = 0;
        for j = 1:size(test,2)
            noise = RandStream('mt19937ar','Seed',9300+j);
            p = sisyphus.rc_frame(test(:,j),c,delay,snr,noise);
            rx = sisyphus.receive_pwm(p,c,size(test,1));
            missed = missed+(rx.status=="no_sfd");
            truncated = truncated+(rx.status=="truncated");
            missing = missing+size(test,1)-rx.complete;
            erased = erased+sum(isnan(rx.symbols(1:rx.complete)));
            wrong = wrong+sum(isfinite(rx.symbols) & rx.symbols~=test(:,j));
        end
        records(k,:) = [c.rcHz c.threshold delay 100*delay/c.length snr ...
            size(test,2) missed truncated missing erased wrong numel(test)];
    end
end
trials = array2table(records,'VariableNames',{'cutoff_Hz','threshold','delay_ticks', ...
    'delay_pct','SNR_dB','frames','no_sfd','truncated','missing','erased','wrong','symbols'});
trials.SER = (trials.missing+trials.erased+trials.wrong)./trials.symbols;
end

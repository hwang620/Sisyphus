function plot_receiver(cal,trials,out)
%PLOT_RECEIVER Keep calibration errors separate from held-out performance.
f = figure('Visible','off','Color','white','Position',[50 50 1080 450]);
cleanup = onCleanup(@() close(f));
tl = tiledlayout(f,1,2,'TileSpacing','compact','Padding','compact');
navy = [26 61 98]/255; green = [12 136 135]/255; rust = [204 90 49]/255;
a = nexttile(tl);
levels = unique(cal.threshold);
for i = 1:numel(levels)
    group = cal.threshold==levels(i);
    plot(a,1:sum(group),100*cal.SER(group),'-o','LineWidth',1.8,'MarkerSize',6);
    hold(a,'on');
end
colororder(a,[navy;rust;green]);
xticks(a,1:5); xticklabels(a,string(unique(cal.cutoff_Hz)/1000));
xlim(a,[0.8 5.2]); ylim(a,[-3 103]); yticks(a,0:20:100);
title(a,'Calibration   /   256 symbols','Color',navy);
xlabel(a,'First-order RC cutoff (kHz)'); ylabel(a,'Symbol errors (%)');
legend(a,"Threshold "+string(levels),'Location','southoutside','NumColumns',3,'FontSize',9);
b = nexttile(tl);
g = bar(b,100*reshape(trials.SER,[],2),'EdgeColor','none');
g(1).FaceColor = navy; g(2).FaceColor = green;
xticks(b,1:6); xticklabels(b,{'Clean','12 / 0','12 / +5','12 / +20','12 / -20','6 / 0'});
title(b,'Independent frames   /   1024 symbols per condition','Color',navy);
xlabel(b,'SNR (dB) / helper delay (ticks)'); ylabel(b,'Symbol errors (%)');
ylim(b,[0 108]); yticks(b,0:20:100);
text(b,g(2).XEndPoints,g(2).YEndPoints+3,compose('%.2f',g(2).YEndPoints), ...
    'HorizontalAlignment','center','FontSize',9,'Color',green,'FontWeight','bold');
legend(b,{'Initial RC',sprintf('Selected RC (%.0f kHz, %.1f)', ...
    cal.cutoff_Hz(cal.selected)/1e3,cal.threshold(cal.selected))}, ...
    'Location','southoutside','NumColumns',2,'FontSize',9);
set([a b],'Box','off','YGrid','on','GridAlpha',0.16,'FontSize',10);
exportgraphics(f,fullfile(out,'receiver.png'),'Resolution',150);
end

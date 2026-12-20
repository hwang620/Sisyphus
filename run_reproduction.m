function summary = run_reproduction(section)
%RUN_REPRODUCTION Recreate simulation plots, relative to this file.
arguments
    section (1,1) string {mustBeMember(section,["all","simulation","receiver"])} = "all"
end
root = fileparts(mfilename('fullpath'));
out = fullfile(root,'results');
summary = struct();
if any(section == ["all","receiver"])
    summary.receiver = run_receiver();
end
if any(section == ["all","simulation"])
    folder = fullfile(out,'simulation');
    if ~isfolder(folder), mkdir(folder); end
    summary.simulation = simulate_link(folder);
    disp(summary.simulation);
    if ~isempty(ver('comm')) && license('test','Communication_Toolbox')
        summary.phy = check_phy();
        writetable(summary.phy,fullfile(folder,'loraphy.csv'));
    else
        fprintf('Communications Toolbox unavailable. Skipped optional LoRaPHY test.\n');
    end
end
fprintf('Outputs: %s\n',out);
end

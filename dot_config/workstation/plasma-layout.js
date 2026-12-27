// Apply with org.kde.PlasmaShell.evaluateScript after backing up the Plasma
// applet and view configuration. Workstation owns only the two marked panels.
(function () {
    var allPanels = panels();
    var top = null;
    var dock = null;
    var stock = null;
    var stockTypes = [
        'org.kde.plasma.kickoff', 'org.kde.plasma.pager',
        'org.kde.plasma.icontasks', 'org.kde.plasma.marginsseparator',
        'org.kde.plasma.systemtray', 'org.kde.plasma.digitalclock',
        'org.kde.plasma.showdesktop', 'org.kde.plasma.kimpanel'
    ];
    function role(panel) {
        panel.currentConfigGroup = ['Workstation'];
        return panel.readConfig('Role', '');
    }
    function mark(panel, value) {
        panel.currentConfigGroup = ['Workstation'];
        panel.writeConfig('Role', value);
        panel.currentConfigGroup = [];
    }
    function has(panel, type) {
        var widgets = panel.widgets();
        for (var i = 0; i < widgets.length; i++) {
            if (widgets[i].type === type) return widgets[i];
        }
        return null;
    }
    function ensure(panel, type) {
        return has(panel, type) || panel.addWidget(type);
    }
    for (var i = 0; i < allPanels.length; i++) {
        var panel = allPanels[i];
        var panelRole = role(panel);
        if (panelRole === 'top') top = panel;
        if (panelRole === 'dock') dock = panel;
        // Reuse only a recognizable stock panel. Never delete a custom panel.
        var widgets = panel.widgets();
        var recognized = widgets.length >= 7 && widgets.length <= 8;
        for (var j = 0; j < widgets.length; j++) {
            if (stockTypes.indexOf(widgets[j].type) === -1) recognized = false;
        }
        if (!panelRole && recognized && has(panel, 'org.kde.plasma.kickoff') &&
            has(panel, 'org.kde.plasma.icontasks') &&
            has(panel, 'org.kde.plasma.systemtray') &&
            has(panel, 'org.kde.plasma.digitalclock')) stock = panel;
        panel.currentConfigGroup = [];
    }
    var newDock = !dock;
    if (!dock) dock = stock || new Panel();
    if (!top) top = new Panel();
    var screen = dock.screen >= 0 ? dock.screen : 0;
    dock.screen = screen;
    top.screen = screen;
    mark(top, 'top');
    mark(dock, 'dock');

    if (newDock && stock) {
        var oldWidgets = dock.widgets();
        for (var k = 0; k < oldWidgets.length; k++) {
            if (oldWidgets[k].type !== 'org.kde.plasma.kickoff' &&
                oldWidgets[k].type !== 'org.kde.plasma.icontasks') oldWidgets[k].remove();
        }
    }
    var geometry = screenGeometry(screen);
    var topHeight = Math.max(30, Math.round(gridUnit * 1.8));
    top.location = 'top';
    top.lengthMode = 'fill';
    top.height = topHeight;
    top.alignment = 'center';
    top.minimumLength = geometry.width;
    top.maximumLength = geometry.width;
    top.hiding = 'none';
    top.floating = false;
    top.opacity = 'translucent';
    if (top.widgets().length === 0) {
        top.addWidget('org.kde.plasma.pager');
        top.addWidget('org.kde.plasma.panelspacer');
        top.addWidget('org.kde.plasma.digitalclock');
        top.addWidget('org.kde.plasma.panelspacer');
        top.addWidget('org.kde.plasma.systemtray');
    }
    var clock = ensure(top, 'org.kde.plasma.digitalclock');
    clock.currentConfigGroup = ['Appearance'];
    clock.writeConfig('showDate', false);
    clock.writeConfig('showSeconds', 'Never');
    clock.writeConfig('use24hFormat', 2);
    var pager = ensure(top, 'org.kde.plasma.pager');
    pager.currentConfigGroup = ['General'];
    pager.writeConfig('displayedText', 1);
    pager.writeConfig('showOnlyCurrentScreen', false);
    ensure(top, 'org.kde.plasma.systemtray');

    dock.location = 'bottom';
    dock.lengthMode = 'custom';
    dock.offset = 0;
    dock.height = Math.max(48, Math.round(gridUnit * 3));
    dock.alignment = 'center';
    dock.hiding = 'none';
    dock.floating = false;
    dock.opacity = 'translucent';
    ensure(dock, 'org.kde.plasma.kickoff');
    var tasks = ensure(dock, 'org.kde.plasma.icontasks');
    tasks.currentConfigGroup = ['General'];
    // Resolve actual desktop entries, so the launcher keeps each app's icon.
    var candidates = [
        'com.mitchellh.ghostty.desktop', 'chromium.desktop',
        'com.microsoft.VSCode.desktop', 'org.gnome.Nautilus.desktop',
        'webapp-chatgpt.desktop', 'webapp-gmail.desktop',
        'webapp-youtube.desktop', 'webapp-github.desktop',
        'webapp-linkedin.desktop'
    ];
    var launchers = [];
    for (var c = 0; c < candidates.length; c++) {
        if (applicationExists(candidates[c])) launchers.push('applications:' + candidates[c]);
    }
    // Configure pins on migration only; preserve later user changes on login.
    if (newDock && launchers.length) tasks.writeConfig('launchers', launchers);
    tasks.writeConfig('showOnlyCurrentScreen', false);
    tasks.writeConfig('showOnlyCurrentDesktop', false);
    tasks.writeConfig('groupingStrategy', 1);
    var dockWidth = Math.min(geometry.width - 32, Math.max(360, (launchers.length + 2) * 48));
    dock.length = dockWidth;
    dock.minimumLength = dockWidth;
    dock.maximumLength = dockWidth;
    top.currentConfigGroup = [];
    dock.currentConfigGroup = [];
    print('Workstation panels ready: top=' + top.id + ', dock=' + dock.id);
    print('WORKSTATION_LAYOUT_READY');
    return 'WORKSTATION_LAYOUT_READY';
})();

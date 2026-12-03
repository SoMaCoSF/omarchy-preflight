import QtQuick
import Quickshell.Io

// Shared state probe for somacomarchy.preflight.
//
// Runs bin/preflight-probe on an interval and parses its single
// JSON status object: this panel's identity and settings, the
// checklist manifest in force (seed or the operator's override)
// with per-item selection for the Checks tab, the last run for
// the Results tab, the persisted update check, and the State
// tab's blocks (footprint, records, verdicts). The QML never
// invents state — a field the probe could not read stays null
// and the surface says so.
//
// Path seam (UNVERIFIED in the real shell, same note as the
// fleet's other probes): the script path is derived from this
// file's own URL via Qt.resolvedUrl, standard Quickshell
// behavior.
Item {
  id: root
  visible: false

  property int intervalSec: 60

  // Parsed probe output; null until the first probe lands.
  property var status: null
  property string error: ""

  readonly property string pluginDir: {
    var url = String(Qt.resolvedUrl("."))
    return url.replace(/^file:\/\//, "")
  }
  readonly property string probePath: pluginDir + "bin/preflight-probe"

  Process {
    id: probeProcess
    running: false
    command: [root.probePath]

    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: root.apply(text)
    }
  }

  Timer {
    interval: Math.max(15, root.intervalSec) * 1000
    running: true
    repeat: true
    onTriggered: root.refresh()
  }

  Component.onCompleted: refresh()

  function refresh() {
    if (!probeProcess.running) probeProcess.running = true
  }

  function apply(output) {
    var parsed = null
    try {
      parsed = JSON.parse(String(output || ""))
    } catch (e) {
      parsed = null
    }
    if (!parsed || typeof parsed !== "object") {
      root.error = "probe returned no readable status"
      root.status = null
      return
    }
    root.status = parsed
    root.error = parsed.error || ""
  }

  // Convenience views over the raw status.
  readonly property var plugin: status && status.plugin
    ? status.plugin : ({})
  readonly property var settings: status && status.settings
    ? status.settings : null
  readonly property bool expanded: !!(settings && settings.expanded)
  readonly property string activeTab: settings && settings.activeTab
    ? String(settings.activeTab) : "checks"
  readonly property var manifestInfo: status && status.manifestInfo
    ? status.manifestInfo : null
  readonly property var checkSections: status
    && Array.isArray(status.checkSections) ? status.checkSections : []
  readonly property var lastRun: status && status.lastRun
    ? status.lastRun : null
  readonly property var update: status && status.update
    ? status.update : null
  readonly property var channel: status && status.channel
    ? status.channel : null
  readonly property var footprint: status && status.footprint
    ? status.footprint : null
  readonly property var records: status && status.records
    ? status.records : null
  readonly property var verdicts: status
    && Array.isArray(status.verdicts) ? status.verdicts : []
  readonly property var probeKinds: status
    && Array.isArray(status.probeKinds) ? status.probeKinds
    : ["which", "cmd", "file", "dir", "tcp", "python-module", "manual"]
}

// Ghost Catalog: SOM-DOC-11044 | somacomarchy.preflight | SoMaCoSF
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.Commons

// somacomarchy.preflight panel: the fleet box checker as a
// panel (founder order 2026-12-02: the preflight should be in a
// repo, as a plugin, with a checkbox selector, and a check
// manifest anyone can modify from the panel).
//
// The checklist is DATA: checks.json ships in this tree as the
// seed; the panel's Manifest tab edits the operator's override
// in this plugin's state dir through bin/preflight-manifest —
// the seed is never rewritten, and Reset deletes the override.
// No item is hardcoded in the runner (bin/preflightlib.py holds
// probe logic only), and no file is edited by hand anywhere in
// this panel: settings, selection, and manifest all move
// through the panel's own verbs (founder panel-editing law).
//
// Tabs (the plugin panel law's organizing grammar):
//   Checks    the selector — a checkbox per item, all/none per
//             section, persisted by bin/preflight-state; Run
//             executes exactly the selected set.
//   Results   the last run, item by item, with counts and the
//             run's memory-receipt state stated. Rows carrying
//             a remedy float to the top under a "Needs a
//             remedy" caption (v0.2.2; the probe payload
//             carries the order and the floated count).
//   Manifest  the manifest in force: add an item, remove an
//             item, reset to the shipped seed.
//   State     ST1–ST5 from bin/preflight-probe, plus the
//             in-panel Update button of the fleet update
//             contract (SOM-DOC-11016) against this plugin's
//             own repo — check, snapshot, install, one verdict;
//             a build ahead of the published one is never
//             overwritten.
//   Log       the active log (v0.4.5): remedy and heal acts
//             stream here line by line as they run — the
//             running act's live output at the top, the
//             panel's own run log (runs, acts, receipts)
//             behind it. The log is where an act's truth is:
//             a re-grade happens when the act's process
//             exits, never when a launcher spawns.
//   Docs      the files this tree ships, read in-panel as
//             plain text (DC1–DC4).
//
// The checker is read-only toward the box: a run installs
// nothing, starts nothing, and writes only inside this
// plugin's state dir, plus one imbuuid-mem receipt per run
// when the mem plugin is present (absence stated, never a
// failure). Grades are the skill's (SOM-DOC-11036): PASS /
// MISSING / OPTIONAL / UNKNOWN / MANUAL — plus, since
// v0.4.7, INSTALLING: this plugin's own word for a forma
// internal install in flight, graded from the probe's
// state machine; it is neither a pass nor a miss and
// carries no remedy while it runs.
//
// Remedies (v0.2.0): a remedy is prose until its manifest
// entry declares a remedyAction — an argv, a label, a risk
// class. The Results tab then shows the action's button on
// the graded-not-PASS row, and bin/preflight-remedy runs
// exactly the declared argv (the panel passes an id, never a
// command), re-grades the check, and receipts the act.
// Sensitive (install-class) buttons render distinct and the
// tap is the authorization; entries whose remedy is
// genuinely manual declare no action and show no button.
//
// Healing (v0.4.0): a platform row's healAction is not
// declared — it is computed by the runner from the row's
// graded state, and only for the Somacomarchy platform:
// fleet plugins (install / enable / update), their
// registration and update-state rows, the CLI aliases
// block and the CLI command placement. Its button calls
// bin/preflight-heal, which acts once through the fleet's
// own verbs, re-probes from the same source, and re-grades
// the row in place with a healed note and a receipt; the
// Results header carries "Heal all platform items" for
// the whole set, one attempt per row. System and toolchain
// items (the pinned Chrome, anything sudo or third-party)
// NEVER heal — they keep their tap-to-run remedy actions
// above. The one exception (v0.4.3): the Rust toolchain
// row, because rustup installs user-scope (no sudo) — its
// heal is computed the same way, through bin/preflight-rustup.
// The second extension (v0.4.4): a panel's internal installs
// are machine requirements — forma's engine and geometry
// bridge rows grade from bin/forma-probe and heal through
// forma's own install verbs; when the Rust toolchain is not
// standing the row shows its healBlocked reason (the block
// and the order) instead of a button. A conflicted enablement grade
// carries no heal button: a heal never acts on a conflict.
//
// Streamed acts + the active log (v0.4.5, founder order
// 2026-12-03 ~04:28 PT): remedies and heals run through the
// panel's own machinery — the verbs' --stream mode emits
// the act's stdout/stderr as it happens and the panel reads
// it with SplitParser into the Log tab; a receipt line lands
// there as each act completes or fails. Non-sudo remedies
// run their argv directly (the pinned Chrome's npx remedy
// first: it never needed a terminal). The sudo class keeps
// its honest route — xdg-terminal-exec for the prompt — and
// states it in the log: the spawn is shown, and completion
// is verified by the re-grade, never assumed; a spawn that
// itself fails is named in the log and on the row. A second
// press while an act runs is refused in the log, not queued.
Item {
  id: root

  property var settings: ({})

  // Host-injected by the panel Loader (shell.pluginShellFor
  // facade): summon/hide/toggle scoped to this plugin.
  property var shell: null
  property bool closingFromHost: false

  readonly property bool opened: window.visible
  property string notice: ""

  readonly property string pluginDir: {
    var url = String(Qt.resolvedUrl("."))
    return url.replace(/^file:\/\//, "")
  }
  readonly property string statePath: pluginDir + "bin/preflight-state"
  readonly property string runPath: pluginDir + "bin/preflight-run"
  readonly property string remedyPath: pluginDir + "bin/preflight-remedy"
  readonly property string healPath: pluginDir + "bin/preflight-heal"
  readonly property string manifestPath: pluginDir + "bin/preflight-manifest"
  readonly property string docsPath: pluginDir + "bin/preflight-docs"
  readonly property string updateCheckPath: pluginDir + "bin/preflight-update-check"
  readonly property string updatePath: pluginDir + "bin/preflight-update"
  readonly property string channelPath: pluginDir + "bin/preflight-channel"
  readonly property string restartPath: pluginDir + "bin/preflight-restart"

  property bool settingsLoaded: false
  property bool expanded: false
  property string activeTab: "checks"

  // Run / update / manifest operation state.
  property bool running: false
  property bool checking: false
  property bool updating: false
  property bool channelSyncing: false
  property string channelNote: ""
  property bool manifestBusy: false
  property string lastVerdict: ""
  property string manifestNote: ""

  // Remedy operation state: one run at a time; results keyed
  // by check id so each graded row shows its own before ->
  // after in place.
  property bool remedyBusy: false
  property string remedyRunningId: ""
  property var remedyResults: ({})
  property bool healBusy: false
  property string healRunningId: ""
  property var healResults: ({})
  property string healAllNote: ""

  // Active log state (v0.4.5): the Log tab's lines for
  // this session — the running act's streamed output as
  // it happens, the panel's run log behind it, and one
  // receipt line per act as it completes or fails. The
  // pending slots hold a streamed act's final result
  // object between its last line and the process exit
  // that applies it.
  property string liveActTitle: ""
  property var logLines: []
  onLogLinesChanged: {
    if (root.activeTab === "log")
      Qt.callLater(function () {
        flick.contentY = Math.max(
          0, flick.contentHeight - flick.height)
      })
  }
  property var pendingRemedy: null
  property var pendingHeal: null
  property var pendingHealAll: null

  // Docs seat state.
  property var docsList: []
  property string docName: ""
  property string docText: ""

  // Manifest add-form state.
  property string formKind: "which"
  property string formClass: "required"

  function open(payloadJson) {
    window.visible = true
    probe.refresh()
  }

  function close() {
    closingFromHost = true
    window.visible = false
    closingFromHost = false
  }

  function requestClose() {
    if (shell && typeof shell.hide === "function")
      shell.hide("somacomarchy.preflight")
    else window.visible = false
  }

  function applySettings() {
    if (settingsLoaded || !probe.settings) return
    settingsLoaded = true
    expanded = probe.expanded
    activeTab = probe.activeTab
    if (activeTab === "docs" && docsList.length === 0) loadDocsList()
  }

  function saveSetting(key, value) {
    stateProcess.command = [statePath, "set", key, String(value)]
    stateProcess.running = true
  }

  function setTab(name) {
    if (root.activeTab === name) return
    root.activeTab = name
    root.saveSetting("activeTab", name)
    if (name === "docs" && root.docsList.length === 0) loadDocsList()
  }

  // ---- selection ------------------------------------------------

  function selectedIds() {
    // The effective selection as a set of ids, from the probe's
    // per-item flags (null selection in state = all selected,
    // which the probe already expands into the flags).
    var ids = []
    for (var s = 0; s < probe.checkSections.length; s++) {
      var items = probe.checkSections[s].items || []
      for (var i = 0; i < items.length; i++)
        if (items[i].selected) ids.push(items[i].id)
    }
    return ids
  }

  function allIds() {
    var ids = []
    for (var s = 0; s < probe.checkSections.length; s++) {
      var items = probe.checkSections[s].items || []
      for (var i = 0; i < items.length; i++) ids.push(items[i].id)
    }
    return ids
  }

  function saveSelection(ids) {
    var all = allIds()
    if (ids.length === all.length)
      saveSetting("selectedChecks", "all")
    else
      saveSetting("selectedChecks", JSON.stringify(ids))
  }

  function toggleItem(id, on) {
    var ids = selectedIds()
    var next = []
    for (var i = 0; i < ids.length; i++)
      if (ids[i] !== id) next.push(ids[i])
    if (on) next.push(id)
    saveSelection(next)
  }

  function setSection(section, on) {
    var ids = selectedIds()
    var inSection = {}
    var items = section.items || []
    for (var i = 0; i < items.length; i++) inSection[items[i].id] = true
    var next = []
    for (var j = 0; j < ids.length; j++)
      if (!inSection[ids[j]]) next.push(ids[j])
    if (on)
      for (var k = 0; k < items.length; k++) next.push(items[k].id)
    saveSelection(next)
  }

  // ---- operations -------------------------------------------------

  function runChecks() {
    if (running) return
    running = true
    root.lastVerdict = ""
    runProcess.running = true
  }

  // ---- the active log (v0.4.5) ---------------------------

  function logAppend(line) {
    var next = root.logLines.slice()
    next.push(String(line))
    if (next.length > 800)
      next = next.slice(next.length - 800)
    root.logLines = next
  }

  function busyActName() {
    if (root.remedyBusy) return "remedy " + root.remedyRunningId
    if (root.healBusy)
      return root.healRunningId === "__all__"
        ? "heal all platform items"
        : "heal " + root.healRunningId
    if (root.running) return "the check run"
    return ""
  }

  function rowById(id) {
    var items = (probe.lastRun && probe.lastRun.items)
      || []
    for (var i = 0; i < items.length; i++)
      if (String(items[i].id) === String(id)) return items[i]
    return null
  }

  function logActStart(kind, id, label) {
    root.liveActTitle = (kind === "remedy" ? "remedy " : "heal ")
      + id + (label ? " · " + label : "")
    root.logAppend("— " + root.liveActTitle + " —")
    root.setTab("log")
  }

  function remedyReceiptLine(r) {
    if (!r) return ""
    if (r.error)
      return "receipt · remedy " + String(r.id || "")
        + " refused — " + String(r.error)
    return "receipt · remedy " + String(r.id || "") + " — "
      + String(r.before || "?") + " -> "
      + String(r.after || "?")
      + " · action exit "
      + (r.actionExit === null || r.actionExit === undefined
         ? "none" : String(r.actionExit))
      + " · memory receipt: "
      + (String(r.memReceipt || "").indexOf("written") === 0
         ? "written" : "absent")
  }

  function healReceiptLine(r) {
    if (!r) return ""
    if (r.error)
      return "receipt · heal " + String(r.id || "")
        + " refused — " + String(r.error)
    if (r.skipped)
      return "receipt · heal " + String(r.id || "")
        + " skipped — " + String(r.skipped)
    return "receipt · heal " + String(r.id || "") + " — "
      + String(r.before || "?") + " -> "
      + String(r.after || "?")
      + " · action exit "
      + (r.actionExit === null || r.actionExit === undefined
         ? "none" : String(r.actionExit))
      + " · memory receipt: "
      + (String(r.memReceipt || "").indexOf("written") === 0
         ? "written" : "absent")
  }

  function applyHealResult(r) {
    if (!r || !(r.id || r.error)) return
    var next = {}
    for (var k in root.healResults) next[k] = root.healResults[k]
    next[r.id || ""] = r
    root.healResults = next
    root.logAppend(root.healReceiptLine(r))
  }

  // One streamed line from a remedy / heal / heal-all
  // process: a stream event goes to the log as it
  // arrives; the act's final result object is stashed
  // and applied when the process exits (the re-grade
  // moment), never earlier.
  function onActLine(kind, line) {
    var parsed = null
    try { parsed = JSON.parse(String(line)) } catch (e) {}
    if (parsed && parsed.streamEvent) {
      if (parsed.streamEvent === "line") {
        root.logAppend(parsed.stream === "stderr"
          ? "  err · " + String(parsed.line || "")
          : "  " + String(parsed.line || ""))
      } else if (parsed.streamEvent === "note") {
        root.logAppend(String(parsed.line || ""))
      } else if (parsed.streamEvent === "start") {
        if (parsed.route === "terminal")
          root.logAppend("route: terminal — this act opens "
            + "a terminal for the sudo prompt; its spawn is "
            + "below, its completion is the re-grade")
      } else if (parsed.streamEvent === "result") {
        root.applyHealResult(parsed.result)
      }
      return
    }
    if (parsed && (parsed.kind || parsed.error)) {
      if (kind === "remedy") root.pendingRemedy = parsed
      else if (kind === "heal") root.pendingHeal = parsed
      else if (kind === "healall") root.pendingHealAll = parsed
      return
    }
    if (String(line || "").trim() !== "")
      root.logAppend("  " + String(line))
  }

  function finishRemedy() {
    var id = root.remedyRunningId
    var parsed = root.pendingRemedy
    root.pendingRemedy = null
    root.remedyBusy = false
    root.remedyRunningId = ""
    root.liveActTitle = ""
    if (parsed && (parsed.id || parsed.error)) {
      var next = {}
      for (var k in root.remedyResults)
        next[k] = root.remedyResults[k]
      next[parsed.id || id] = parsed
      root.remedyResults = next
      root.logAppend(root.remedyReceiptLine(parsed))
    } else {
      var failed = {}
      for (var k2 in root.remedyResults)
        failed[k2] = root.remedyResults[k2]
      failed[id] = { "error": "the remedy verb returned no "
        + "readable result" }
      root.remedyResults = failed
      root.logAppend("receipt · remedy " + id
        + " — the remedy verb returned no readable result")
    }
    probe.refresh()
  }

  function finishHeal() {
    var id = root.healRunningId
    var parsed = root.pendingHeal
    root.pendingHeal = null
    root.healBusy = false
    root.healRunningId = ""
    root.liveActTitle = ""
    if (parsed && (parsed.id || parsed.error)) {
      root.applyHealResult(parsed)
    } else {
      var failed = {}
      for (var k in root.healResults)
        failed[k] = root.healResults[k]
      failed[id] = { "error": "the heal verb returned no "
        + "readable result" }
      root.healResults = failed
      root.logAppend("receipt · heal " + id
        + " — the heal verb returned no readable result")
    }
    probe.refresh()
  }

  function finishHealAll() {
    var parsed = root.pendingHealAll
    root.pendingHealAll = null
    root.healBusy = false
    root.healRunningId = ""
    root.liveActTitle = ""
    if (parsed && parsed.results) {
      root.healAllNote = "heal all: "
        + String((parsed.healed || []).length)
        + " of " + String(parsed.attempted || 0)
        + " platform item(s) healed — one attempt each, "
        + "receipts in the run's heals list"
    } else if (parsed && parsed.error) {
      root.healAllNote = "heal all refused: "
        + String(parsed.error)
    } else {
      root.healAllNote = "heal all returned no readable result"
    }
    root.logAppend("receipt · " + root.healAllNote)
    probe.refresh()
  }

  function runRemedy(id) {
    if (remedyBusy || healBusy || running) {
      root.logAppend("refused: remedy " + id
        + " pressed while " + root.busyActName()
        + " is running — not queued")
      root.setTab("log")
      return
    }
    remedyBusy = true
    remedyRunningId = id
    root.pendingRemedy = null
    var row = root.rowById(id)
    root.logActStart("remedy", id,
      row ? String((row.remedyAction || {}).label || "") : "")
    remedyProcess.command = [root.remedyPath, id, "--stream"]
    remedyProcess.running = true
  }

  function remedyResultText(id) {
    var r = root.remedyResults[id]
    if (!r) return ""
    if (r.error) return "remedy refused: " + String(r.error)
    if (r.route === "terminal"
        && r.actionExit !== null && r.actionExit !== undefined
        && r.actionExit !== 0)
      return "remedy failed: the terminal spawn itself "
        + "failed (launcher exit " + String(r.actionExit)
        + ") — nothing was installed; the Log tab carries "
        + "the failure"
    return "remedy ran: " + String(r.before || "?") + " -> "
      + String(r.after || "?")
      + (r.changed ? "" : " (grade unchanged)")
      + " · action exit "
      + (r.actionExit === null || r.actionExit === undefined
         ? "none" : String(r.actionExit))
      + " · memory receipt: "
      + (String(r.memReceipt || "").indexOf("written") === 0
         ? "written" : "absent")
  }

  function runHeal(id) {
    if (remedyBusy || healBusy || running) {
      root.logAppend("refused: heal " + id
        + " pressed while " + root.busyActName()
        + " is running — not queued")
      root.setTab("log")
      return
    }
    healBusy = true
    healRunningId = id
    root.pendingHeal = null
    var row = root.rowById(id)
    root.logActStart("heal", id,
      row ? String((row.healAction || {}).label || "") : "")
    healProcess.command = [root.healPath, id, "--stream"]
    healProcess.running = true
  }

  function runHealAll() {
    if (remedyBusy || healBusy || running) {
      root.logAppend("refused: heal all pressed while "
        + root.busyActName() + " is running — not queued")
      root.setTab("log")
      return
    }
    healBusy = true
    healRunningId = "__all__"
    root.healAllNote = ""
    root.pendingHealAll = null
    root.logActStart("heal", "all platform items", "")
    healAllProcess.running = true
  }

  function healResultText(id) {
    var r = root.healResults[id]
    if (!r) return ""
    if (r.error) return "heal refused: " + String(r.error)
    if (r.skipped) return "heal skipped: " + String(r.skipped)
    return (r.healed ? "healed: " : "heal ran: ")
      + String(r.before || "?") + " -> " + String(r.after || "?")
      + (r.changed ? "" : " (grade unchanged)")
      + " · action exit "
      + (r.actionExit === null || r.actionExit === undefined
         ? "none" : String(r.actionExit))
      + " · memory receipt: "
      + (String(r.memReceipt || "").indexOf("written") === 0
         ? "written" : "absent")
  }

  function checkUpdate() {
    if (checking || updating) return
    checking = true
    updateCheckProcess.running = true
  }

  function applyUpdate() {
    if (updating || checking) return
    updating = true
    root.lastVerdict = ""
    updateProcess.running = true
  }

  function syncChannel() {
    if (channelSyncing) return
    channelSyncing = true
    root.channelNote = ""
    channelProcess.running = true
  }

  function channelStateText() {
    var c = probe.channel
    if (!c) return "channel unread — the probe has not carried it yet"
    if (!c.present)
      return "absent — " + (c.reason || "no channel.md in this tree")
    var line = "channel: " + String(c.state || "unknown")
    if (c.lastWitnessId)
      line += " · last instruction " + String(c.lastWitnessId)
        + (c.unanswered && c.unanswered.length
           ? " (unanswered)" : " (answered)")
    if (c.unpushedResponse)
      line += " · a TESSERA reply is written locally, not yet pushed"
    var s = c.lastSync
    if (s && s.push)
      line += " · last sync push: " + String(s.push.grade || "?")
        + (s.push.reason ? " — " + String(s.push.reason) : "")
    return line
  }

  function restartShell() {
    restartProcess.running = true
  }

  function manifestAdd() {
    if (manifestBusy) return
    if (!addLabel.text || !addTarget.text) {
      root.manifestNote = "an item needs a label and a target"
      return
    }
    manifestBusy = true
    root.manifestNote = ""
    manifestProcess.command = [manifestPath, "add",
      "--label", addLabel.text,
      "--section", addSection.text || "Operator checks",
      "--kind", root.formKind,
      "--target", addTarget.text,
      "--grade-class", root.formClass,
      "--remedy", addRemedy.text || "",
      "--source", addSource.text || ""]
    manifestProcess.running = true
  }

  function manifestRemove(id) {
    if (manifestBusy) return
    manifestBusy = true
    root.manifestNote = ""
    manifestProcess.command = [manifestPath, "remove", "--id", id]
    manifestProcess.running = true
  }

  function manifestReset() {
    if (manifestBusy) return
    manifestBusy = true
    root.manifestNote = ""
    manifestProcess.command = [manifestPath, "reset"]
    manifestProcess.running = true
  }

  function loadDocsList() {
    docsListProcess.running = true
  }

  function readDoc(name) {
    root.docName = name
    root.docText = "reading…"
    docsReadProcess.command = [docsPath, "read", name]
    docsReadProcess.running = true
  }

  function gradeColor(grade) {
    if (grade === "PASS") return "#7fb069"
    if (grade === "MISSING") return "#c0392b"
    if (grade === "FAIL") return "#e67e22"
    if (grade === "UNKNOWN") return "#C9A227"
    if (grade === "INSTALLING") return "#C9A227"
    if (grade === "CLIENT-ONLY") return "#5dade2"
    return Qt.darker(Color.foreground, 1.4)
  }

  function countsText(run) {
    if (!run || !run.counts) return ""
    var parts = []
    var order = ["PASS", "MISSING", "FAIL", "OPTIONAL", "UNKNOWN", "INSTALLING", "CLIENT-ONLY", "MANUAL"]
    for (var i = 0; i < order.length; i++)
      if (run.counts[order[i]]) parts.push(order[i] + " " + run.counts[order[i]])
    return parts.join(" · ")
  }

  function updateStateText() {
    var u = probe.update
    if (!u || !u.plugin) return "no check has run yet — Check grades this plugin against its repo"
    var p = u.plugin
    var note = p.reason ? " · note: " + p.reason : ""
    if (p.state === "current")
      return "current — installed " + (p.current || "?") + " is the published build" + note
    if (p.state === "available")
      return "update available — installed " + (p.current || "?")
        + ", published " + (p.latest || "?") + note
    if (p.state === "ahead")
      return "ahead — installed " + (p.current || "?")
        + " is newer than the published " + (p.latest || "?")
        + "; an update is never offered for a build ahead" + note
    return "unknown — " + (p.reason || "the update state could not be graded")
  }

  Probe {
    id: probe
    intervalSec: 60
    onStatusChanged: root.applySettings()
  }

  Process {
    id: stateProcess
    running: false
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: probe.refresh()
    }
  }

  Process {
    id: runProcess
    running: false
    command: [root.runPath, "--json"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.running = false
        var ok = false
        try {
          var parsed = JSON.parse(String(text || ""))
          ok = parsed && !parsed.error
          root.lastVerdict = ok
            ? String(parsed.verdict || "")
            : String((parsed && parsed.error) || "the run returned no readable result")
        } catch (e) {
          root.lastVerdict = "the run returned no readable result"
        }
        root.logAppend("run · " + root.lastVerdict)
        probe.refresh()
        if (ok) root.setTab("results")
      }
    }
  }

  // Remedy and heal acts stream (v0.4.5): SplitParser
  // hands each line to the log as it arrives; the result
  // object the verb prints last is applied on process
  // exit — the re-grade moment — by the finishers above.
  Process {
    id: remedyProcess
    running: false
    stdout: SplitParser {
      onRead: function (line) { root.onActLine("remedy", line) }
    }
    onRunningChanged: {
      if (!running && root.remedyBusy) root.finishRemedy()
    }
  }

  Process {
    id: healProcess
    running: false
    stdout: SplitParser {
      onRead: function (line) { root.onActLine("heal", line) }
    }
    onRunningChanged: {
      if (!running && root.healBusy
          && root.healRunningId !== "__all__")
        root.finishHeal()
    }
  }

  Process {
    id: healAllProcess
    running: false
    command: [root.healPath, "--all-platform", "--stream"]
    stdout: SplitParser {
      onRead: function (line) { root.onActLine("healall", line) }
    }
    onRunningChanged: {
      if (!running && root.healBusy
          && root.healRunningId === "__all__")
        root.finishHealAll()
    }
  }

  Process {
    id: updateCheckProcess
    running: false
    command: [root.updateCheckPath]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.checking = false
        probe.refresh()
      }
    }
  }

  Process {
    id: updateProcess
    running: false
    command: [root.updatePath]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.updating = false
        var lines = String(text || "").split("\n")
        var verdict = ""
        for (var i = lines.length - 1; i >= 0; i--) {
          if (lines[i].indexOf("verdict:") === 0) {
            verdict = lines[i].substring("verdict:".length).trim()
            break
          }
        }
        root.lastVerdict = verdict !== "" ? verdict
          : "the update ended without a verdict — see the plugin state log"
        root.logAppend("update · " + root.lastVerdict)
        probe.refresh()
      }
    }
  }

  Process {
    id: channelProcess
    running: false
    command: [root.channelPath, "sync"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.channelSyncing = false
        try {
          var parsed = JSON.parse(String(text || ""))
          var push = (parsed.push || {}).grade || "?"
          root.channelNote = "channel sync — state "
            + String(parsed.state || "unknown")
            + " · push " + String(push)
            + ((parsed.pull && parsed.pull.landed
                && parsed.pull.landed.length)
               ? " · landed "
                 + parsed.pull.landed.join(", ")
               : "")
            + (push === "PUSH-BLOCKED"
               ? " · " + String((parsed.push || {}).reason || "")
               : "")
        } catch (e) {
          root.channelNote = "channel sync returned no readable result"
        }
        probe.refresh()
      }
    }
  }

  Process {
    id: manifestProcess
    running: false
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        root.manifestBusy = false
        try {
          var parsed = JSON.parse(String(text || ""))
          if (parsed && parsed.error)
            root.manifestNote = String(parsed.error)
          else if (parsed && parsed.added)
            root.manifestNote = "added " + parsed.added.id
              + " — the override in the state dir now serves the checklist"
          else if (parsed && parsed.removed)
            root.manifestNote = "removed " + parsed.removed
          else if (parsed && parsed.reset !== undefined)
            root.manifestNote = parsed.reset
              ? "override deleted — the shipped seed serves again"
              : "no override existed — the shipped seed already serves"
        } catch (e) {
          root.manifestNote = "the manifest verb returned no readable result"
        }
        probe.refresh()
      }
    }
  }

  Process {
    id: restartProcess
    running: false
    command: [root.restartPath]
    stdout: StdioCollector { waitForEnd: true }
  }

  Process {
    id: docsListProcess
    running: false
    command: [root.docsPath, "list"]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: {
        try {
          var parsed = JSON.parse(String(text || ""))
          root.docsList = (parsed && parsed.docs) || []
        } catch (e) {
          root.docsList = []
        }
      }
    }
  }

  Process {
    id: docsReadProcess
    running: false
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: root.docText = String(text || "")
    }
  }

  FloatingWindow {
    id: window
    title: "Preflight"
    color: Color.popups.background
    implicitWidth: Math.min(root.expanded ? 940 : 700,
      Screen.width > 0 ? Screen.width - 40 : 700)
    implicitHeight: Math.min(root.expanded ? 980 : 760,
      Screen.height > 0 ? Screen.height - 60 : 760)
    visible: false

    onVisibleChanged: {
      if (!visible && !root.closingFromHost) root.requestClose()
    }

    Rectangle {
      anchors.fill: parent
      color: Color.popups.background
      radius: Style.cornerRadius
      focus: true
      Keys.onEscapePressed: root.requestClose()

      Flickable {
        id: flick
        anchors.fill: parent
        anchors.margins: Style.space(16)
        contentWidth: width
        contentHeight: panelCol.implicitHeight
        clip: true
        interactive: contentHeight > height
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

        ColumnLayout {
          id: panelCol
          width: flick.width
          spacing: Style.space(10)

          // ---- header chrome (stays above the tab bar) ----
          RowLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)

            Canvas {
              id: hexMark
              width: 22
              height: 22
              property bool live: probe.lastRun
                && !(probe.lastRun.counts && probe.lastRun.counts.MISSING)
              onLiveChanged: requestPaint()
              onPaint: {
                var ctx = getContext("2d")
                ctx.reset()
                var w = width, h = height, cx = w / 2, cy = h / 2
                var r = Math.min(w, h) / 2 - 1
                ctx.beginPath()
                for (var i = 0; i < 6; i++) {
                  var a = Math.PI / 3 * i - Math.PI / 2
                  var x = cx + r * Math.cos(a), y = cy + r * Math.sin(a)
                  if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y)
                }
                ctx.closePath()
                ctx.fillStyle = live ? "#C9A227"
                  : Qt.darker(Color.foreground, 1.8)
                ctx.fill()
              }
            }

            Text {
              text: "Preflight"
              color: Color.foreground
              font.pixelSize: Style.font.title || Style.font.body
              font.bold: true
            }

            Text {
              Layout.fillWidth: true
              text: probe.manifestInfo
                ? (probe.manifestInfo.items + " checks · manifest: "
                   + probe.manifestInfo.source
                   + (probe.lastRun
                      ? " · last run: " + root.countsText(probe.lastRun)
                      : " · no run yet"))
                : "checking…"
              color: Qt.darker(Color.foreground, 1.5)
              font.pixelSize: Style.font.caption
            }

            Button {
              text: root.expanded ? "Shrink" : "Expand"
              onClicked: {
                root.expanded = !root.expanded
                root.saveSetting("expanded", root.expanded)
              }
            }
          }

          Text {
            Layout.fillWidth: true
            text: "The fleet box checker. The checklist is data: pick what runs "
              + "on the Checks tab, edit what the checker checks on the Manifest "
              + "tab. A run installs and starts nothing; where a miss declares "
              + "a remedy action, its button on the Results tab runs exactly "
              + "what the checklist declares. Platform rows can also heal: "
              + "their Heal button (and Heal all platform items) acts through "
              + "the fleet's own verbs and re-grades the row in place. System "
              + "and toolchain items never heal — remedies only — except the "
              + "Rust toolchain: rustup is user-scope, so its row heals too. "
              + "Remedy and heal acts stream to the Log tab as they run, and "
              + "a row re-grades when the act's process exits."
            color: Qt.darker(Color.foreground, 1.4)
            font.pixelSize: Style.font.caption
            wrapMode: Text.Wrap
          }

          // ---- tab bar ----
          RowLayout {
            Layout.fillWidth: true
            spacing: Style.space(4)

            Button {
              text: "Checks"
              font.bold: root.activeTab === "checks"
              onClicked: root.setTab("checks")
            }
            Button {
              text: "Results"
              font.bold: root.activeTab === "results"
              onClicked: root.setTab("results")
            }
            Button {
              text: "Manifest"
              font.bold: root.activeTab === "manifest"
              onClicked: root.setTab("manifest")
            }
            Button {
              text: "State"
              font.bold: root.activeTab === "state"
              onClicked: root.setTab("state")
            }
            Button {
              text: "Log"
              font.bold: root.activeTab === "log"
              onClicked: root.setTab("log")
            }
            Button {
              text: "Docs"
              font.bold: root.activeTab === "docs"
              onClicked: root.setTab("docs")
            }

            Item { Layout.fillWidth: true }

            Button {
              text: root.running ? "Running…" : "Run checks"
              enabled: !root.running
              onClicked: root.runChecks()
            }
          }

          // ================= Checks tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "checks"

            Text {
              Layout.fillWidth: true
              visible: !!root.lastVerdict
              text: root.lastVerdict
              color: Qt.darker(Color.foreground, 1.3)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }

            Repeater {
              model: probe.checkSections

              delegate: GroupBox {
                Layout.fillWidth: true
                title: String(modelData.title || modelData.id || "")

                ColumnLayout {
                  anchors.fill: parent
                  spacing: Style.space(2)

                  RowLayout {
                    Layout.fillWidth: true
                    spacing: Style.space(6)

                    Text {
                      Layout.fillWidth: true
                      text: (modelData.items || []).length + " items"
                      color: Qt.darker(Color.foreground, 1.5)
                      font.pixelSize: Style.font.caption
                    }
                    Button {
                      text: "All"
                      onClicked: root.setSection(modelData, true)
                    }
                    Button {
                      text: "None"
                      onClicked: root.setSection(modelData, false)
                    }
                  }

                  Repeater {
                    model: modelData.items || []

                    delegate: RowLayout {
                      Layout.fillWidth: true
                      spacing: Style.space(6)

                      CheckBox {
                        checked: !!modelData.selected
                        onClicked: root.toggleItem(
                          String(modelData.id), checked)
                      }
                      Text {
                        Layout.fillWidth: true
                        text: String(modelData.label || modelData.id || "")
                        color: Color.foreground
                        font.pixelSize: Style.font.body
                        wrapMode: Text.Wrap
                      }
                      Text {
                        text: String(modelData.gradeClass || "")
                          + " · " + String(modelData.probeKind || "")
                        color: Qt.darker(Color.foreground, 1.6)
                        font.pixelSize: Style.font.caption
                      }
                    }
                  }
                }
              }
            }

            Text {
              Layout.fillWidth: true
              text: "Run executes exactly the ticked set. An unticked item does "
                + "not run and cannot fail the run. The selection is this "
                + "panel's own setting, persisted by its state verb."
              color: Qt.darker(Color.foreground, 1.5)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }
          }

          // ================= Results tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "results"

            GroupBox {
              Layout.fillWidth: true
              title: "Last run"
              visible: !!probe.lastRun

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(4)

                Text {
                  Layout.fillWidth: true
                  text: probe.lastRun
                    ? String(probe.lastRun.verdict || "")
                    : ""
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: probe.lastRun
                    ? (root.countsText(probe.lastRun)
                       + " · " + String(probe.lastRun.checkedAt || "")
                       + " · manifest: "
                       + String(probe.lastRun.manifestSource || ""))
                    : ""
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: probe.lastRun
                    ? ("memory receipt: "
                       + String(probe.lastRun.memReceipt || "not stated"))
                    : ""
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            Text {
              Layout.fillWidth: true
              visible: !probe.lastRun
              text: "No run yet. Tick the checks on the Checks tab and press Run checks."
              color: Qt.darker(Color.foreground, 1.5)
              font.pixelSize: Style.font.body
              wrapMode: Text.Wrap
            }

            Text {
              Layout.fillWidth: true
              visible: !!probe.lastRun
                && (probe.lastRun.remedyFloat || 0) > 0
              text: probe.lastRun
                ? ("Needs a remedy — "
                   + String(probe.lastRun.remedyFloat || 0)
                   + " item(s)")
                : ""
              color: Color.foreground
              font.pixelSize: Style.font.body
              font.bold: true
              wrapMode: Text.Wrap
            }

            ColumnLayout {
              Layout.fillWidth: true
              spacing: Style.space(4)
              visible: !!probe.lastRun
                && (probe.lastRun.healFloat || 0) > 0

              RowLayout {
                Layout.fillWidth: true
                spacing: Style.space(6)

                Button {
                  text: root.healBusy
                      && root.healRunningId === "__all__"
                    ? "Healing all platform items…"
                    : "Heal all platform items"
                  enabled: !root.healBusy && !root.remedyBusy
                    && !root.running
                  onClicked: root.runHealAll()
                }
                Text {
                  Layout.fillWidth: true
                  text: String(probe.lastRun
                        ? (probe.lastRun.healFloat || 0) : 0)
                    + " platform item(s) can heal — one attempt "
                    + "each, every heal re-probes and receipts"
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
              Text {
                Layout.fillWidth: true
                visible: !!root.healAllNote
                text: String(root.healAllNote || "")
                color: Qt.darker(Color.foreground, 1.3)
                font.pixelSize: Style.font.caption
                wrapMode: Text.Wrap
              }
              Text {
                Layout.fillWidth: true
                text: "Healing covers the Somacomarchy platform "
                  + "only — fleet plugins, the CLI, the container "
                  + "and their records. System and toolchain items "
                  + "(cargo/rustup, the pinned Chrome, anything "
                  + "sudo or third-party) are never auto-healed; "
                  + "they keep their tap-to-run remedy actions."
                color: Qt.darker(Color.foreground, 1.5)
                font.pixelSize: Style.font.caption
                wrapMode: Text.Wrap
              }
            }

            Repeater {
              model: probe.lastRun && probe.lastRun.items
                ? probe.lastRun.items : []

              delegate: ColumnLayout {
                Layout.fillWidth: true
                spacing: Style.space(1)

                RowLayout {
                  Layout.fillWidth: true
                  spacing: Style.space(6)

                  Text {
                    text: String(modelData.grade || "")
                    color: root.gradeColor(String(modelData.grade || ""))
                    font.pixelSize: Style.font.body
                    font.bold: true
                    Layout.preferredWidth: 92
                  }
                  Text {
                    Layout.fillWidth: true
                    text: String(modelData.label || "")
                    color: Color.foreground
                    font.pixelSize: Style.font.body
                    wrapMode: Text.Wrap
                  }
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!modelData.detail
                  text: String(modelData.detail || "")
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!modelData.remedy
                  text: "remedy: " + String(modelData.remedy || "")
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                RowLayout {
                  Layout.fillWidth: true
                  spacing: Style.space(6)
                  visible: !!modelData.remedyAction
                    && String(modelData.grade || "") !== "PASS"

                  Button {
                    text: root.remedyBusy
                        && root.remedyRunningId === String(modelData.id)
                      ? "Running: "
                        + String((modelData.remedyAction || {}).label
                                 || "remedy") + "…"
                      : String((modelData.remedyAction || {}).label
                               || "Run remedy")
                    enabled: !root.remedyBusy && !root.healBusy
                      && !root.running
                    font.bold: (modelData.remedyAction || {}).risk
                      === "sensitive"
                    palette.buttonText: (modelData.remedyAction || {}).risk
                        === "sensitive"
                      ? "#c0392b" : Color.foreground
                    onClicked: root.runRemedy(String(modelData.id))
                  }
                  Text {
                    Layout.fillWidth: true
                    visible: (modelData.remedyAction || {}).risk
                      === "sensitive"
                    text: "install-class action — the tap is the authorization"
                    color: "#c0392b"
                    font.pixelSize: Style.font.caption
                    wrapMode: Text.Wrap
                  }
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!modelData.remedyAction
                    && String(modelData.grade || "") !== "PASS"
                    && !!(modelData.remedyAction || {}).note
                  text: String((modelData.remedyAction || {}).note || "")
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!root.remedyResults[String(modelData.id || "")]
                  text: root.remedyResultText(String(modelData.id || ""))
                  color: Qt.darker(Color.foreground, 1.3)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                RowLayout {
                  Layout.fillWidth: true
                  spacing: Style.space(6)
                  visible: !!modelData.healAction

                  Button {
                    text: root.healBusy
                        && root.healRunningId === String(modelData.id)
                      ? "Healing: "
                        + String((modelData.healAction || {}).label
                                 || "heal") + "…"
                      : String((modelData.healAction || {}).label
                               || "Heal")
                    enabled: !root.healBusy && !root.remedyBusy
                      && !root.running
                    font.bold: (modelData.healAction || {}).risk
                      === "sensitive"
                    palette.buttonText: (modelData.healAction || {}).risk
                        === "sensitive"
                      ? "#c0392b" : Color.foreground
                    onClicked: root.runHeal(String(modelData.id))
                  }
                  Text {
                    Layout.fillWidth: true
                    visible: (modelData.healAction || {}).risk
                      === "sensitive"
                    text: "platform heal — the tap is the authorization"
                    color: "#c0392b"
                    font.pixelSize: Style.font.caption
                    wrapMode: Text.Wrap
                  }
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!modelData.healAction
                    && !!(modelData.healAction || {}).note
                  text: String((modelData.healAction || {}).note || "")
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!modelData.healBlocked
                  text: "heal blocked — " + String(
                    (modelData.healBlocked || {}).reason || "")
                  color: Qt.darker(Color.foreground, 1.3)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!root.healResults[String(modelData.id || "")]
                  text: root.healResultText(String(modelData.id || ""))
                  color: Qt.darker(Color.foreground, 1.3)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }
          }

          // ================= Manifest tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "manifest"

            GroupBox {
              Layout.fillWidth: true
              title: "Manifest in force"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(4)

                Text {
                  Layout.fillWidth: true
                  text: probe.manifestInfo
                    ? ("source: " + probe.manifestInfo.source
                       + " · " + probe.manifestInfo.items + " items in force"
                       + " · the shipped seed carries "
                       + probe.manifestInfo.seedItems + " items")
                    : "reading…"
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: "Edits write the operator's override in this plugin's "
                    + "state dir. The shipped seed in the plugin tree is never "
                    + "rewritten; Reset deletes the override and the seed "
                    + "serves again."
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                RowLayout {
                  spacing: Style.space(6)
                  Button {
                    text: "Reset to shipped seed"
                    enabled: !root.manifestBusy
                      && probe.manifestInfo
                      && probe.manifestInfo.source === "override"
                    onClicked: root.manifestReset()
                  }
                  Text {
                    Layout.fillWidth: true
                    visible: !!root.manifestNote
                    text: root.manifestNote
                    color: Qt.darker(Color.foreground, 1.3)
                    font.pixelSize: Style.font.caption
                    wrapMode: Text.Wrap
                  }
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Add a check"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(4)

                TextField {
                  id: addLabel
                  Layout.fillWidth: true
                  placeholderText: "Label — e.g. my tool CLI"
                }
                TextField {
                  id: addTarget
                  Layout.fillWidth: true
                  placeholderText: "Target — binary name, command line, path, port, or module"
                }
                TextField {
                  id: addSection
                  Layout.fillWidth: true
                  placeholderText: "Section — an existing section id, or a new section title"
                }
                RowLayout {
                  Layout.fillWidth: true
                  spacing: Style.space(4)
                  Text {
                    text: "Probe:"
                    color: Qt.darker(Color.foreground, 1.4)
                    font.pixelSize: Style.font.caption
                  }
                  Repeater {
                    model: ["which", "cmd", "file", "dir", "tcp",
                            "python-module", "manual"]
                    delegate: Button {
                      text: modelData
                      font.bold: root.formKind === modelData
                      onClicked: root.formKind = modelData
                    }
                  }
                }
                RowLayout {
                  Layout.fillWidth: true
                  spacing: Style.space(4)
                  Text {
                    text: "Class:"
                    color: Qt.darker(Color.foreground, 1.4)
                    font.pixelSize: Style.font.caption
                  }
                  Repeater {
                    model: ["required", "optional", "manual"]
                    delegate: Button {
                      text: modelData
                      font.bold: root.formClass === modelData
                      onClicked: root.formClass = modelData
                    }
                  }
                }
                TextField {
                  id: addRemedy
                  Layout.fillWidth: true
                  placeholderText: "Remedy (optional) — what fixes a miss"
                }
                TextField {
                  id: addSource
                  Layout.fillWidth: true
                  placeholderText: "Source (optional) — the record this check comes from"
                }
                Button {
                  text: root.manifestBusy ? "Working…" : "Add check"
                  enabled: !root.manifestBusy
                  onClicked: root.manifestAdd()
                }
                Text {
                  Layout.fillWidth: true
                  text: "For a manual check the target is the instruction text "
                    + "itself; it is listed, never graded. Fleet composite "
                    + "probes (the fleet index, the serve port file, the "
                    + "aliases block) are seed vocabulary and cannot be "
                    + "added from this form."
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Items in force"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Repeater {
                  model: probe.checkSections

                  delegate: ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Style.space(1)

                    Text {
                      text: String(modelData.title || "")
                      color: Qt.darker(Color.foreground, 1.3)
                      font.pixelSize: Style.font.caption
                      font.bold: true
                    }
                    Repeater {
                      model: modelData.items || []

                      delegate: RowLayout {
                        Layout.fillWidth: true
                        spacing: Style.space(6)

                        Text {
                          Layout.fillWidth: true
                          text: String(modelData.label || "")
                            + "  ·  " + String(modelData.id || "")
                          color: Color.foreground
                          font.pixelSize: Style.font.caption
                          wrapMode: Text.Wrap
                        }
                        Button {
                          text: "Remove"
                          enabled: !root.manifestBusy
                          onClicked: root.manifestRemove(
                            String(modelData.id))
                        }
                      }
                    }
                  }
                }
              }
            }
          }

          // ================= State tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "state"

            GroupBox {
              Layout.fillWidth: true
              title: "Identity"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: (probe.plugin.id || "somacomarchy.preflight")
                    + " · version " + (probe.plugin.version || "?")
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: "repo: " + (probe.plugin.repo || "")
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Update — this plugin, from its own repo"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(4)

                Text {
                  Layout.fillWidth: true
                  text: root.updateStateText()
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                RowLayout {
                  spacing: Style.space(6)

                  Button {
                    text: root.checking ? "Checking…" : "Check"
                    enabled: !root.checking && !root.updating
                    onClicked: root.checkUpdate()
                  }
                  Button {
                    text: root.updating ? "Updating…" : "Update"
                    enabled: !root.updating && !root.checking
                      && probe.update && probe.update.plugin
                      && probe.update.plugin.state === "available"
                    onClicked: root.applyUpdate()
                  }
                  Button {
                    text: "Restart shell"
                    onClicked: root.restartShell()
                  }
                }
                Text {
                  Layout.fillWidth: true
                  visible: !!root.lastVerdict
                  text: root.lastVerdict
                  color: Qt.darker(Color.foreground, 1.3)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: "The check grades from bytes: the repo clone fetched in "
                    + "the check run is the authority; the manifest fetch is "
                    + "advisory, and a lagging fetch is noted, never a veto. "
                    + "A build ahead of the published one is a fact, never an "
                    + "update offer."
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: root.channelStateText()
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                RowLayout {
                  spacing: Style.space(6)

                  Button {
                    text: root.channelSyncing
                      ? "Syncing…" : "Sync channel"
                    enabled: !root.channelSyncing
                    onClicked: root.syncChannel()
                  }
                  Text {
                    Layout.fillWidth: true
                    visible: !!root.channelNote
                    text: root.channelNote
                    color: Qt.darker(Color.foreground, 1.3)
                    font.pixelSize: Style.font.caption
                    wrapMode: Text.Wrap
                  }
                }
                Text {
                  Layout.fillWidth: true
                  text: "The Witness channel (channel.md, in this plugin's "
                    + "repo): the Update press and this button are its only "
                    + "transport — sync pushes the box agent's replies home "
                    + "and pulls Witness's next instruction in. No daemons, "
                    + "no polling; a push the box cannot make grades "
                    + "PUSH-BLOCKED and the reply stays in the local file."
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Health — what this panel owns"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: probe.manifestInfo
                    ? ("manifest in force: " + probe.manifestInfo.source
                       + " (" + probe.manifestInfo.items + " items, "
                       + probe.manifestInfo.sections + " sections)")
                    : "manifest unread"
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: probe.lastRun
                    ? ("last run: " + String(probe.lastRun.verdict || ""))
                    : "no run yet — the checker has not graded this box from this panel"
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "State footprint"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: probe.footprint
                    ? (probe.footprint.stateDir + " · "
                       + probe.footprint.bytes + " bytes")
                    : "unread"
                  color: Color.foreground
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
                Repeater {
                  model: probe.footprint && probe.footprint.contents
                    ? probe.footprint.contents : []

                  delegate: Text {
                    Layout.fillWidth: true
                    text: String(modelData.name || "") + " — "
                      + String(modelData.bytes || 0) + " bytes"
                    color: Qt.darker(Color.foreground, 1.4)
                    font.pixelSize: Style.font.caption
                  }
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Records"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Text {
                  Layout.fillWidth: true
                  text: probe.records
                    ? (probe.records.runs + " run(s) and "
                       + (probe.records.remedies || 0)
                       + " remedy execution(s) recorded in this "
                       + "panel's state")
                    : "unread"
                  color: Color.foreground
                  font.pixelSize: Style.font.body
                  wrapMode: Text.Wrap
                }
                Text {
                  Layout.fillWidth: true
                  text: probe.records
                    ? (probe.records.memWriter
                       ? "imbuuid-mem writer found — each run receipts "
                         + "one kind panel record (surface preflight)"
                       : "imbuuid-mem not installed on this box — runs "
                         + "leave no memory record, and say so")
                    : ""
                  color: Qt.darker(Color.foreground, 1.4)
                  font.pixelSize: Style.font.caption
                  wrapMode: Text.Wrap
                }
              }
            }

            GroupBox {
              Layout.fillWidth: true
              title: "Last verdicts"

              ColumnLayout {
                anchors.fill: parent
                spacing: Style.space(2)

                Repeater {
                  model: probe.verdicts

                  delegate: Text {
                    Layout.fillWidth: true
                    text: String(modelData || "")
                    color: Qt.darker(Color.foreground, 1.3)
                    font.pixelSize: Style.font.caption
                    wrapMode: Text.Wrap
                  }
                }
                Text {
                  Layout.fillWidth: true
                  visible: probe.verdicts.length === 0
                  text: "none yet"
                  color: Qt.darker(Color.foreground, 1.5)
                  font.pixelSize: Style.font.caption
                }
              }
            }
          }

          // ================= Log tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "log"

            RowLayout {
              Layout.fillWidth: true
              spacing: Style.space(6)

              Text {
                Layout.fillWidth: true
                text: root.liveActTitle
                  ? "now running: " + root.liveActTitle
                  : "no act running"
                color: Color.foreground
                font.pixelSize: Style.font.body
                font.bold: !!root.liveActTitle
                wrapMode: Text.Wrap
              }
              Button {
                text: "Clear log"
                enabled: root.logLines.length > 0
                  && !root.liveActTitle
                onClicked: root.logLines = []
              }
            }
            Text {
              Layout.fillWidth: true
              text: "Remedy and heal acts stream their output "
                + "here as they run — the running act's live "
                + "output first, the panel's run log for the "
                + "session behind it. A row re-grades when "
                + "the act's process exits, never when a "
                + "launcher spawns; a terminal-mediated act "
                + "states its route here, and its completion "
                + "is the re-grade after the terminal work, "
                + "never an assumption. Each act leaves one "
                + "receipt line as it completes or fails."
              color: Qt.darker(Color.foreground, 1.4)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }
            Text {
              Layout.fillWidth: true
              text: root.logLines.length
                ? root.logLines.join("\n")
                : "nothing yet — run the checks, or press a "
                  + "remedy or a heal on the Results tab"
              color: Qt.darker(Color.foreground, 1.2)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }
          }

          // ================= Docs tab =================
          ColumnLayout {
            Layout.fillWidth: true
            spacing: Style.space(8)
            visible: root.activeTab === "docs"

            RowLayout {
              Layout.fillWidth: true
              spacing: Style.space(6)

              Repeater {
                model: root.docsList

                delegate: Button {
                  text: String(modelData.name || "")
                  font.bold: root.docName === String(modelData.name || "")
                  onClicked: root.readDoc(String(modelData.name || ""))
                }
              }
            }

            Text {
              Layout.fillWidth: true
              visible: !!root.docName
              text: root.docsList.length > 0
                ? docGloss(root.docName)
                : ""
              color: Qt.darker(Color.foreground, 1.4)
              font.pixelSize: Style.font.caption
              wrapMode: Text.Wrap
            }

            TextEdit {
              Layout.fillWidth: true
              Layout.preferredHeight: 520
              visible: !!root.docName
              text: root.docText
              readOnly: true
              wrapMode: TextEdit.Wrap
              color: Color.foreground
              font.pixelSize: Style.font.caption
              selectByMouse: true
            }

            Text {
              Layout.fillWidth: true
              visible: !root.docName
              text: "Pick a document. The panel reads the files this tree "
                + "ships, as plain text — no rendered markdown, stated "
                + "plainly rather than faked."
              color: Qt.darker(Color.foreground, 1.5)
              font.pixelSize: Style.font.body
              wrapMode: Text.Wrap
            }
          }
        }
      }
    }
  }

  function docGloss(name) {
    for (var i = 0; i < root.docsList.length; i++)
      if (root.docsList[i].name === name)
        return String(root.docsList[i].gloss || "")
    return ""
  }
}

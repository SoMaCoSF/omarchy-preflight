// Ghost Catalog: SOM-DOC-11056 | somacomarchy.preflight | SoMaCoSF
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell.Io
import qs.Commons

// somacomarchy.preflight as CONTAINER CONTENT (SOM-DOC-11054
// §3, SOM-DOC-11056): the component the panel container loads
// when a preflight instance is displayed. It owns no window
// and no header — the container's chrome carries those — and
// it renders this surface's standing from its own probe: the
// last run's verdict and tallies, the floated remedy rows,
// and a Run act through this panel's own verb
// (bin/preflight-run, the persisted selection — the same act
// the standalone panel's Run button performs; CT31: acts stay
// the surface's own verbs).
//
// The full five-tab machinery (Checks selector, Manifest
// editor, State, Docs) stays in the standalone panel in v1;
// this component is the contained seat: standing + run +
// the artifact door (the container renders the declared
// artifacts — runs, last run, verdicts — beneath it).
//
// Declared keys (the registration's container.keys): the
// SOM-DOC-11058 panel map, adopted verbatim in v0.2.4 —
// Ctrl+R runs the checks here (its declared context is the
// Checks tab; this contained component carries the one seat,
// so the chord is bound here directly). Escape is NOT in the
// map: it is reserved to the container (KB4) and is not this
// component's to declare.
//
// The container hands the instance context in through the
// `containerContext` property ({surface, panelId, instanceId,
// sessionUuid, pluginRoot, capabilities}) after loading.
//
// Every text element is a read-only TextEdit with
// selectByMouse (CT7). QML rendering is UNVERIFIED until the
// box, the fleet's standing grade.
Item {
  id: root

  property var containerContext: null

  readonly property string pluginDir: {
    var url = String(Qt.resolvedUrl("."))
    return url.replace(/^file:\/\//, "")
  }
  readonly property string runPath: pluginDir + "bin/preflight-run"

  property bool runBusy: false
  property string runNotice: ""

  Probe {
    id: probe
    intervalSec: 60
  }

  readonly property var lastRun: probe.lastRun
  readonly property var runItems: lastRun
    && Array.isArray(lastRun.items) ? lastRun.items : []
  readonly property var floatedItems: runItems.filter(
    function (it) {
      return it && it.grade && it.grade !== "PASS"
        && (it.remedyAction
            || String(it.remedy || "").trim() !== "")
    })

  Shortcut {
    sequence: "Ctrl+R"
    onActivated: root.runChecks()
  }

  function runChecks() {
    if (runBusy) return
    runBusy = true
    runNotice = "running the selected checks…"
    runProcess.running = true
  }

  Process {
    id: runProcess
    running: false
    command: [root.runPath]
    stdout: StdioCollector {
      waitForEnd: true
      onStreamFinished: function (text) {
        root.runBusy = false
        var out = null
        try { out = JSON.parse(String(text || "")) }
        catch (e) { out = null }
        root.runNotice = out && out.verdict
          ? "run complete — " + String(out.verdict)
          : "run complete"
        probe.refresh()
      }
    }
  }

  Flickable {
    anchors.fill: parent
    contentWidth: width
    contentHeight: col.implicitHeight
    clip: true
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

    ColumnLayout {
      id: col
      width: parent.width
      spacing: Style.space(8)

      TextEdit {
        Layout.fillWidth: true
        text: "Preflight — the box checker: what this machine "
          + "has, what it lacks, and the remedy for every miss, "
          + "graded PASS / MISSING / OPTIONAL / UNKNOWN / "
          + "INSTALLING / MANUAL. The checker is read-only "
          + "toward the box."
        readOnly: true
        selectByMouse: true
        color: Color.foreground
        font.pixelSize: Style.font.body
        wrapMode: TextEdit.Wrap
      }

      TextEdit {
        Layout.fillWidth: true
        visible: root.containerContext !== null
        text: root.containerContext
          ? "instance " + String(root.containerContext.instanceId)
            + " · session "
            + String(root.containerContext.sessionUuid)
            + " · panel " + String(root.containerContext.panelId)
          : ""
        readOnly: true
        selectByMouse: true
        color: Color.accent
        font.pixelSize: Style.font.caption
        wrapMode: TextEdit.Wrap
      }

      TextEdit {
        Layout.fillWidth: true
        text: lastRun
          ? "Last run — " + String(lastRun.verdict || "ungraded")
            + (lastRun.counts
               ? " · PASS " + String(lastRun.counts.PASS || 0)
                 + " · MISSING "
                 + String(lastRun.counts.MISSING || 0)
                 + " · OPTIONAL "
                 + String(lastRun.counts.OPTIONAL || 0)
                 + " · UNKNOWN "
                 + String(lastRun.counts.UNKNOWN || 0)
                 + " · INSTALLING "
                 + String(lastRun.counts.INSTALLING || 0)
                 + " · MANUAL "
                 + String(lastRun.counts.MANUAL || 0)
               : "")
            + (lastRun.at ? " · at " + String(lastRun.at) : "")
            + " · manifest: "
            + (probe.manifestInfo
               ? String(probe.manifestInfo.source || "?") : "?")
          : "No run recorded yet — Run executes the panel's "
            + "persisted selection."
        readOnly: true
        selectByMouse: true
        color: Color.foreground
        font.pixelSize: Style.font.body
        wrapMode: TextEdit.Wrap
      }

      RowLayout {
        spacing: Style.space(8)
        Button {
          text: root.runBusy ? "Running…" : "Run checks"
          enabled: !root.runBusy
          onClicked: root.runChecks()
        }
        TextEdit {
          Layout.fillWidth: true
          text: root.runNotice
          visible: root.runNotice !== ""
          readOnly: true
          selectByMouse: true
          color: Color.accent
          font.pixelSize: Style.font.caption
          wrapMode: TextEdit.Wrap
        }
      }

      TextEdit {
        Layout.fillWidth: true
        visible: lastRun && Number(lastRun.remedyFloat || 0) > 0
        text: lastRun
          ? "Needs a remedy — " + String(lastRun.remedyFloat)
            + " item(s) float first:"
          : ""
        readOnly: true
        selectByMouse: true
        color: Color.foreground
        font.pixelSize: Style.font.caption
        wrapMode: TextEdit.Wrap
      }

      Repeater {
        model: root.floatedItems.slice(0, 8)
        delegate: TextEdit {
          Layout.fillWidth: true
          text: String(modelData.label || modelData.id || "")
            + " — " + String(modelData.grade || "")
            + (modelData.remedy
               ? " · remedy: " + String(modelData.remedy)
               : "")
          readOnly: true
          selectByMouse: true
          color: Color.foreground
          font.pixelSize: Style.font.caption
          wrapMode: TextEdit.Wrap
        }
      }

      TextEdit {
        Layout.fillWidth: true
        text: "Remedies are tapped in the standalone panel "
          + "(install-class remedies are risk sensitive there, "
          + "and the human tap is the authorization). Runs, "
          + "the last run and verdicts are this surface's "
          + "artifacts — the container's door below lists, "
          + "opens and exports them."
        readOnly: true
        selectByMouse: true
        color: Color.foreground
        font.pixelSize: Style.font.caption
        wrapMode: TextEdit.Wrap
      }
    }
  }
}

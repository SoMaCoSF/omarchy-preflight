import QtQuick

// somacomarchy.preflight service: the headless owner of the
// preflight probe.
//
// Mounted at startup (manifest keepLoaded: true). It keeps the
// probe warm so the panel opens on the current manifest and the
// last run. It owns no lifecycle of its own: the checker runs
// only from the panel, on the operator's tap — the service
// never runs a check, edits a manifest, or updates anything on
// its own.
Item {
  id: root
  visible: false

  property var settings: ({})

  Probe {
    id: probe
    intervalSec: 60
  }

  // State mirrors, for anything the host lets look this service up.
  readonly property var status: probe.status
  readonly property var lastRun: probe.lastRun
  readonly property var manifestInfo: probe.manifestInfo

  function refresh() {
    probe.refresh()
  }
}

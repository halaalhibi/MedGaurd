/**
 * Interactive clinical graph renderer for MedGaurd.
 *
 * Fetches patient graph JSON from /api/patients/<id>/graph and renders
 * Patient, Medication, Ingredient, and Condition nodes with vis-network,
 * highlighting conflicting paths in red when a prescription is blocked.
 *
 * Expected JSON (flexible):
 *   {
 *     "nodes": [{"id": "P1", "label": "Layla", "type": "Patient"}, ...],
 *     "edges": [{"from": "P1", "to": "WARFARIN", "label": "TAKES"}, ...]
 *   }
 * Also accepted: node "name" instead of "label", "group"/"labels"/"kind" instead
 * of "type", edge "source"/"target" instead of "from"/"to", "type" instead of
 * "label", and "conflict": true on an edge to force it red.
 */

var MEDGAURD_COLORS = {
  lavender: "#B4A1B7",
  seafoam: "#CCD6B3",
  cream: "#EBE1C6",
  rose: "#DDBFC6",
  red: "#C0504D",
  sage: "#919D85",
  purple: "#8E88A3",
  bronze: "#81785A",
  ink: "#1F261A",
  white: "#F6F0E2",
  field: "#F6F0E2"
};

function _graphNodeType(node) {
  var raw = node.type || node.group || node.kind ||
    (Array.isArray(node.labels) ? node.labels[0] : node.labels) || "";
  raw = String(raw).toLowerCase();
  if (raw.indexOf("patient") !== -1) return "patient";
  if (raw.indexOf("ingredient") !== -1) return "ingredient";
  if (raw.indexOf("allerg") !== -1) return "allergy";
  if (raw.indexOf("condition") !== -1 || raw.indexOf("disease") !== -1) {
    var kind = String(node.kind || "").toLowerCase();
    var label = String(node.label || node.name || "").toLowerCase();
    return (kind === "allergy" || label.indexOf("allerg") !== -1) ? "allergy" : "condition";
  }
  if (raw.indexOf("prescription") !== -1) return "prescription";
  if (raw.indexOf("med") !== -1 || raw.indexOf("drug") !== -1) return "medication";
  return "other";
}

function _graphNodeStyle(type, isHot) {
  var c = MEDGAURD_COLORS;
  var styles = {
    patient:      { shape: "dot", size: 30, bg: c.lavender, border: c.lavender, font: c.ink },
    medication:   { shape: "box", bg: c.white, border: c.lavender, font: c.ink },
    prescription: { shape: "box", bg: c.white, border: c.purple, font: c.ink },
    ingredient:   { shape: "ellipse", bg: c.rose, border: c.bronze, font: c.ink },
    condition:    { shape: "ellipse", bg: c.seafoam, border: c.seafoam, font: c.ink },
    allergy:      { shape: "ellipse", bg: "#F5CDC8", border: "#E79A90", font: c.ink },
    other:        { shape: "ellipse", bg: c.field, border: c.sage, font: c.ink }
  };
  var s = styles[type] || styles.other;
  var border = isHot ? c.red : s.border;
  var style = {
    shape: s.shape,
    color: {
      background: s.bg,
      border: border,
      highlight: { background: s.bg, border: c.ink },
      hover: { background: s.bg, border: c.ink }
    },
    borderWidth: isHot ? 4 : 2,
    font: { color: s.font, face: "Cabinet Grotesk, system-ui, sans-serif", size: 14 },
    margin: 10
  };
  if (s.size) style.size = s.size;
  if (type === "patient") style.font = { color: s.font, face: "Cabinet Grotesk, system-ui, sans-serif", size: 15, bold: true };
  if (isHot) style.shadow = { enabled: true, color: "rgba(192,80,77,0.45)", size: 14, x: 0, y: 0 };
  return style;
}

function _graphShowStatus(container, message) {
  container.innerHTML = "";
  var box = document.createElement("div");
  box.className = "graph__status";
  box.textContent = message;
  container.appendChild(box);
}

function renderPatientGraph(containerId, graphApiUrl, highlightedNodeIds) {
  var container = document.getElementById(containerId);
  if (!container) return;

  var hot = {};
  (highlightedNodeIds || []).forEach(function (id) { hot[String(id)] = true; });

  if (typeof vis === "undefined" || !vis.Network) {
    _graphShowStatus(container, "Graph library could not load. Check your internet connection and refresh.");
    return;
  }

  fetch(graphApiUrl, { headers: { "Accept": "application/json" }, credentials: "same-origin" })
    .then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    })
    .then(function (data) {
      var rawNodes = (data && data.nodes) || [];
      var rawEdges = (data && (data.edges || data.relationships)) || [];

      if (!rawNodes.length) {
        _graphShowStatus(container, "No graph data for this patient yet.");
        return;
      }

      var nodes = rawNodes.map(function (n) {
        var id = String(n.id);
        var type = _graphNodeType(n);
        var node = _graphNodeStyle(type, !!hot[id]);
        node.id = id;
        node.label = String(n.label || n.name || n.id);
        node.title = type.charAt(0).toUpperCase() + type.slice(1) + ": " + node.label;
        // The patient's name is drawn under the dot, on the graph background: use the theme text colour
        if (type === "patient") {
          var strong = (getComputedStyle(document.documentElement).getPropertyValue("--text-strong") || "").trim();
          if (strong) node.font.color = strong;
        }
        return node;
      });

      // Edge labels follow the page theme (light or dark mode)
      var css = getComputedStyle(document.documentElement);
      var labelColour = (css.getPropertyValue("--muted") || "").trim() || "#5C6A4F";
      var haloColour = (css.getPropertyValue("--field") || "").trim() || MEDGAURD_COLORS.field;

      var edges = rawEdges.map(function (e, i) {
        var from = String(e.from != null ? e.from : e.source);
        var to = String(e.to != null ? e.to : e.target);
        var isConflict = !!e.conflict || (hot[from] && hot[to]);
        return {
          id: e.id != null ? String(e.id) : "e" + i,
          from: from,
          to: to,
          label: e.label || e.type || "",
          width: isConflict ? 4 : 1.5,
          dashes: isConflict ? false : !!e.dashed,
          color: {
            color: isConflict ? MEDGAURD_COLORS.red : MEDGAURD_COLORS.sage,
            highlight: MEDGAURD_COLORS.ink,
            hover: MEDGAURD_COLORS.ink
          },
          font: {
            color: labelColour,
            size: 10,
            face: "Cabinet Grotesk, system-ui, sans-serif",
            strokeWidth: 3,
            strokeColor: haloColour,
            align: "middle"
          },
          arrows: { to: { enabled: true, scaleFactor: 0.5 } },
          smooth: { type: "continuous" }
        };
      });

      // Draw into an absolutely positioned layer so the graph never changes the
      // card's height (a growing canvas made the page keep jumping/scrolling).
      container.innerHTML = "";
      var mount = document.createElement("div");
      mount.style.position = "absolute";
      mount.style.inset = "0";
      container.appendChild(mount);
      var network = new vis.Network(
        mount,
        { nodes: new vis.DataSet(nodes), edges: new vis.DataSet(edges) },
        {
          autoResize: true,
          interaction: { hover: true, tooltipDelay: 120, navigationButtons: false, zoomView: true },
          physics: {
            solver: "forceAtlas2Based",
            forceAtlas2Based: { gravitationalConstant: -60, springLength: 120, springConstant: 0.06 },
            stabilization: { iterations: 200 }
          }
        }
      );

      network.once("stabilizationIterationsDone", function () {
        network.setOptions({ physics: false });
        network.fit({ animation: { duration: 400 } });
      });
    })
    .catch(function () {
      _graphShowStatus(container, "Could not load the clinical graph.");
    });
}

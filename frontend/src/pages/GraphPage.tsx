import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { NavLink, useSearchParams } from "react-router-dom";
import type { Core } from "cytoscape";
import { Filter, Maximize2, Minimize2, Search, X } from "lucide-react";
import { api } from "../api/client";
import { CONFIRMED_EDGE_SELECTOR, GRAPH_NODE_STYLE_TOKENS } from "../graphStyles";
import { useResource } from "../hooks/useResource";
import {
  CopyIdButton,
  DataNotice,
  EmptyBlock,
  EntityMark,
  ErrorBlock,
  LoadingBlock,
} from "../components/shared";
import { humanize } from "../utils/format";

interface SelectionState {
  kind: "node" | "edge";
  id: string;
  label: string;
  type: string;
  status: string;
  source?: string | null;
  verified?: boolean | null;
}

export function GraphPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialEntityId = searchParams.get("entity");
  const { data, error, loading, retry } = useResource(
    (signal) => api.graph(signal),
    "graph",
  );
  const [selection, setSelection] = useState<SelectionState | null>(null);
  const [hiddenTypes, setHiddenTypes] = useState<string[]>([]);
  const [hiddenNodeTypes, setHiddenNodeTypes] = useState<string[]>([]);
  const [showLabels, setShowLabels] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [depth, setDepth] = useState(1);
  const [focusId, setFocusId] = useState<string | null>(initialEntityId);
  const [exploreMode, setExploreMode] = useState(true);
  const [expandedNodeIds, setExpandedNodeIds] = useState<string[]>(() =>
    initialEntityId ? [initialEntityId] : [],
  );
  const [instance, setInstance] = useState<Core | null>(null);
  const [railCollapsed, setRailCollapsed] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);
  const [sheetExpanded, setSheetExpanded] = useState(false);
  const [announcement, setAnnouncement] = useState("");
  const containerRef = useRef<HTMLDivElement>(null);

  const graphToken = (name: string) =>
    getComputedStyle(document.documentElement).getPropertyValue(name).trim();

  const prefersReducedMotion = () =>
    typeof window !== "undefined" &&
    window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

  const focusNodeInGraph = useCallback(
    (
      cy: Core | null,
      nodeId: string,
      label: string,
      type: string,
      status: string,
      alsoExpand = true,
    ) => {
      setFocusId(nodeId);
      if (alsoExpand) {
        setExpandedNodeIds((prev) =>
          prev.includes(nodeId) ? prev : [...prev, nodeId],
        );
      }
      setSelection({ kind: "node", id: nodeId, label, type, status });
      setAnnouncement(`Selected ${type}: ${label}`);
      if (!cy) return;
      cy.$(":selected").unselect();
      const target = cy.getElementById(nodeId);
      if (!target.length) return;
      target.select();
      const zoom = Math.max(cy.zoom(), 1);
      if (prefersReducedMotion()) {
        cy.viewport({ zoom, pan: cy.pan() });
        cy.center(target);
      } else {
        cy.animate({ center: { eles: target }, zoom }, { duration: 220 });
      }
    },
    [],
  );

  // Seed nodes for progressive exploration when no entity is expanded yet:
  // show Institution + Department nodes so the user has clear institutional anchors.
  const seedNodeIds = useMemo(() => {
    if (!data) return new Set<string>();
    const seeds = new Set<string>();
    for (const node of data.nodes) {
      if (node.data.type === "Institution" || node.data.type === "Department") {
        seeds.add(node.data.id);
      }
    }
    if (seeds.size === 0 && data.nodes.length > 0) {
      seeds.add(data.nodes[0].data.id);
    }
    return seeds;
  }, [data]);

  // Compute visible node IDs in progressive Explore mode
  const exploredNodeIds = useMemo(() => {
    if (!data || !exploreMode) return null;
    const visible = new Set<string>();
    if (expandedNodeIds.length === 0) {
      for (const id of seedNodeIds) visible.add(id);
      return visible;
    }
    for (const id of expandedNodeIds) visible.add(id);
    // Include 1-hop (or `depth`-hop around focusId) neighbors of expanded nodes
    // respecting active relationship-type filters
    const activeEdges = data.edges.filter(
      (e) => !hiddenTypes.includes(e.data.type),
    );
    let frontier = new Set<string>(expandedNodeIds);
    const maxHops = Math.max(1, depth);
    for (let hop = 0; hop < maxHops; hop += 1) {
      const nextFrontier = new Set<string>();
      for (const edge of activeEdges) {
        if (frontier.has(edge.data.source)) {
          visible.add(edge.data.target);
          nextFrontier.add(edge.data.target);
        }
        if (frontier.has(edge.data.target)) {
          visible.add(edge.data.source);
          nextFrontier.add(edge.data.source);
        }
      }
      frontier = nextFrontier;
      if (frontier.size === 0) break;
    }
    return visible;
  }, [data, exploreMode, expandedNodeIds, seedNodeIds, hiddenTypes, depth]);

  useEffect(() => {
    if (!containerRef.current || !data) return;
    let disposed = false;
    let cy: Core | null = null;
    void import("cytoscape").then(({ default: cytoscape }) => {
      if (disposed || !containerRef.current) return;
      const graphColors = {
        nodeFill: graphToken("--graph-entity-fill"),
        nodeBorder: graphToken("--graph-entity-border"),
        text: graphToken("--graph-text"),
        labelBackground: graphToken("--graph-label-bg"),
        departmentFill: graphToken("--graph-department-fill"),
        departmentBorder: graphToken("--graph-department-border"),
        edge: graphToken("--graph-edge"),
        confirmed: graphToken("--graph-confirmed"),
        selection: graphToken("--accent"),
      };
      cy = cytoscape({
        container: containerRef.current,
        elements: [...data.nodes, ...data.edges].map((element) => ({
          group:
            "data" in element && "source" in element.data
              ? ("edges" as const)
              : ("nodes" as const),
          data: element.data,
        })),
        layout: {
          name: "cose",
          animate: false,
          randomize: false,
          fit: true,
          padding: 45,
          nodeRepulsion: () => Math.max(14000, data.nodes.length * 230),
          idealEdgeLength: () => (data.nodes.length > 100 ? 145 : 125),
          gravity: 0.12,
          numIter: 1000,
        },
        minZoom: 0.15,
        maxZoom: 4,
        style: [
          {
            selector: "node",
            style: {
              "background-color": graphColors.nodeFill,
              "border-color": graphColors.nodeBorder,
              "border-width": 1.5,
              label: "",
              color: graphColors.text,
              "font-size": "10px",
              "font-family": graphToken("--font-sans") || "system-ui, sans-serif",
              "text-wrap": "ellipsis",
              "text-max-width": "105",
              width: 21,
              height: 21,
              "text-valign": "bottom",
              "text-margin-y": 7,
              "text-background-color": graphColors.labelBackground,
              "text-background-opacity": 0.92,
              "text-background-padding": "2",
            },
          },
          {
            selector: 'node[type = "Department"], node:selected, node:active',
            style: { label: "data(label)" },
          },
          {
            selector: 'node[type = "Department"]',
            style: {
              "background-color": graphColors.departmentFill,
              "border-color": graphColors.departmentBorder,
              width: 40,
              height: 40,
              color: graphColors.text,
              "font-size": "11px",
              "font-weight": 600,
              "text-margin-y": 10,
            },
          },
          ...Object.entries(GRAPH_NODE_STYLE_TOKENS).map(([type, tokens]) => ({
            selector: `node[type = "${type}"]`,
            style: {
              "background-color": graphToken(tokens.fill),
              "border-color": graphToken(tokens.border),
              shape: tokens.shape,
            },
          })),
          {
            selector: "edge",
            style: {
              width: 1.25,
              "line-color": graphColors.edge,
              "target-arrow-color": graphColors.edge,
              "target-arrow-shape": "triangle",
              "curve-style": "bezier",
              opacity: 0.78,
              label: "",
            },
          },
          {
            selector: "edge:selected, edge:active",
            style: {
              label: "data(type)",
              "font-size": "9px",
              color: graphColors.text,
              "text-background-color": graphColors.labelBackground,
              "text-background-opacity": 0.92,
              "text-background-padding": "2",
            },
          },
          {
            selector: CONFIRMED_EDGE_SELECTOR,
            style: {
              "line-color": graphColors.confirmed,
              "target-arrow-color": graphColors.confirmed,
              width: 2.2,
              "line-style": "dashed",
            },
          },
          {
            selector: "edge:selected, node:selected",
            style: {
              "overlay-color": graphColors.selection,
              "overlay-opacity": 0.14,
              "overlay-padding": 6,
              "border-width": 3,
            },
          },
        ],
      });

      cy.on("tap", "node", (event) => {
        const d = event.target.data();
        focusNodeInGraph(
          cy,
          d.id,
          d.label,
          d.type,
          (d.status_codes as string[] | undefined)?.[0] ?? "not_recorded",
          true,
        );
      });

      cy.on("tap", "edge", (event) => {
        cy?.$(":selected").unselect();
        event.target.select();
        const d = event.target.data();
        const label = `${d.type}: ${cy?.getElementById(d.source).data("label")} → ${cy?.getElementById(d.target).data("label")}`;
        setSelection({
          kind: "edge",
          id: d.id,
          label,
          type: d.type,
          status: d.status_code,
          source: d.source_url,
          verified: d.independent_source_verified,
        });
        setAnnouncement(`Selected relationship: ${label}`);
      });

      cy.on("tap", (event) => {
        if (event.target === cy) {
          cy?.$(":selected").unselect();
          setSelection(null);
          setAnnouncement("Selection cleared");
        }
      });

      setInstance(cy);

      if (initialEntityId) {
        const match = data.nodes.find((n) => n.data.id === initialEntityId);
        if (match) {
          const target = cy.getElementById(match.data.id);
          if (target.length) {
            target.select();
            const zoom = Math.max(cy.zoom(), 1);
            if (prefersReducedMotion()) {
              cy.viewport({ zoom, pan: cy.pan() });
              cy.center(target);
            } else {
              cy.animate({ center: { eles: target }, zoom }, { duration: 220 });
            }
          }
          setFocusId(match.data.id);
          setExpandedNodeIds((prev) =>
            prev.includes(match.data.id) ? prev : [...prev, match.data.id],
          );
          setSelection({
            kind: "node",
            id: match.data.id,
            label: match.data.label,
            type: match.data.type,
            status: match.data.status_codes[0] ?? "not_recorded",
          });
        }
      }
    }).catch(() => {
      /* Canvas 2D context may be unavailable in headless test environments */
    });

    return () => {
      disposed = true;
      cy?.destroy();
      setInstance(null);
    };
  }, [data, focusNodeInGraph, initialEntityId]);

  useEffect(() => {
    if (!instance || !containerRef.current || typeof ResizeObserver === "undefined") return;
    const ro = new ResizeObserver(() => {
      instance.resize();
    });
    ro.observe(containerRef.current);
    return () => ro.disconnect();
  }, [instance]);

  // Visibility, progressive expansion, labels, and neighborhood dimming
  useEffect(() => {
    if (!instance) return;
    instance.nodes().forEach((node) => {
      const nodeId = String(node.data("id"));
      const nodeType = String(node.data("type"));
      const hiddenByType = hiddenNodeTypes.includes(nodeType);
      const hiddenByExplore =
        exploreMode && exploredNodeIds !== null && !exploredNodeIds.has(nodeId);
      const isVisible = !hiddenByType && !hiddenByExplore;
      node.style("display", isVisible ? "element" : "none");
      node.style(
        "label",
        showLabels ||
          node.selected() ||
          nodeType === "Department" ||
          (exploreMode && expandedNodeIds.includes(nodeId))
          ? "data(label)"
          : "",
      );
    });
    instance.edges().forEach((edge) => {
      const edgeType = String(edge.data("type"));
      const srcVisible = edge.source().style("display") !== "none";
      const tgtVisible = edge.target().style("display") !== "none";
      const hiddenByType = hiddenTypes.includes(edgeType);
      edge.style(
        "display",
        !hiddenByType && srcVisible && tgtVisible ? "element" : "none",
      );
    });

    if (!focusId) {
      instance.elements().removeClass("graph-dimmed");
      return;
    }
    const selected = instance.getElementById(focusId);
    if (!selected.length) return;
    const neighborhood = selected.closedNeighborhood();
    if (depth > 1) {
      let frontier = neighborhood.nodes();
      let gathered = neighborhood;
      for (let level = 1; level < depth; level += 1) {
        const next = frontier.neighborhood();
        gathered = gathered.union(next);
        frontier = next.nodes();
      }
      instance.elements().addClass("graph-dimmed");
      gathered.removeClass("graph-dimmed");
    } else {
      instance.elements().addClass("graph-dimmed");
      neighborhood.removeClass("graph-dimmed");
    }
  }, [
    instance,
    hiddenTypes,
    hiddenNodeTypes,
    showLabels,
    focusId,
    depth,
    selection,
    exploreMode,
    exploredNodeIds,
    expandedNodeIds,
  ]);

  useEffect(() => {
    if (!instance) return;
    const root = document.documentElement;
    const applyGraphTheme = () => {
      const fg = graphToken("--graph-text");
      const edge = graphToken("--graph-edge");
      const surface = graphToken("--graph-label-bg");
      instance.nodes().style({ color: fg, "text-background-color": surface });
      Object.entries(GRAPH_NODE_STYLE_TOKENS).forEach(([type, tokens]) => {
        instance.nodes(`[type = "${type}"]`).style({
          "background-color": graphToken(tokens.fill),
          "border-color": graphToken(tokens.border),
        });
      });
      instance.edges().style({ "line-color": edge, "target-arrow-color": edge });
      instance.edges(CONFIRMED_EDGE_SELECTOR).style({
        "line-color": graphToken("--graph-confirmed"),
        "target-arrow-color": graphToken("--graph-confirmed"),
        "line-style": "dashed",
        width: 2.2,
      });
    };
    applyGraphTheme();
    const observer = new MutationObserver(applyGraphTheme);
    observer.observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    return () => observer.disconnect();
  }, [instance]);

  const entityTypes = useMemo(
    () => [...new Set(data?.nodes.map((node) => node.data.type) ?? [])],
    [data],
  );
  const nodeCountsByType = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const node of data?.nodes ?? []) {
      counts[node.data.type] = (counts[node.data.type] ?? 0) + 1;
    }
    return counts;
  }, [data]);
  const types = data?.meta.relationship_types ?? [];

  const matchingNodes = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    if (!q || !data) return [];
    return data.nodes
      .filter((node) => node.data.label.toLowerCase().includes(q))
      .slice(0, 12);
  }, [data, searchTerm]);

  const relatedNeighbors = useMemo(() => {
    if (!data || !selection || selection.kind !== "node") return [];
    return data.edges
      .filter((e) => e.data.source === selection.id || e.data.target === selection.id)
      .map((e) => {
        const isOutgoing = e.data.source === selection.id;
        const otherId = isOutgoing ? e.data.target : e.data.source;
        const other = data.nodes.find((n) => n.data.id === otherId);
        return {
          edgeId: e.data.id,
          relType: e.data.type,
          direction: isOutgoing ? "outgoing" : "incoming",
          otherId,
          otherLabel: other?.data.label ?? otherId,
          otherType: other?.data.type ?? "Entity",
          otherStatus: other?.data.status_codes[0] ?? "not_recorded",
        };
      });
  }, [data, selection]);

  const visibleNodeCount = useMemo(
    () =>
      (data?.nodes ?? []).filter((n) => {
        if (hiddenNodeTypes.includes(n.data.type)) return false;
        if (exploreMode && exploredNodeIds !== null) {
          return exploredNodeIds.has(n.data.id);
        }
        return true;
      }).length,
    [data, hiddenNodeTypes, exploreMode, exploredNodeIds],
  );

  const toggleType = (type: string) =>
    setHiddenTypes((current) =>
      current.includes(type) ? current.filter((i) => i !== type) : [...current, type],
    );

  const toggleNodeType = (type: string) =>
    setHiddenNodeTypes((current) =>
      current.includes(type) ? current.filter((i) => i !== type) : [...current, type],
    );

  const expandNode = (nodeId: string) => {
    setExploreMode(true);
    setExpandedNodeIds((prev) =>
      prev.includes(nodeId) ? prev : [...prev, nodeId],
    );
  };

  const collapseNode = (nodeId: string) => {
    setExpandedNodeIds((prev) => prev.filter((id) => id !== nodeId));
  };

  const resetFilters = () => {
    setHiddenTypes([]);
    setHiddenNodeTypes([]);
    setFocusId(null);
    setExpandedNodeIds([]);
    setExploreMode(true);
    setSelection(null);
    setSearchTerm("");
    if (searchParams.has("entity")) {
      setSearchParams({}, { replace: true });
    }
    instance?.$(":selected").unselect();
    instance?.fit(undefined, 42);
  };

  const showFullGraph = () => {
    setExploreMode(false);
    setFocusId(null);
    setSelection(null);
    instance?.$(":selected").unselect();
    window.setTimeout(() => instance?.fit(undefined, 42), 20);
  };

  const missingInitialEntity =
    Boolean(initialEntityId) &&
    Boolean(data) &&
    !data?.nodes.some((n) => n.data.id === initialEntityId);

  const isSelectedNodeExpanded =
    selection?.kind === "node" && expandedNodeIds.includes(selection.id);

  return (
    <div className="workspace-page">
      <div className="workspace-header">
        <h1>Knowledge Graph</h1>
        <div className="page-header-actions">
          <div className="mobile-graph-triggers">
            <button
              type="button"
              className="btn btn-sm"
              onClick={() => setMobileDrawerOpen(true)}
            >
              <Filter size={14} aria-hidden="true" /> Filters
              {hiddenTypes.length + hiddenNodeTypes.length > 0 &&
                ` (${hiddenTypes.length + hiddenNodeTypes.length} hidden)`}
            </button>
          </div>
          {data && (
            <span className="status-tag tabular">
              {visibleNodeCount} / {data.meta.node_count} entities ·{" "}
              {data.meta.edge_count} relationships
            </span>
          )}
        </div>
      </div>

      {missingInitialEntity && (
        <DataNotice tone="caution" title="Entity not in graph">
          The requested entity ID (<code className="mono-id">{initialEntityId}</code>) is not
          present in the current graph response.
        </DataNotice>
      )}

      {loading && <LoadingBlock label="Loading knowledge graph from the API" rows={6} />}
      {Boolean(error) && !loading && <ErrorBlock error={error} retry={retry} />}

      {data && data.meta.node_count === 0 && (
        <EmptyBlock
          title="No graph nodes"
          detail="The live API returned an empty graph."
        />
      )}

      {data && data.meta.node_count > 0 && (
        <div className={`graph-workspace ${railCollapsed ? "rail-collapsed" : ""}`}>
          {mobileDrawerOpen && (
            <div
              className="drawer-scrim"
              onClick={() => setMobileDrawerOpen(false)}
              aria-hidden="true"
            />
          )}
          <aside
            className={`graph-left-rail ${mobileDrawerOpen ? "drawer-open" : ""}`}
            aria-label="Graph search and filters"
          >
            <div className="graph-rail-section">
              <div className="section-header">
                <h2>Find &amp; focus entity</h2>
                {mobileDrawerOpen && (
                  <button
                    type="button"
                    className="icon-btn"
                    aria-label="Close filters"
                    onClick={() => setMobileDrawerOpen(false)}
                  >
                    <X size={15} />
                  </button>
                )}
              </div>
              <div className="search-box">
                <Search size={15} aria-hidden="true" />
                <input
                  aria-label="Search graph entities"
                  placeholder="Find an entity…"
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && matchingNodes.length > 0) {
                      const match = matchingNodes[0];
                      setExploreMode(true);
                      focusNodeInGraph(
                        instance,
                        match.data.id,
                        match.data.label,
                        match.data.type,
                        match.data.status_codes[0] ?? "not_recorded",
                        true,
                      );
                    } else if (e.key === "Escape") {
                      setSearchTerm("");
                    }
                  }}
                />
                {searchTerm && (
                  <button
                    type="button"
                    className="btn btn-sm"
                    aria-label="Clear graph search"
                    onClick={() => setSearchTerm("")}
                  >
                    <X size={13} />
                  </button>
                )}
              </div>
              {searchTerm.trim() !== "" && (
                <>
                  <div className="result-bar" style={{ marginTop: "0.4rem" }}>
                    <span>{matchingNodes.length} matches</span>
                  </div>
                  {matchingNodes.length > 0 ? (
                    <ul className="graph-match-list" aria-label="Matching entities">
                      {matchingNodes.map((node) => (
                        <li key={node.data.id}>
                          <button
                            type="button"
                            className="graph-match-btn"
                            onClick={() => {
                              setExploreMode(true);
                              focusNodeInGraph(
                                instance,
                                node.data.id,
                                node.data.label,
                                node.data.type,
                                node.data.status_codes[0] ?? "not_recorded",
                                true,
                              );
                              setMobileDrawerOpen(false);
                            }}
                          >
                            <span>{node.data.label}</span>
                            <EntityMark type={node.data.type} showLabel={false} />
                          </button>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="compact-meta">No matching entities.</p>
                  )}
                </>
              )}
            </div>

            <div className="graph-rail-section">
              <h2>Entity types (loaded counts)</h2>
              <div className="graph-filter-list">
                {entityTypes.map((type) => (
                  <button
                    key={type}
                    type="button"
                    className="graph-filter-btn"
                    aria-pressed={!hiddenNodeTypes.includes(type)}
                    onClick={() => toggleNodeType(type)}
                  >
                    <EntityMark type={type} />
                    <span className="tabular">{nodeCountsByType[type] ?? 0}</span>
                  </button>
                ))}
              </div>
            </div>

            <div className="graph-rail-section">
              <h2>Relationships</h2>
              <div className="graph-filter-list">
                {types.map((type) => (
                  <button
                    key={type}
                    type="button"
                    className="graph-filter-btn"
                    aria-pressed={!hiddenTypes.includes(type)}
                    onClick={() => toggleType(type)}
                  >
                    <span>{humanize(type)}</span>
                  </button>
                ))}
              </div>
            </div>

            <button type="button" className="btn btn-sm" onClick={resetFilters}>
              Reset filters
            </button>
          </aside>

          <section className="graph-canvas-col" aria-label="Graph canvas">
            <div className="graph-canvas-topbar">
              <div className="graph-viewport-btns">
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => setRailCollapsed((v) => !v)}
                >
                  {railCollapsed ? "Show filters" : "Hide filters"}
                </button>
                <div className="segmented-control" role="group" aria-label="Graph view mode">
                  <button
                    type="button"
                    className={`segmented-btn ${exploreMode ? "active" : ""}`}
                    onClick={() => setExploreMode(true)}
                  >
                    Explore
                  </button>
                  <button
                    type="button"
                    className={`segmented-btn ${!exploreMode ? "active" : ""}`}
                    onClick={showFullGraph}
                  >
                    Full graph
                  </button>
                </div>
                <button
                  type="button"
                  className="btn btn-sm"
                  aria-pressed={showLabels}
                  onClick={() => setShowLabels((value) => !value)}
                >
                  Labels {showLabels ? "on" : "off"}
                </button>
                <label className="entity-mark">
                  <span>Depth</span>
                  <select
                    className="filter-select"
                    aria-label="Neighborhood depth"
                    value={depth}
                    onChange={(event) => setDepth(Number(event.target.value))}
                  >
                    <option value={1}>1</option>
                    <option value={2}>2</option>
                    <option value={3}>3</option>
                  </select>
                </label>
              </div>
              <div className="graph-viewport-btns">
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={resetFilters}
                >
                  Reset
                </button>
              </div>
            </div>

            <div
              ref={containerRef}
              className="cy-container"
              role="img"
              aria-label="Interactive knowledge graph. Use Find entity or select a node or relationship to explore connections."
            />

            {visibleNodeCount === 0 && (
              <div style={{ padding: "1rem" }}>
                <EmptyBlock
                  title="No visible entities"
                  detail="All entity types are currently hidden by filters."
                  action={
                    <button type="button" className="btn btn-sm" onClick={resetFilters}>
                      Reset filters
                    </button>
                  }
                />
              </div>
            )}

            <div className="graph-canvas-footer">
              <span className="tabular">
                {exploreMode
                  ? `Explore mode: ${visibleNodeCount} of ${data.meta.node_count} entities visible (${expandedNodeIds.length} expanded)`
                  : `Full graph: ${visibleNodeCount} of ${data.meta.node_count} entities visible`}
              </span>
              <div className="graph-viewport-btns">
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Zoom in"
                  onClick={() =>
                    instance?.zoom({
                      level: instance.zoom() * 1.25,
                      renderedPosition: {
                        x: instance.width() / 2,
                        y: instance.height() / 2,
                      },
                    })
                  }
                >
                  +
                </button>
                <button
                  type="button"
                  className="icon-btn"
                  aria-label="Zoom out"
                  onClick={() =>
                    instance?.zoom({
                      level: instance.zoom() / 1.25,
                      renderedPosition: {
                        x: instance.width() / 2,
                        y: instance.height() / 2,
                      },
                    })
                  }
                >
                  −
                </button>
                <button
                  type="button"
                  className="btn btn-sm"
                  onClick={() => instance?.fit(undefined, 42)}
                >
                  Fit
                </button>
              </div>
            </div>
          </section>

          <aside
            className={`graph-detail-rail ${selection ? "" : "is-empty"} ${
              sheetExpanded ? "expanded" : ""
            }`}
            aria-label="Selected entity details"
          >
            <div className="section-header">
              <span className="rail-heading">INSPECT</span>
              {selection && (
                <div className="graph-viewport-btns">
                  <button
                    type="button"
                    className="icon-btn mobile-graph-triggers"
                    aria-label={sheetExpanded ? "Collapse detail sheet" : "Expand detail sheet"}
                    onClick={() => setSheetExpanded((v) => !v)}
                  >
                    {sheetExpanded ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
                  </button>
                  <button
                    type="button"
                    className="icon-btn"
                    aria-label="Clear selection"
                    onClick={() => {
                      instance?.$(":selected").unselect();
                      setSelection(null);
                    }}
                  >
                    <X size={15} />
                  </button>
                </div>
              )}
            </div>

            {selection ? (
              <>
                <EntityMark type={selection.type} />
                <h2>{selection.label}</h2>
                <CopyIdButton id={selection.id} />

                {selection.kind === "node" ? (
                  <>
                    <div className="graph-viewport-btns" style={{ flexWrap: "wrap" }}>
                      <button
                        type="button"
                        className="btn btn-sm"
                        onClick={() =>
                          isSelectedNodeExpanded
                            ? collapseNode(selection.id)
                            : expandNode(selection.id)
                        }
                      >
                        {isSelectedNodeExpanded
                          ? "Collapse connections"
                          : "Expand connections"}
                      </button>
                      <NavLink
                        className="btn btn-sm btn-primary"
                        to={`/entities/${encodeURIComponent(selection.id)}`}
                      >
                        Open entity details
                      </NavLink>
                    </div>
                    {relatedNeighbors.length > 0 && (
                      <div className="rail-block">
                        <h3 className="rail-heading">
                          Connected entities ({relatedNeighbors.length})
                        </h3>
                        <ul className="compact-list">
                          {relatedNeighbors.map((rel) => (
                            <li key={rel.edgeId}>
                              <button
                                type="button"
                                className="graph-match-btn"
                                onClick={() =>
                                  focusNodeInGraph(
                                    instance,
                                    rel.otherId,
                                    rel.otherLabel,
                                    rel.otherType,
                                    rel.otherStatus,
                                    true,
                                  )
                                }
                              >
                                <span>
                                  {humanize(rel.relType)} ({rel.direction}) →{" "}
                                  <strong>{rel.otherLabel}</strong>
                                </span>
                                <EntityMark type={rel.otherType} showLabel={false} />
                              </button>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </>
                ) : (
                  <dl className="rail-kv">
                    <div>
                      <dt>Independent source verification</dt>
                      <dd>
                        {selection.verified == null
                          ? "Not recorded"
                          : selection.verified
                            ? "Yes"
                            : "No"}
                      </dd>
                    </div>
                    {selection.source && (
                      <div>
                        <dt>Source</dt>
                        <dd>
                          <a
                            href={selection.source}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-link"
                          >
                            Open stored source URL
                          </a>
                        </dd>
                      </div>
                    )}
                  </dl>
                )}
              </>
            ) : (
              <div>
                <h2>Explore institutional connections</h2>
                <p className="compact-meta">
                  Select a department, club, event, or search by name to expand
                  its connected entities progressively. Switch to Full graph to
                  view all loaded nodes at once.
                </p>
              </div>
            )}
          </aside>
        </div>
      )}

      <div className="sr-only" aria-live="polite">
        {announcement}
      </div>
    </div>
  );
}

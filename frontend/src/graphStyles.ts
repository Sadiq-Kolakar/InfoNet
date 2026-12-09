import type { EntityType } from "./api/types";

export type GraphNodeKind = Exclude<EntityType, "Entity"> | "Entity";

export type GraphNodeShape =
  | "round-rectangle"
  | "ellipse"
  | "hexagon"
  | "diamond"
  | "octagon"
  | "pentagon"
  | "rectangle";

export interface EntityVisualSpec {
  color: string;
  shape: GraphNodeShape;
  fillToken: string;
  borderToken: string;
  label: string;
}

export const ENTITY_VISUAL_SPECS: Record<GraphNodeKind, EntityVisualSpec> = {
  Department: {
    color: "#356FEA",
    shape: "round-rectangle",
    fillToken: "--graph-department-fill",
    borderToken: "--graph-department-border",
    label: "Department",
  },
  Person: {
    color: "#4B6A88",
    shape: "ellipse",
    fillToken: "--graph-person-fill",
    borderToken: "--graph-person-border",
    label: "Person",
  },
  Laboratory: {
    color: "#B26B27",
    shape: "hexagon",
    fillToken: "--graph-laboratory-fill",
    borderToken: "--graph-laboratory-border",
    label: "Laboratory",
  },
  Program: {
    color: "#C94B4B",
    shape: "diamond",
    fillToken: "--graph-program-fill",
    borderToken: "--graph-program-border",
    label: "Program",
  },
  Facility: {
    color: "#269B72",
    shape: "pentagon",
    fillToken: "--graph-facility-fill",
    borderToken: "--graph-facility-border",
    label: "Facility",
  },
  Specialization: {
    color: "#6D5CAE",
    shape: "octagon",
    fillToken: "--graph-specialization-fill",
    borderToken: "--graph-specialization-border",
    label: "Specialization",
  },
  Institution: {
    color: "#269B72",
    shape: "round-rectangle",
    fillToken: "--graph-institution-fill",
    borderToken: "--graph-institution-border",
    label: "Institution",
  },
  Club: {
    color: "#D58A35",
    shape: "octagon",
    fillToken: "--graph-club-fill",
    borderToken: "--graph-club-border",
    label: "Club",
  },
  StudentOrganization: {
    color: "#2E7D8B",
    shape: "pentagon",
    fillToken: "--graph-studentorganization-fill",
    borderToken: "--graph-studentorganization-border",
    label: "Student Organization",
  },
  Event: {
    color: "#D95353",
    shape: "diamond",
    fillToken: "--graph-event-fill",
    borderToken: "--graph-event-border",
    label: "Event",
  },
  Entity: {
    color: "#697386",
    shape: "rectangle",
    fillToken: "--graph-entity-fill",
    borderToken: "--graph-entity-border",
    label: "Entity",
  },
};

export function getEntityVisualSpec(type: string): EntityVisualSpec {
  if (type in ENTITY_VISUAL_SPECS) {
    return ENTITY_VISUAL_SPECS[type as GraphNodeKind];
  }
  return { ...ENTITY_VISUAL_SPECS.Entity, label: type || "Entity" };
}

export const GRAPH_NODE_STYLE_TOKENS: Record<
  GraphNodeKind,
  { fill: string; border: string; shape: GraphNodeShape }
> = Object.fromEntries(
  Object.entries(ENTITY_VISUAL_SPECS).map(([key, spec]) => [
    key,
    { fill: spec.fillToken, border: spec.borderToken, shape: spec.shape },
  ]),
) as Record<GraphNodeKind, { fill: string; border: string; shape: GraphNodeShape }>;

export const CONFIRMED_EDGE_SELECTOR =
  'edge[status_code = "user_confirmed_assertion"]';

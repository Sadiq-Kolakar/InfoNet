import type { EntitySummary } from "../api/types";

export type OrganizationGroup =
  | "club"
  | "professional_chapter"
  | "independent_student_organization";

export type OrganizationClassificationResult =
  | { group: OrganizationGroup; needsReview: false; reason: string }
  | { group: null; needsReview: true; reason: string };

export const ORGANIZATION_SECTION_META: ReadonlyArray<{
  group: OrganizationGroup;
  id: string;
  title: string;
  description: string;
  emptyLabel: string;
}> = [
  {
    group: "club",
    id: "clubs-section-title",
    title: "Clubs",
    description:
      "Regular institutional technical and cultural student clubs recorded in INFONET.",
    emptyLabel: "No clubs match the active search or filters.",
  },
  {
    group: "professional_chapter",
    id: "professional-chapters-section-title",
    title: "Professional Student Chapters",
    description:
      "Recognized professional and technical society student chapters affiliated with national or international bodies.",
    emptyLabel:
      "No professional student chapters match the active search or filters.",
  },
  {
    group: "independent_student_organization",
    id: "independent-orgs-section-title",
    title: "Independent Student Organizations",
    description:
      "Independent institutional service and cadet organizations, including NSS and NCC.",
    emptyLabel:
      "No independent student organizations match the active search or filters.",
  },
];

/**
 * Assigns an organization entity to exactly one directory section using
 * authoritative Neo4j labels and `organization_kind` / `category` fields,
 * without guessing from name, department, or coordinator presence.
 */
export function classifyOrganization(
  item: EntitySummary,
): OrganizationClassificationResult {
  const kind =
    typeof item.attributes.organization_kind === "string"
      ? item.attributes.organization_kind
      : "";
  const category =
    typeof item.attributes.category === "string"
      ? item.attributes.category
      : "";

  if (
    item.type === "StudentOrganization" ||
    kind === "student_organization"
  ) {
    return {
      group: "independent_student_organization",
      needsReview: false,
      reason: "StudentOrganization label / student_organization kind",
    };
  }

  if (
    kind === "professional_student_chapter" ||
    category === "student_chapter"
  ) {
    return {
      group: "professional_chapter",
      needsReview: false,
      reason: "professional_student_chapter kind",
    };
  }

  if (kind === "club") {
    return {
      group: "club",
      needsReview: false,
      reason: "club organization_kind",
    };
  }

  return {
    group: null,
    needsReview: true,
    reason: `Unrecognized organization classification (type=${item.type}, kind=${kind || "none"})`,
  };
}

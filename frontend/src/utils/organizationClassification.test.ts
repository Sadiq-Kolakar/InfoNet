import { describe, expect, it } from "vitest";
import type { EntitySummary } from "../api/types";
import { classifyOrganization } from "./organizationClassification";

function makeOrg(
  id: string,
  name: string,
  type: EntitySummary["type"],
  organizationKind: string,
  category: string,
): EntitySummary {
  return {
    id,
    type,
    name,
    attributes: {
      organization_kind: organizationKind,
      category,
    },
    missing_fields: [],
    status: { raw: {}, display_codes: [] },
    provenance: {},
  };
}

describe("classifyOrganization", () => {
  it("classifies regular clubs, professional chapters, and independent student organizations distinctly", () => {
    expect(
      classifyOrganization(
        makeOrg(
          "sit_org_robotics_club",
          "Robotics club",
          "Club",
          "club",
          "technical_club",
        ),
      ).group,
    ).toBe("club");

    expect(
      classifyOrganization(
        makeOrg(
          "sit_org_csi_student_chapter",
          "CSI Student Chapter",
          "Club",
          "professional_student_chapter",
          "student_chapter",
        ),
      ).group,
    ).toBe("professional_chapter");

    expect(
      classifyOrganization(
        makeOrg(
          "sit_org_national_service_scheme_nss",
          "National Service Scheme (NSS)",
          "StudentOrganization",
          "student_organization",
          "independent_student_organization",
        ),
      ).group,
    ).toBe("independent_student_organization");
  });

  it("flags unknown organization_kind for review instead of guessing", () => {
    const result = classifyOrganization(
      makeOrg("sit_org_unknown", "Unknown Group", "Club", "", ""),
    );
    expect(result.needsReview).toBe(true);
    expect(result.group).toBeNull();
  });
});

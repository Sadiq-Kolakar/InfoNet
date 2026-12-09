import {
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
} from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import type { EntitySummary, SummaryResponse } from "./api/types";

const summary: SummaryResponse = {
  department: {
    id: "DEPT-1",
    name: "Computer Science & Engineering",
    description: "Department description from the live API.",
    source_url: "https://sit.ac.in/",
    counts: { people: 59, laboratories: 14, programs: 7, facilities: 0, specializations: 0 },
  },
  institution: {
    id: "INST-000001",
    name: "Siddaganga Institute of Technology",
    description: "Institution description from the live API.",
    source_url: "https://sit.ac.in/institution",
  },
  departments: [{
    id: "DEPT-1",
    name: "Computer Science & Engineering",
    description: "Department description from the live API.",
    source_url: "https://sit.ac.in/",
    counts: { people: 59, laboratories: 14, programs: 7, facilities: 0, specializations: 0 },
  }],
  counts_scope: "institution_wide",
  department_count: 1,
  counts: {
    people: 59,
    faculty: 47,
    support_staff: 12,
    laboratories: 14,
    facilities: 0,
    programs: 7,
    clubs: 0,
    student_organizations: 0,
    events: 0,
    specializations: 0,
    relationships: 81,
  },
  data_status: {
    relationships_total: 81,
    relationships_inferred: 80,
    relationships_needing_review: 80,
    relationships_user_confirmed: 1,
    unverified_claims: 1,
    conflicts: 1,
    open_data_quality_items: 5,
  },
};
const person: EntitySummary = {
  id: "PERSON-1",
  type: "Person",
  name: "Dr. R Sumathi",
  attributes: { role_title: "Professor & HOD", person_category: "Professor" },
  missing_fields: [],
  status: {
    raw: { extraction_status: "derived_from_saved_snapshot_needs_review" },
    display_codes: ["source_stated_needs_review"],
  },
  provenance: {
    source_url: "https://sit.ac.in/example",
    source_section: "faculty",
  },
};
const program: EntitySummary = {
  id: "PROGRAM-1",
  type: "Program",
  name: "B.E. Computer Science and Engineering (Evening Program for Working Professionals)",
  attributes: {
    level: "UG",
    duration: "3 years",
    conflict_group: "PROG-CONFLICT-001",
  },
  missing_fields: [],
  status: {
    raw: { extraction_status: "derived_from_saved_snapshot_needs_review" },
    display_codes: ["source_stated_needs_review"],
  },
  provenance: {},
  conflict: { status_code: "unresolved_conflict" },
};

const mocks = vi.hoisted(() => ({
  api: {
    health: vi.fn(),
    summary: vi.fn(),
    dataQuality: vi.fn(),
    people: vi.fn(),
    laboratories: vi.fn(),
    programs: vi.fn(),
    directory: vi.fn(),
    about: vi.fn(),
    graph: vi.fn(),
    entity: vi.fn(),
  },
}));
vi.mock("./api/client", () => ({
  api: mocks.api,
  getErrorMessage: (error: unknown) =>
    error instanceof Error ? error.message : "Request failed",
}));

describe("INFONET application", () => {
  beforeEach(() => {
    localStorage.removeItem("infonet-theme");
    window.history.replaceState({}, "", "/");
    mocks.api.health.mockResolvedValue({
      api: "up",
      database: "up",
      data_loaded: true,
    });
    mocks.api.summary.mockResolvedValue(summary);
    mocks.api.dataQuality.mockResolvedValue({ items: [], total: 0 });
    mocks.api.people.mockResolvedValue({
      items: [person],
      total: 1,
      limit: 12,
      offset: 0,
      facets: {},
    });
    mocks.api.laboratories.mockResolvedValue({
      items: [],
      total: 0,
      limit: 12,
      offset: 0,
      facets: {},
    });
    mocks.api.programs.mockResolvedValue({
      items: [program],
      total: 1,
      limit: 12,
      offset: 0,
      facets: {},
    });
    mocks.api.directory.mockResolvedValue({
      items: [],
      total: 0,
      limit: 100,
      offset: 0,
      facets: {},
    });
    mocks.api.about.mockResolvedValue({
      scope: {
        institution: "SIT",
        department: "CSE",
        scope: "CSE-only MVP",
        language: "English only",
        access_mode: "Read-only",
        data_source: "Normalized dataset",
      },
      pipeline_run: null,
      known_limitations: [],
    });
    mocks.api.graph.mockResolvedValue({
      nodes: [],
      edges: [],
      meta: { node_count: 0, edge_count: 0, relationship_types: [] },
    });
  });
  afterEach(() => {
    cleanup();
    vi.clearAllMocks();
  });

  it("renders SIT institutional overview and removes verification badges and excluded sections", async () => {
    render(<App />);
    expect(
      await screen.findByRole("heading", {
        name: "Siddaganga Institute of Technology",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("Institutional Directories")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Academic Calendar" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Quick Links")).toBeInTheDocument();
    expect(screen.queryByText(/Departments in INFONET/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Unverified source claim/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/User-confirmed · not independently verified/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Data Quality/i })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: /View institution source/ })).toHaveAttribute(
      "href",
      "https://sit.ac.in/institution",
    );
    expect(mocks.api.summary).toHaveBeenCalled();
  });

  it("falls back to official SIT name when institution metadata is absent", async () => {
    mocks.api.summary.mockResolvedValue({
      ...summary,
      institution: null,
      department: null,
      departments: [
        { ...summary.departments[0], id: "DEPT-A", name: "ECE" },
        { ...summary.departments[0], id: "DEPT-B", name: "ISE" },
      ],
      department_count: 2,
    });
    render(<App />);
    expect(await screen.findByRole("heading", { level: 1, name: "Siddaganga Institute of Technology, Tumakuru" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { level: 1, name: "ECE" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /View institution source/ })).not.toBeInTheDocument();
  });

  it("keeps conflicting program records visibly unresolved", async () => {
    render(<App />);
    fireEvent.click(await screen.findByRole("link", { name: /^Programs/ }));
    expect(
      await screen.findByText(/Conflicting records are preserved/),
    ).toBeInTheDocument();
    expect(
      screen.getAllByText(/Conflict · both records retained/).length,
    ).toBeGreaterThan(0);
    expect(
      screen.getAllByText(/Evening Program for Working Professionals/).length,
    ).toBeGreaterThan(0);
  });

  it("renders people from the API and submits debounced search", async () => {
    render(<App />);
    fireEvent.click(await screen.findByRole("link", { name: /^People/ }));
    expect((await screen.findAllByText("Dr. R Sumathi")).length).toBeGreaterThan(0);
    fireEvent.change(screen.getByRole("textbox", { name: "Search people" }), {
      target: { value: "Sumathi" },
    });
    await waitFor(
      () =>
        expect(mocks.api.people).toHaveBeenCalledWith(
          expect.objectContaining({ q: "Sumathi" }),
          expect.any(AbortSignal),
        ),
      { timeout: 2000 },
    );
  });

  it("shows role, directory and person categories from their own API fields", async () => {
    window.history.replaceState({}, "", "/entities/PERSON-1");
    mocks.api.entity.mockResolvedValue({
      entity: {
        ...person,
        attributes: {
          role_title: "Assistant Professor",
          directory_category: "Assistant Professors",
          person_category: null,
        },
      },
      status: person.status,
      provenance: {},
      related: {},
      observations: [],
      notes: [{ id: "N-1", kind: "pipeline_gap", origin: "project_note", text: "PROJECT NOTE · provenance gap", quotes: [], source_refs: [] }],
    });
    render(<App />);
    expect(await screen.findByRole("heading", { name: "Dr. R Sumathi" })).toBeInTheDocument();
    expect(screen.getByText("Role Title").parentElement).toHaveTextContent("Assistant Professor");
    expect(screen.getByText("Directory Category").parentElement).toHaveTextContent("Assistant Professors");
    expect(screen.getByText("Person Category").parentElement).toHaveTextContent("Not available");
    expect(screen.queryByText(/PROJECT NOTE · provenance gap/)).not.toBeInTheDocument();
  });

  it("offers an honest timetable state without asserting schedules", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Timetable" }));
    expect(await screen.findByText("No timetable data available")).toBeInTheDocument();
    expect(screen.queryByText(/No schedule entries are shown/)).toBeInTheDocument();
  });

  it("renders monthly SIMS academic calendar with month nav, multi-day spans, overlapping events, category filters, and date details", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Academic Calendar" }));

    expect(
      await screen.findByRole("heading", { name: "November 2026" }),
    ).toBeInTheDocument();

    // Calendar Range & Page Metadata rows must not appear as ordinary events
    expect(screen.queryByText(/Last Updated On: 29\/11\/2026 \(dashboard\)/)).not.toBeInTheDocument();

    // Multi-day event appears across Nov 13 and Nov 14
    expect(screen.getAllByText(/\[1\/2\] SPANDANA - Kannada Cultural Programme/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/\[2\/2\] SPANDANA - Kannada Cultural Programme/).length).toBeGreaterThan(0);

    // Click Nov 21 (which has overlapping ARAS CS/IS/AD/CV/CI and RACHANA)
    fireEvent.click(screen.getByRole("button", { name: /21 Nov 2026/ }));
    expect(screen.getAllByText(/ARAS for V Semester \(Phase II\) \(CS, IS, AD, CV, CI\)/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/RACHANA - Dept\. of Architecture/).length).toBeGreaterThan(0);
    expect(screen.getByText(/19 Nov 2026 – 21 Nov 2026 \(3 days\)/)).toBeInTheDocument();

    // Filter by Cultural Events -> RACHANA stays, ARAS disappears
    fireEvent.click(screen.getByRole("button", { name: "Cultural Events" }));
    expect(screen.getAllByText(/RACHANA - Dept\. of Architecture/).length).toBeGreaterThan(0);
    expect(screen.queryByText(/ARAS for V Semester \(Phase II\) \(CS, IS, AD, CV, CI\)/)).not.toBeInTheDocument();

    // Reset via All
    fireEvent.click(screen.getByRole("button", { name: /^All \(/ }));

    // Month navigation -> Previous to October 2026, Next back to November 2026, Next to December 2026
    fireEvent.click(screen.getByRole("button", { name: "Previous month" }));
    expect(screen.getByRole("heading", { name: "October 2026" })).toBeInTheDocument();
    expect(screen.getAllByText(/Mahatma Gandhi Jayanti/).length).toBeGreaterThan(0);

    fireEvent.click(screen.getByRole("button", { name: "Next month" }));
    expect(screen.getByRole("heading", { name: "November 2026" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Today" }));
    expect(screen.getByRole("heading", { name: "November 2026" })).toBeInTheDocument();
  });

  it("offers an honest clubs & organizations unavailable state when empty", async () => {
    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clubs & Organizations" }));
    expect(await screen.findByText(/Club and student organization information isn’t available in INFONET yet/i)).toBeInTheDocument();
  });

  it("displays organizations with Club/Chapter/StudentOrganization distinction, filtering, debounced search, and navigation", async () => {
    const sampleOrgs: EntitySummary[] = [
      {
        id: "sit_org_robotics_club",
        type: "Club",
        name: "Robotics club",
        attributes: {
          organization_kind: "club",
          category: "technical_club",
          short_description: "Official robotics club of SIT.",
          operational_status: "unknown",
        },
        missing_fields: [],
        status: { raw: {}, display_codes: ["source_stated_needs_review"] },
        provenance: { source_url: "https://sit.ac.in/clubs/" },
      },
      {
        id: "sit_org_igbc_student_chapter",
        type: "Club",
        name: "IGBC Student Chapter",
        attributes: {
          organization_kind: "professional_student_chapter",
          category: "student_chapter",
          operational_status: "unknown",
        },
        missing_fields: [],
        status: { raw: {}, display_codes: ["source_stated_needs_review"] },
        provenance: { source_url: "https://sit.ac.in/clubs/" },
      },
      {
        id: "sit_org_script_ink",
        type: "Club",
        name: "Script Ink",
        attributes: {
          organization_kind: "club",
          category: "multiple_categories_pending_review",
          operational_status: "unknown",
        },
        missing_fields: [],
        status: { raw: {}, display_codes: ["source_stated_needs_review"] },
        provenance: { source_url: "https://sit.ac.in/clubs/" },
      },
      {
        id: "sit_org_national_service_scheme_nss",
        type: "StudentOrganization",
        name: "National Service Scheme (NSS)",
        attributes: {
          organization_kind: "student_organization",
          category: "independent_student_organization",
          short_description: "Community service and nation-building.",
          operational_status: "unknown",
        },
        missing_fields: [],
        status: { raw: {}, display_codes: ["source_stated_needs_review"] },
        provenance: { source_url: "https://sit.ac.in/campus/" },
      },
      {
        id: "sit_org_national_cadet_corps_ncc",
        type: "StudentOrganization",
        name: "National Cadet Corps (NCC)",
        attributes: {
          organization_kind: "student_organization",
          category: "independent_student_organization",
          short_description: "Discipline and leadership.",
          operational_status: "unknown",
        },
        missing_fields: [],
        status: { raw: {}, display_codes: ["source_stated_needs_review"] },
        provenance: { source_url: "https://sit.ac.in/campus/" },
      },
    ];
    mocks.api.directory.mockResolvedValue({
      items: sampleOrgs,
      total: 40,
      limit: 100,
      offset: 0,
      facets: {},
    });

    render(<App />);
    fireEvent.click(screen.getByRole("link", { name: "Clubs & Organizations" }));

    expect((await screen.findAllByText("Robotics club")).length).toBeGreaterThan(0);
    const clubsHeading = screen.getByRole("heading", { name: "Clubs" });
    const chaptersHeading = screen.getByRole("heading", {
      name: "Professional Student Chapters",
    });
    const independentOrgHeading = screen.getByRole("heading", {
      name: "Independent Student Organizations",
    });
    expect(clubsHeading).toBeInTheDocument();
    expect(chaptersHeading).toBeInTheDocument();
    expect(independentOrgHeading).toBeInTheDocument();

    const clubsSection = clubsHeading.closest("section");
    const chaptersSection = chaptersHeading.closest("section");
    const independentOrgSection = independentOrgHeading.closest("section");

    expect(clubsSection).toHaveTextContent("2 entities");
    expect(clubsSection).toHaveTextContent("Robotics club");
    expect(clubsSection).toHaveTextContent("Script Ink");
    expect(clubsSection).not.toHaveTextContent("IGBC Student Chapter");
    expect(clubsSection).not.toHaveTextContent("National Service Scheme (NSS)");

    expect(chaptersSection).toHaveTextContent("1 entity");
    expect(chaptersSection).toHaveTextContent("IGBC Student Chapter");
    expect(chaptersSection).not.toHaveTextContent("Robotics club");
    expect(chaptersSection).not.toHaveTextContent("National Cadet Corps (NCC)");

    expect(independentOrgSection).toHaveTextContent("2 entities");
    expect(independentOrgSection).toHaveTextContent("National Service Scheme (NSS)");
    expect(independentOrgSection).toHaveTextContent("National Cadet Corps (NCC)");
    expect(independentOrgSection).not.toHaveTextContent("Robotics club");
    expect(independentOrgSection).not.toHaveTextContent("IGBC Student Chapter");
    expect(screen.getAllByText("National Service Scheme (NSS)").length).toBeGreaterThan(0);
    expect(screen.getAllByText("National Cadet Corps (NCC)").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Script Ink").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Multiple categories (pending review)").length).toBeGreaterThan(0);
    expect(screen.queryByText("Community service and nation-building.")).not.toBeInTheDocument();
    expect(screen.queryByText("Discipline and leadership.")).not.toBeInTheDocument();
    expect(screen.queryByText(/\bActive\b/)).not.toBeInTheDocument();

    // Filter by StudentOrganization kind -> shows NSS and NCC, hides Robotics club
    fireEvent.change(screen.getByLabelText("Filter by organization kind"), {
      target: { value: "student_organization" },
    });
    expect(screen.getAllByText("National Service Scheme (NSS)").length).toBeGreaterThan(0);
    expect(screen.queryByText("Robotics club")).not.toBeInTheDocument();

    // Clear filters
    fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
    expect(screen.getAllByText("Robotics club").length).toBeGreaterThan(0);

    // Link points to entity detail route
    const roboticsLink = screen.getAllByRole("link", { name: "Robotics club" })[0];
    expect(roboticsLink).toHaveAttribute("href", "/entities/sit_org_robotics_club");

    // Debounced search calls API directory endpoint
    fireEvent.change(screen.getByRole("textbox", { name: "Search clubs and organizations" }), {
      target: { value: "Robotics" },
    });
    await waitFor(
      () =>
        expect(mocks.api.directory).toHaveBeenCalledWith(
          "Organization",
          expect.objectContaining({ q: "Robotics", limit: 100 }),
          expect.any(AbortSignal),
        ),
      { timeout: 2000 },
    );
  });

  it("supports progressive graph exploration, search focus, expand/collapse, and full-graph mode", async () => {
    mocks.api.graph.mockResolvedValue({
      nodes: [
        { data: { id: "INST-000001", label: "Siddaganga Institute of Technology", type: "Institution", status_codes: ["not_recorded"] } },
        { data: { id: "DEPT-1", label: "Computer Science & Engineering", type: "Department", status_codes: ["not_recorded"] } },
        { data: { id: "sit_org_robotics_club", label: "Robotics club", type: "Club", status_codes: ["source_stated_needs_review"] } },
        { data: { id: "evt_corsit_roboexpo", label: "RoboExpo", type: "Event", status_codes: ["source_stated_needs_review"] } },
        { data: { id: "sit_org_nss", label: "National Service Scheme (NSS)", type: "StudentOrganization", status_codes: ["source_stated_needs_review"] } },
      ],
      edges: [
        { data: { id: "REL-1", source: "INST-000001", target: "DEPT-1", type: "INSTITUTION_HAS_DEPARTMENT", status_code: "source_stated_needs_review" } },
        { data: { id: "REL-2", source: "INST-000001", target: "sit_org_robotics_club", type: "INSTITUTION_HAS_CLUB", status_code: "source_stated_needs_review" } },
        { data: { id: "REL-3", source: "sit_org_robotics_club", target: "evt_corsit_roboexpo", type: "CLUB_ORGANIZES_EVENT", status_code: "source_stated_needs_review" } },
        { data: { id: "REL-4", source: "INST-000001", target: "sit_org_nss", type: "INSTITUTION_HAS_STUDENT_ORGANIZATION", status_code: "source_stated_needs_review" } },
      ],
      meta: {
        node_count: 5,
        edge_count: 4,
        relationship_types: [
          "INSTITUTION_HAS_DEPARTMENT",
          "INSTITUTION_HAS_CLUB",
          "CLUB_ORGANIZES_EVENT",
          "INSTITUTION_HAS_STUDENT_ORGANIZATION",
        ],
      },
    });

    render(<App />);
    fireEvent.click(screen.getAllByRole("link", { name: "Knowledge Graph" })[0]);

    // Initially in Explore mode: only seed Institution + Department visible (2 of 5)
    expect(await screen.findByText(/Explore mode: 2 of 5 entities visible/)).toBeInTheDocument();

    // Search & focus Robotics club -> expands its connections (Robotics club, Institution, RoboExpo = 3 of 5)
    fireEvent.change(screen.getByRole("textbox", { name: "Search graph entities" }), {
      target: { value: "Robotics" },
    });
    const matchBtn = await screen.findByRole("button", { name: /Robotics club/ });
    fireEvent.click(matchBtn);

    expect(screen.getByText(/Explore mode: 3 of 5 entities visible \(1 expanded\)/)).toBeInTheDocument();
    expect(screen.getByText(/Connected entities \(2\)/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open entity details" })).toHaveAttribute(
      "href",
      "/entities/sit_org_robotics_club",
    );

    // Collapse connections
    fireEvent.click(screen.getByRole("button", { name: "Collapse connections" }));
    expect(screen.getByText(/Explore mode: 2 of 5 entities visible \(0 expanded\)/)).toBeInTheDocument();

    // Switch to Full graph -> all 5 entities visible
    fireEvent.click(screen.getByRole("button", { name: "Full graph" }));
    expect(screen.getByText(/Full graph: 5 of 5 entities visible/)).toBeInTheDocument();
  });

  it("persists explicit color theme choices", async () => {
    render(<App />);
    fireEvent.change(screen.getByLabelText("Color theme"), { target: { value: "dark" } });
    await waitFor(() => expect(document.documentElement.dataset.theme).toBe("dark"));
    expect(localStorage.getItem("infonet-theme")).toBe("dark");
  });

  it("hides description fields on Club and StudentOrganization detail pages without affecting Department pages", async () => {
    window.history.pushState({}, "", "/entities/sit_org_robotics_club");
    mocks.api.entity.mockResolvedValue({
      entity: {
        id: "sit_org_robotics_club",
        type: "Club",
        name: "Robotics club",
        attributes: {
          organization_kind: "club",
          category: "technical_club",
          short_description: "SIT official robotics club.",
          detailed_description: "Detailed robotics club description.",
          description: "Fallback robotics description.",
        },
        missing_fields: [],
        absent_attributes: [],
      },
      status: { raw: {}, display_codes: ["not_recorded"] },
      provenance: { source_url: "https://sit.ac.in/clubs/" },
      related: {},
      observations: [],
      notes: [],
    });

    const { unmount } = render(<App />);
    expect(
      await screen.findByRole("heading", { name: "Robotics club" }),
    ).toBeInTheDocument();
    expect(screen.getByText("technical_club")).toBeInTheDocument();
    expect(screen.queryByText("SIT official robotics club.")).not.toBeInTheDocument();
    expect(
      screen.queryByText("Detailed robotics club description."),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText("Fallback robotics description."),
    ).not.toBeInTheDocument();
    unmount();

    window.history.pushState({}, "", "/entities/DEPT-CSE");
    mocks.api.entity.mockResolvedValue({
      entity: {
        id: "DEPT-CSE",
        type: "Department",
        name: "Computer Science and Engineering",
        attributes: {
          description: "Department of Computer Science and Engineering.",
        },
        missing_fields: [],
        absent_attributes: [],
      },
      status: { raw: {}, display_codes: ["source_stated_needs_review"] },
      provenance: { source_url: "https://sit.ac.in/cse/" },
      related: {},
      observations: [],
      notes: [],
    });

    render(<App />);
    expect(
      await screen.findByRole("heading", {
        name: "Computer Science and Engineering",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Department of Computer Science and Engineering."),
    ).toBeInTheDocument();
  });
});

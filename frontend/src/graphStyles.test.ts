import { describe, expect, it } from "vitest";
import { CONFIRMED_EDGE_SELECTOR, GRAPH_NODE_STYLE_TOKENS } from "./graphStyles";
import { readFileSync } from "node:fs";

describe("knowledge graph style contract", () => {
  it("provides defined, distinct fill and border tokens for every entity type", () => {
    const css = readFileSync("src/index.css", "utf8");
    const tokenPairs = Object.values(GRAPH_NODE_STYLE_TOKENS);

    expect(Object.keys(GRAPH_NODE_STYLE_TOKENS)).toEqual(
      expect.arrayContaining([
        "Institution", "Department", "Person", "Laboratory", "Facility", "Program",
        "Club", "StudentOrganization", "Event", "Specialization", "Entity",
      ]),
    );
    for (const { fill, border } of tokenPairs) {
      expect(css).toContain(`${fill}:`);
      expect(css).toContain(`${border}:`);
    }
    expect(new Set(tokenPairs.map(({ fill }) => fill)).size).toBe(tokenPairs.length);
  });

  it("keeps user-confirmed relationships on a dedicated graph style selector", () => {
    expect(CONFIRMED_EDGE_SELECTOR).toBe(
      'edge[status_code = "user_confirmed_assertion"]',
    );
  });
});

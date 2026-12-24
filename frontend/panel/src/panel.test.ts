import { describe, expect, it } from "vitest";
import { resolveInitialPanelRoute } from "@faserf/ha-ui";
import { formatDataMb, formatEur } from "./views/modern-view";

describe("ha-drillisch", () => {
  it("resolves initial panel route", () => {
    expect(resolveInitialPanelRoute({ startTab: "overview" }, "")).toEqual({
      tab: "overview",
      sysTab: "config",
    });
  });

  it("formats data volume and currency safely", () => {
    expect(formatDataMb(null)).toBe("—");
    expect(formatDataMb(Number.NaN)).toBe("—");
    expect(formatDataMb(1024)).toMatch(/1(\.0)?\s?GB|1,0\s?GB/i);
    expect(formatEur(null)).toBe("—");
    expect(formatEur(12.5)).toMatch(/12[.,]50/);
  });
});

import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { waitFor } from "@testing-library/react";
import DashboardPage from "@/app/page";

describe("dashboard application", () => {
  afterEach(() => vi.restoreAllMocks());

  it("renders the approved overview dashboard", () => {
    render(<DashboardPage />);
    expect(screen.getByRole("heading", { name: "Situation Overview" })).toBeInTheDocument();
    expect(screen.getByText("Incident Situation Map")).toBeInTheDocument();
    expect(screen.getByText("Multi-Agent System Status")).toBeInTheDocument();
  });

  it("shows live incident, resource, risk, and map data", async () => {
    vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
      const path = String(input);
      const body = path.includes("/risk-assessment/incidents")
        ? [{ incident_id: 7, risk_score: 95, risk_level: "Critical", assessment_status: "Complete", limitations: [] }]
        : path.endsWith("/incidents")
        ? [{ id: 7, location: "Ragama", disaster_type: "Flood", affected_population: 1200, medical_needs: 50, vulnerable_people: 200, status: "Open", risk_score: 95, priority_level: "Critical" }]
        : path.endsWith("/resources")
          ? [{ id: 1, name: "Rescue Team", district_name: "Gampaha", total_quantity: 4, available_quantity: 3, allocated_quantity: 1 }]
          : [];
      return new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });
    }));
    render(<DashboardPage />);
    await waitFor(() => expect(screen.getByText("1,200")).toBeInTheDocument());
    expect(screen.getByText("Ragama")).toBeInTheDocument();
    expect(screen.getByText("Rescue Team")).toBeInTheDocument();
    expect(screen.getByText("1 / 4")).toBeInTheDocument();
    expect(screen.getAllByText("Critical").length).toBeGreaterThan(0);
    expect(screen.getByText("LIVE DATA")).toBeInTheDocument();
  });
});

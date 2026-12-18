import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ResourceManagement } from "@/components/resources/resource-management";

const resource = { id: 1, name: "Remote boats", resource_type: "Boats", district_id: 2, district_name: "Remote", total_quantity: 3, available_quantity: 3, allocated_quantity: 0, status: "Available" };
const incident = { id: 7, title: "Flood at Local", district_id: 1, severity: "High" };
const recommendation = { incident_id: 7, incident_title: incident.title, destination_district: "Local", risk_score: 72, risk_level: "High", assessment_status: "Complete", assessment_source: "fallback", priority_rank: 1, decision_reason: "Agent 2 ranked this incident #1 among 2 eligible incidents.", recommendation_only: true, requirements: [{ resource_type: "Boats", required_quantity: 2, local_available_quantity: 0, local_recommendations: [], backup_recommendations: [{ resource_id: 1, resource_name: resource.name, source_district_id: 2, source_district: "Remote", quantity: 2 }], already_allocated_quantity: 0, higher_priority_incidents: [], remaining_shortage: 0, explanation: "Flood incidents require boats." }] };
const otherIncident = { ...incident, id: 8, title: "Flood at Coast" };
const deferredRecommendation = {
  ...recommendation,
  incident_id: otherIncident.id,
  incident_title: otherIncident.title,
  priority_rank: 2,
  decision_reason: "Agent 2 ranked this incident #2 among 2 eligible incidents.",
  requirements: [{
    ...recommendation.requirements[0], remaining_shortage: 2, backup_recommendations: [],
    higher_priority_incidents: ["#1 Flood at Local (1)"],
  }],
};

describe("resource allocation UI", () => {
  it("shows a recommendation and confirms it explicitly", async () => {
    const fetchMock = vi.fn(async (url: string, options?: RequestInit) => {
      if (url.endsWith("/resources")) return new Response(JSON.stringify([resource]), { status: 200 });
      if (url.endsWith("/incidents")) return new Response(JSON.stringify([incident]), { status: 200 });
      if (url.includes("/recommendations/7")) return new Response(JSON.stringify(recommendation), { status: 200 });
      if (url.includes("/allocations/7")) return new Response(JSON.stringify([]), { status: 200 });
      if (url.endsWith("/resource-allocation/confirm")) return new Response(JSON.stringify([{ id: 3, incident_id: 7, resource_id: 1, resource_type: "Boats", source_district: "Remote", destination_district: "Local", quantity: 2, allocation_status: "Allocated" }]), { status: 201 });
      return new Response(JSON.stringify([]), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<ResourceManagement />);
    await waitFor(() => expect(screen.getByText("Remote boats")).toBeInTheDocument());
    fireEvent.click(screen.getByRole("button", { name: "Generate recommendation" }));
    await waitFor(() => expect(screen.getByText(/Backup: 2 from Remote/)).toBeInTheDocument());
    expect(screen.getByText("Agent 2 → Agent 3 decision")).toBeInTheDocument();
    expect(screen.getByText(/ranked this incident #1/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Confirm recommended allocation" }));
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("inventory quantities were updated safely"));
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining("/resource-allocation/confirm"), expect.objectContaining({ method: "POST" }));
  });

  it("explains why the lower-ranked incident has no boat and clears the old plan on selection", async () => {
    const fetchMock = vi.fn(async (url: string) => {
      if (url.endsWith("/resources")) return Response.json([resource]);
      if (url.endsWith("/incidents")) return Response.json([incident, otherIncident]);
      if (url.endsWith("/recommendations/7")) return Response.json(recommendation);
      if (url.endsWith("/recommendations/8")) return Response.json(deferredRecommendation);
      return Response.json([]);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<ResourceManagement />);
    await screen.findByText("Remote boats");
    const generateButton = screen.getByRole("button", { name: "Generate recommendation" });
    fireEvent.click(generateButton);
    await screen.findByText(/ranked this incident #1/);
    fireEvent.change(screen.getByRole("combobox", { name: "Incident for allocation" }), { target: { value: "8" } });
    expect(screen.queryByRole("button", { name: "Confirm recommended allocation" })).not.toBeInTheDocument();
    fireEvent.click(generateButton);
    expect(await screen.findByText(/ranked this incident #2/)).toBeInTheDocument();
    expect(screen.getByText("Planned first for higher priorities: #1 Flood at Local (1).")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Confirm recommended allocation" })).toBeDisabled();
  });
});

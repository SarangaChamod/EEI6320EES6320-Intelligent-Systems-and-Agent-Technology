import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ResourceManagement } from "@/components/resources/resource-management";

const resource = { id: 1, name: "Remote boats", resource_type: "Boats", district_id: 2, district_name: "Remote", total_quantity: 3, available_quantity: 3, allocated_quantity: 0, status: "Available" };
const incident = { id: 7, title: "Flood at Local", district_id: 1, severity: "High" };
const recommendation = { incident_id: 7, incident_title: incident.title, destination_district: "Local", risk_score: 72, risk_level: "High", assessment_status: "Complete", recommendation_only: true, requirements: [{ resource_type: "Boats", required_quantity: 2, local_available_quantity: 0, local_recommendations: [], backup_recommendations: [{ resource_id: 1, resource_name: resource.name, source_district_id: 2, source_district: "Remote", quantity: 2 }], remaining_shortage: 0, explanation: "Flood incidents require boats." }] };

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
    fireEvent.click(screen.getByRole("button", { name: "Confirm recommended allocation" }));
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("inventory quantities were updated safely"));
    expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining("/resource-allocation/confirm"), expect.objectContaining({ method: "POST" }));
  });
});

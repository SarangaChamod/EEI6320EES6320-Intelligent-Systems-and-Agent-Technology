import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { IncidentManagement } from "@/components/incidents/incident-management";

const district = { id: 1, name: "Gampaha", province: "Western" };
const incident = { id: 7, title: "Flood incident at Ragama", disaster_type: "Flood", district_id: 1, location: "Ragama", description: "Roads are flooded", affected_population: 350, severity: "High" as const, medical_needs: 4, vulnerable_people: 12, status: "Open", risk_score: 57, priority_level: "Medium", reported_at: "2026-12-12T10:00:00Z", created_at: "2026-12-12T10:00:00Z", updated_at: "2026-12-12T10:00:00Z" };

function mockFetch(incidents: unknown[] = [incident]) {
  vi.stubGlobal("fetch", vi.fn((url: string) => Promise.resolve({ ok: true, status: 200, json: async () => url.endsWith("/districts") ? [district] : incidents })));
}

describe("incident management", () => {
  it("renders incidents returned by the API", async () => {
    mockFetch();
    render(<IncidentManagement />);
    expect(await screen.findByText("Ragama")).toBeInTheDocument();
    expect(screen.getByText("Gampaha")).toBeInTheDocument();
  });

  it("shows an empty state and validates required create fields", async () => {
    mockFetch([]);
    render(<IncidentManagement />);
    expect(await screen.findByText("No incidents reported yet.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /add incident/i }));
    expect(screen.getByRole("heading", { name: "Add new incident" })).toBeInTheDocument();
    expect(screen.getByLabelText("Location *")).toBeRequired();
    expect(screen.getByLabelText("Affected population *")).toBeRequired();
    expect(screen.getByText("Select district")).toBeInTheDocument();
  });

  it("analyzes a report, shows the fallback source, and saves reviewed fields", async () => {
    const created = { ...incident, id: 8, location: "Kelaniya", affected_population: 250, medical_needs: 5, vulnerable_people: 20 };
    const fetchMock = vi.fn((url: string, options?: RequestInit) => {
      if (url.endsWith("/monitoring/analyze")) return Promise.resolve({ ok: true, status: 200, json: async () => ({ original_report: "Flood in Kelaniya", source: "fallback", message: "Controlled fallback used", extraction: { disaster_type: "Flood", location: "Kelaniya", district: "Gampaha", affected_population: 250, severity_indicators: ["severe"], medical_needs: 5, vulnerable_people: 20, observations: ["Houses are underwater."], assumptions: [] } }) });
      if (options?.method === "POST") return Promise.resolve({ ok: true, status: 201, json: async () => created });
      return Promise.resolve({ ok: true, status: 200, json: async () => url.endsWith("/districts") ? [district] : [] });
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<IncidentManagement />);
    expect(await screen.findByText("No incidents reported yet.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /add incident/i }));
    fireEvent.change(screen.getByLabelText("Natural-language report"), { target: { value: "A severe flood in Kelaniya affected 250 people." } });
    fireEvent.click(screen.getByRole("button", { name: /analyze report/i }));
    expect(await screen.findByText(/Source:/i)).toBeInTheDocument();
    expect(screen.getByText(/Controlled fallback used/)).toBeInTheDocument();
    expect(screen.getByLabelText("Location *")).toHaveValue("Kelaniya");
    fireEvent.click(screen.getByRole("button", { name: /save incident/i }));
    expect(await screen.findByText("Incident created successfully.")).toBeInTheDocument();
    const saveCall = fetchMock.mock.calls.find(([url, options]) => url.endsWith("/incidents") && options?.method === "POST");
    expect(JSON.parse(String(saveCall?.[1]?.body))).toMatchObject({ location: "Kelaniya", affected_population: 250, medical_needs: 5, vulnerable_people: 20 });
  });

  it("shows ranked risk assessments and explanations", async () => {
    const second = { ...incident, id: 8, title: "Critical landslide", disaster_type: "Landslide", location: "Kegalle", district_id: 1, severity: "Critical", affected_population: 1000 };
    vi.stubGlobal("fetch", vi.fn((url: string) => {
      if (url.endsWith("/districts")) return Promise.resolve({ ok: true, status: 200, json: async () => [district] });
      if (url.endsWith("/risk-assessment/incidents")) return Promise.resolve({ ok: true, status: 200, json: async () => [{ incident_id: 8, rank: 1, title: second.title, location: second.location, disaster_type: "Landslide", risk_score: 92, risk_level: "Critical", assessment_status: "Complete", factors: [{ name: "Severity", value: "Critical", points: 20, max_points: 20, explanation: "Critical contributes 20/20 simulation points.", available: true }], limitations: [] }, { incident_id: 7, rank: 2, title: incident.title, location: incident.location, disaster_type: "Flood", risk_score: 100, risk_level: "Critical", assessment_status: "Needs information", factors: [], limitations: ["Population is missing."] }] });
      return Promise.resolve({ ok: true, status: 200, json: async () => [incident, second] });
    }));
    render(<IncidentManagement />);
    expect(await screen.findByText("Critical · 92")).toBeInTheDocument();
    expect(screen.getByText("Kegalle")).toBeInTheDocument();
    expect(screen.getByText("Needs information")).toBeInTheDocument();
    fireEvent.click(screen.getAllByRole("button", { name: "View" })[0]);
    expect(await screen.findByText(/Critical contributes 20\/20/)).toBeInTheDocument();
  });
});

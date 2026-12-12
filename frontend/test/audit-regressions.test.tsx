import { useState } from "react";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import DashboardPage from "@/app/page";
import { IncidentManagement } from "@/components/incidents/incident-management";
import { Dialog } from "@/components/ui/dialog";
import { ApiError, apiRequest } from "@/lib/api";

const district = { id: 1, name: "QA District", province: "QA Province" };
const saved = { id: 7, title: "QA title", disaster_type: "Flood", district_id: 1, location: "QA saved", description: "", affected_population: 0, severity: "High", medical_needs: 0, vulnerable_people: 0, status: "Open", risk_score: 43, priority_level: "Medium", reported_at: "2026-12-12T07:00:00Z", created_at: "2026-12-12T07:00:00Z", updated_at: "2026-12-12T07:00:00Z" };
const response = (body: unknown, status = 200) => ({ ok: status < 400, status, json: async () => body });
const mockRead = (url: string) => response(url.endsWith("/districts") ? [district] : []);

describe("audit regression coverage", () => {
  it("normalizes server validation arrays into readable field errors", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => response({ detail: [{ loc: ["body", "location"], msg: "must not be blank" }] }, 422)));
    try { await apiRequest("/incidents", { method: "POST" }); throw new Error("Expected validation failure"); }
    catch (caught) {
      expect(caught).toBeInstanceOf(ApiError);
      expect((caught as ApiError).message).toBe("location: must not be blank");
      expect((caught as ApiError).fieldErrors.location).toBe("must not be blank");
    }
  });

  it("keeps focus inside a named modal and restores its opener", async () => {
    const user = userEvent.setup();
    function Harness() {
      const [open, setOpen] = useState(false);
      return <><button onClick={() => setOpen(true)}>Open QA dialog</button><Dialog title="QA dialog" open={open} onClose={() => setOpen(false)}><button onClick={() => setOpen(false)}>Close</button><input aria-label="QA input" /><button>Save</button></Dialog></>;
    }
    render(<Harness />);
    const opener = screen.getByRole("button", { name: "Open QA dialog" });
    await user.click(opener);
    const modal = screen.getByRole("dialog", { name: "QA dialog" });
    expect(modal).toContainElement(document.activeElement as HTMLElement);
    await user.tab({ shift: true });
    expect(screen.getByRole("button", { name: "Save" })).toHaveFocus();
    await user.tab();
    expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
    await user.click(opener);
    await user.click(screen.getByRole("dialog", { name: "QA dialog" }).parentElement!);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });

  it("distinguishes failed loading from an empty database and retries", async () => {
    let fail = true;
    vi.stubGlobal("fetch", vi.fn(async (url: string) => { if (fail) throw new Error("QA unavailable"); return mockRead(url); }));
    render(<IncidentManagement />);
    expect(await screen.findByRole("alert")).toHaveTextContent("QA unavailable");
    expect(screen.queryByText("No incidents reported yet.")).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add incident/i })).toBeDisabled();
    fail = false; fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findByText("No incidents reported yet.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /add incident/i })).toBeEnabled();
  });

  it("shows local whitespace and API field errors within the open form", async () => {
    const fetcher = vi.fn(async (url: string, init?: RequestInit) => init?.method === "POST" ? response({ detail: [{ loc: ["body", "location"], msg: "QA invalid location" }] }, 422) : mockRead(url));
    vi.stubGlobal("fetch", fetcher);
    render(<IncidentManagement />);
    await screen.findByText("No incidents reported yet.");
    fireEvent.click(screen.getByRole("button", { name: /add incident/i }));
    const modal = screen.getByRole("dialog", { name: "Add new incident" });
    fireEvent.change(within(modal).getByRole("textbox", { name: "Location *" }), { target: { value: "   " } });
    fireEvent.click(within(modal).getByRole("button", { name: "Save incident" }));
    expect(within(modal).getByRole("alert")).toHaveTextContent("Please correct");
    expect(within(modal).getByRole("textbox", { name: "Location *" })).toHaveAttribute("aria-invalid", "true");
    expect(fetcher.mock.calls.filter(([, init]) => init?.method === "POST")).toHaveLength(0);
    fireEvent.change(within(modal).getByRole("textbox", { name: "Location *" }), { target: { value: "QA location" } });
    fireEvent.click(within(modal).getByRole("button", { name: "Save incident" }));
    expect(await within(modal).findByRole("alert")).toHaveTextContent("location: QA invalid location");
    expect(screen.queryByText("[object Object]")).not.toBeInTheDocument();
  });

  it("routes the header New report into the persistent API workflow", async () => {
    const fetcher = vi.fn(async (url: string, init?: RequestInit) => init?.method === "POST" ? response(saved, 201) : mockRead(url));
    vi.stubGlobal("fetch", fetcher);
    render(<DashboardPage />);
    fireEvent.click(screen.getByRole("button", { name: "+ New report" }));
    const modal = await screen.findByRole("dialog", { name: "Add new incident" });
    fireEvent.change(within(modal).getByRole("textbox", { name: "Location *" }), { target: { value: "QA saved" } });
    fireEvent.click(within(modal).getByRole("button", { name: "Save incident" }));
    expect(await screen.findByText("Incident created successfully.")).toBeInTheDocument();
    expect(screen.getByText("QA saved")).toBeInTheDocument();
    const posts = fetcher.mock.calls.filter(([, init]) => init?.method === "POST");
    expect(posts).toHaveLength(1);
    expect(JSON.parse(String(posts[0][1]?.body))).toMatchObject({ district_id: 1, location: "QA saved" });
  });

  it("prevents duplicate submits while the first save is pending", async () => {
    let finish: (value: ReturnType<typeof response>) => void = () => {};
    const fetcher = vi.fn((url: string, init?: RequestInit) => init?.method === "POST" ? new Promise<ReturnType<typeof response>>((resolve) => { finish = resolve; }) : Promise.resolve(mockRead(url)));
    vi.stubGlobal("fetch", fetcher);
    render(<IncidentManagement />);
    await screen.findByText("No incidents reported yet.");
    fireEvent.click(screen.getByRole("button", { name: /add incident/i }));
    const modal = screen.getByRole("dialog");
    fireEvent.change(within(modal).getByRole("textbox", { name: "Location *" }), { target: { value: "QA saved" } });
    fireEvent.submit(modal.querySelector("form")!);
    fireEvent.submit(modal.querySelector("form")!);
    expect(within(modal).getByRole("button", { name: "Saving..." })).toBeDisabled();
    expect(fetcher.mock.calls.filter(([, init]) => init?.method === "POST")).toHaveLength(1);
    finish(response(saved, 201));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  });
});

import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import DashboardPage from "@/app/page";

describe("dashboard application", () => {
  it("renders the approved overview dashboard", () => {
    render(<DashboardPage />);
    expect(screen.getByRole("heading", { name: "Situation Overview" })).toBeInTheDocument();
    expect(screen.getByText("Incident Situation Map")).toBeInTheDocument();
    expect(screen.getByText("Multi-Agent System Status")).toBeInTheDocument();
  });
});

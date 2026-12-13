import type { Agent, Incident, RegionalResource, Resource } from "@/types";

export const initialIncidents: Incident[] = [
  { id: "INC-001", location: "Ragama", type: "Flood", people: 850, score: 94, priority: "Critical", status: "Response active", medical: 18, vulnerable: 120 },
  { id: "INC-002", location: "Kelaniya", type: "Flood", people: 620, score: 89, priority: "Critical", status: "Awaiting support", medical: 12, vulnerable: 95 },
  { id: "INC-003", location: "Gampaha", type: "Landslide", people: 410, score: 78, priority: "High", status: "Team assigned", medical: 6, vulnerable: 70 },
  { id: "INC-004", location: "Ja-Ela", type: "Flood", people: 280, score: 63, priority: "High", status: "Monitoring", medical: 3, vulnerable: 40 },
  { id: "INC-005", location: "Wattala", type: "Storm", people: 190, score: 48, priority: "Medium", status: "Monitoring", medical: 1, vulnerable: 22 },
];
export const initialResources: Resource[] = [
  { name: "Rescue teams", total: 18, deployed: 12, assignments: "Ragama, Kelaniya, Gampaha" }, { name: "Ambulances", total: 10, deployed: 6, assignments: "Ragama, Kelaniya" }, { name: "Rescue boats", total: 12, deployed: 8, assignments: "Ragama, Kelaniya, Ja-Ela" }, { name: "Medical units", total: 8, deployed: 3, assignments: "Ragama, Gampaha" },
];
export const initialRegionalResources: RegionalResource[] = [
  { district: "Colombo", teams: 5, ambulances: 3, boats: 2, medical: 2 }, { district: "Gampaha", teams: 3, ambulances: 2, boats: 4, medical: 1 }, { district: "Kalutara", teams: 4, ambulances: 2, boats: 3, medical: 2 }, { district: "Kegalle", teams: 3, ambulances: 1, boats: 1, medical: 1 }, { district: "Ratnapura", teams: 2, ambulances: 1, boats: 1, medical: 1 },
];
export const agents: Agent[] = [
  { name: "Disaster Monitoring Agent", role: "Report understanding & data extraction", icon: "⌕", method: "Gemini API + controlled fallback", task: "Extracts disaster type, location, affected population and urgent needs." },
  { name: "Risk Assessment Agent", role: "Risk scoring & prioritization", icon: "◈", method: "Gemini AI + validated fallback", task: "Scores incidents using severity, affected people, medical needs and vulnerability." },
  { name: "Resource Allocation Agent", role: "Planning & resource distribution", icon: "♧", method: "Deterministic allocation engine", task: "Assigns available teams and equipment to the highest-priority incidents." },
];

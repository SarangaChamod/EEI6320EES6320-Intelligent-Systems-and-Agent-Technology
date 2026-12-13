export type Priority = "Critical" | "High" | "Medium" | "Low";
export type DisasterType = "Flood" | "Landslide" | "Storm" | "Other";

export interface Incident {
  id: string;
  location: string;
  type: DisasterType;
  people: number;
  score: number;
  priority: Priority;
  status: string;
  medical: number;
  vulnerable: number;
  assessmentStatus?: "Complete" | "Needs information";
  assessmentLimitations?: string[];
  details?: string;
}

export interface Resource {
  name: string;
  total: number;
  deployed: number;
  assignments: string;
}

export interface RegionalResource {
  district: string;
  teams: number;
  ambulances: number;
  boats: number;
  medical: number;
}

export interface Agent {
  name: string;
  role: string;
  icon: string;
  method: string;
  task: string;
}

export interface ActivityLog {
  agent: string;
  message: string;
  time: string;
}

export interface BackupRequest {
  incident: string;
  district: string;
  type: string;
  units: number;
  status: "Dispatched" | "Pending";
}

"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, apiRequest } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Select } from "@/components/ui/field";
import { Table, Td, Th } from "@/components/ui/table";

type Incident = { id: number; title: string; district_id: number; severity: string };
type Resource = { id: number; name: string; resource_type: string; district_id: number; district_name: string; total_quantity: number; available_quantity: number; allocated_quantity: number; status: string };
type Option = { resource_id: number; resource_name: string; district_id: number; district_name: string; available_quantity: number; recommended_quantity: number };
type Backup = { resource_id: number; resource_name: string; source_district_id: number; source_district: string; quantity: number };
type Requirement = { resource_type: string; required_quantity: number; local_available_quantity: number; local_recommendations: Option[]; backup_recommendations: Backup[]; remaining_shortage: number; explanation: string; already_allocated_quantity: number; higher_priority_incidents: string[] };
type Recommendation = { incident_id: number; incident_title: string; destination_district: string; risk_score: number; risk_level: string; assessment_status: string; assessment_source: "gemini" | "fallback"; priority_rank: number | null; decision_reason: string; requirements: Requirement[]; recommendation_only: boolean };
type Allocation = { id: number; incident_id: number; resource_id: number; resource_type: string; source_district: string; destination_district: string; quantity: number; allocation_status: string };

const errorText = (caught: unknown, fallback: string) => caught instanceof ApiError || caught instanceof Error ? caught.message : fallback;

export function ResourceManagement() {
  const [resources, setResources] = useState<Resource[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [incidentId, setIncidentId] = useState<number | "">("");
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null);
  const [allocations, setAllocations] = useState<Allocation[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadResources = useCallback(async () => setResources(await apiRequest<Resource[]>("/resources")), []);
  useEffect(() => {
    void (async () => {
      setLoading(true); setError("");
      try {
        const [available, currentIncidents] = await Promise.all([apiRequest<Resource[]>("/resources"), apiRequest<Incident[]>("/incidents")]);
        setResources(available); setIncidents(currentIncidents); setIncidentId(currentIncidents[0]?.id ?? "");
      } catch (caught) { setError(errorText(caught, "Unable to load resource data.")); }
      finally { setLoading(false); }
    })();
  }, []);

  const generate = async () => {
    if (!incidentId) return;
    setBusy(true); setError(""); setNotice(""); setRecommendation(null); setAllocations([]);
    try {
      const result = await apiRequest<Recommendation>(`/resource-allocation/recommendations/${incidentId}`);
      setRecommendation(result);
      setAllocations(await apiRequest<Allocation[]>(`/resource-allocation/allocations/${incidentId}`));
    } catch (caught) { setError(errorText(caught, "Unable to generate an allocation recommendation.")); }
    finally { setBusy(false); }
  };

  const confirm = async () => {
    if (!recommendation || recommendation.incident_id !== incidentId) return;
    const lines = recommendation.requirements.flatMap((item) => [
      ...item.local_recommendations.filter((option) => option.recommended_quantity > 0).map((option) => ({ resource_id: option.resource_id, quantity: option.recommended_quantity })),
      ...item.backup_recommendations.filter((option) => option.quantity > 0).map((option) => ({ resource_id: option.resource_id, quantity: option.quantity })),
    ]);
    if (!lines.length) { setNotice("No resources are available to confirm."); return; }
    setBusy(true); setError(""); setNotice("");
    try {
      const saved = await apiRequest<Allocation[]>("/resource-allocation/confirm", { method: "POST", body: JSON.stringify({ incident_id: recommendation.incident_id, allocations: lines }) });
      setAllocations((current) => [...current, ...saved]); await loadResources();
      await generate();
      setNotice("Allocation confirmed; inventory quantities were updated safely.");
    } catch (caught) {
      setRecommendation(null);
      setError(errorText(caught, "Unable to confirm allocation."));
    }
    finally { setBusy(false); }
  };

  const hasRecommendations = useMemo(() => Boolean(recommendation?.requirements.some((item) => item.local_recommendations.length || item.backup_recommendations.length)), [recommendation]);
  if (loading) return <Card><CardContent><p className="p-5 text-center text-xs text-muted">Loading resources...</p></CardContent></Card>;
  return <>
    <Card>
      <CardHeader><div><h2 className="text-[13px] font-bold">Rescue Resource Management</h2><p className="mt-0.5 text-[10px] text-muted">Live district inventory and priority-based deployment recommendations</p></div><div className="flex gap-2"><Select aria-label="Incident for allocation" value={incidentId} onChange={(event) => {
      setIncidentId(Number(event.target.value)); setRecommendation(null); setAllocations([]); setError(""); setNotice("");
    }} disabled={!incidents.length || busy}>{incidents.map((incident) => <option key={incident.id} value={incident.id}>{incident.title} · {incident.severity}</option>)}</Select><Button onClick={() => void generate()} disabled={!incidentId || busy}>{busy ? "Working..." : "Generate recommendation"}</Button></div></CardHeader>
      {error && <p role="alert" className="mx-4 mt-3 rounded-lg bg-[#fff0f1] p-3 text-xs text-[#c33d4c]">{error}</p>}
      {notice && <p role="status" className="mx-4 mt-3 rounded-lg bg-[#eaf8f1] p-3 text-xs text-[#16734f]">{notice}</p>}
      {!resources.length ? <CardContent><p className="p-5 text-center text-xs text-muted">No resource records configured.</p></CardContent> : <Table><thead><tr><Th>Resource</Th><Th>Type</Th><Th>District</Th><Th>Total</Th><Th>Available</Th><Th>Allocated</Th><Th>Status</Th></tr></thead><tbody>{resources.map((resource) => <tr key={resource.id}><Td><strong className="text-[#243247]">{resource.name}</strong></Td><Td>{resource.resource_type}</Td><Td>{resource.district_name}</Td><Td>{resource.total_quantity}</Td><Td>{resource.available_quantity}</Td><Td>{resource.allocated_quantity}</Td><Td><Badge priority={resource.available_quantity ? "Low" : "High"}>{resource.status}</Badge></Td></tr>)}</tbody></Table>}
    </Card>
    {recommendation && <Card className="mt-4"><CardHeader><div><h2 className="text-[13px] font-bold">Recommended Deployment Plan</h2><p className="mt-0.5 text-[10px] text-muted">{recommendation.incident_title} · {recommendation.destination_district} · Risk {recommendation.risk_score}/100 ({recommendation.risk_level}) · {recommendation.assessment_status}</p></div><Button onClick={() => void confirm()} disabled={busy || !hasRecommendations}>Confirm recommended allocation</Button></CardHeader><CardContent>
      <div className="mb-3 rounded-lg border border-[#e5eaf0] bg-[#f8fafc] p-3 text-xs">
        <h3 className="font-semibold">Agent 2 → Agent 3 decision</h3>
        <p className="mt-1">{recommendation.decision_reason}</p>
        <p className="mt-1 text-muted">Assessment source: {recommendation.assessment_source === "gemini" ? "Gemini" : "Local rules"}</p>
      </div>
      <div className="space-y-3">{recommendation.requirements.map((item) => <div className="rounded-lg border border-[#e5eaf0] p-3" key={item.resource_type}><div className="flex flex-wrap items-center justify-between gap-2"><strong className="text-xs">{item.resource_type}</strong><span className="text-[10px] text-muted">Required {item.required_quantity} · Assigned {item.already_allocated_quantity} · Local available for this plan {item.local_available_quantity} · Shortage {item.remaining_shortage}</span></div><p className="mt-1 text-[10px] text-muted">{item.explanation}</p>{item.local_recommendations.length > 0 && <p className="mt-2 text-[10px] text-[#16734f]">Local: {item.local_recommendations.map((option) => `${option.recommended_quantity} from ${option.district_name}`).join(", ")}</p>}{item.backup_recommendations.length > 0 && <p className="mt-1 text-[10px] text-[#a15c00]">Backup: {item.backup_recommendations.map((option) => `${option.quantity} from ${option.source_district}`).join(", ")}</p>}{item.higher_priority_incidents.length > 0 && <p className="mt-1 text-[10px] text-muted">Planned first for higher priorities: {item.higher_priority_incidents.join(", ")}.</p>}{item.remaining_shortage > 0 && <p className="mt-1 text-[10px] font-semibold text-[#c33d4c]">Remaining shortage: {item.remaining_shortage}</p>}</div>)}</div></CardContent></Card>}
    {recommendation && <Card className="mt-4"><CardHeader><div><h2 className="text-[13px] font-bold">Confirmed Allocations</h2><p className="mt-0.5 text-[10px] text-muted">Recommendations do not change inventory until explicitly confirmed.</p></div></CardHeader><Table><thead><tr><Th>Resource</Th><Th>Source district</Th><Th>Destination</Th><Th>Units</Th><Th>Status</Th></tr></thead><tbody>{allocations.length ? allocations.map((allocation) => <tr key={allocation.id}><Td>{allocation.resource_type}</Td><Td>{allocation.source_district}</Td><Td>{allocation.destination_district}</Td><Td>{allocation.quantity}</Td><Td><Badge priority="Low">{allocation.allocation_status}</Badge></Td></tr>) : <tr><Td colSpan={5}>No confirmed allocations for this incident.</Td></tr>}</tbody></Table></Card>}
  </>;
}

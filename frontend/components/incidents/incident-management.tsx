"use client";

import { FormEvent, useCallback, useEffect, useId, useRef, useState } from "react";
import { ApiError, apiRequest } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { Dialog, DialogClose } from "@/components/ui/dialog";
import { Field, Input, Select, Textarea } from "@/components/ui/field";
import { Table, Td, Th } from "@/components/ui/table";

type District = { id: number; name: string; province: string };
type Incident = { id: number; title: string; disaster_type: string; district_id: number; location: string; description?: string | null; affected_population: number; severity: string; medical_needs: number; vulnerable_people: number; status: string; risk_score: number; priority_level: string; reported_at: string; created_at: string; updated_at: string };
type FormState = Omit<Incident, "id" | "risk_score" | "priority_level" | "reported_at" | "created_at" | "updated_at">;
type MonitoringResult = { original_report: string; source: "gemini" | "fallback"; message: string; extraction: { disaster_type: string | null; location: string | null; district: string | null; affected_population: number | null; severity_indicators: string[]; medical_needs: number | null; vulnerable_people: number | null; observations: string[]; assumptions: string[] } };
type RiskAssessment = { incident_id: number; rank: number; title: string; location: string; disaster_type: string; risk_score: number; priority_score: number; risk_level: string; assessment_status: string; factors: { name: string; value: string | number | null; points: number; max_points: number; explanation: string; available: boolean }[]; limitations: string[]; priority_reason?: string; impact_assessment?: string; risk_factors?: string[]; missing_information?: string[]; resource_recommendations?: { category: string; quantity: number | null; urgency: string; reason: string }[]; assessment_confidence?: number; assessment_source?: string };
const types = ["Flood", "Landslide", "Storm", "Other"];
const severities = ["Critical", "High", "Medium", "Low"];
const statuses = ["Open", "Assessing", "Responding", "Resolved"];
const emptyForm: FormState = { title: "", disaster_type: "Flood", district_id: 0, location: "", description: "", affected_population: 0, severity: "High", medical_needs: 0, vulnerable_people: 0, status: "Open" };
const alertStyle = "rounded-lg bg-[#fff0f1] p-3 text-xs text-[#c33d4c]";
const severityTone = (value: string) => value === "Critical" || value === "High" || value === "Medium" || value === "Low" ? value : undefined;

function IncidentForm({ value, districts, busy, errors, error, onChange, onSubmit, onClose }: {
  value: FormState; districts: District[]; busy: boolean; errors: Record<string, string>; error: string;
  onChange: (value: FormState) => void; onSubmit: (event: FormEvent) => void; onClose: () => void;
}) {
  const prefix = useId();
  const set = (key: keyof FormState, next: string | number) => onChange({ ...value, [key]: next });
  const attrs = (key: string) => ({ "aria-invalid": Boolean(errors[key]), "aria-describedby": errors[key] ? `${prefix}-${key}` : undefined });
  const message = (key: string) => errors[key] && <p id={`${prefix}-${key}`} className="mt-1 text-xs text-[#c33d4c]">{errors[key]}</p>;
  const options = (choices: string[], current: string) => <>{!choices.includes(current) && <option value={current}>{current} (existing)</option>}{choices.map((item) => <option key={item}>{item}</option>)}</>;
  return <form onSubmit={onSubmit} className="grid gap-3 md:grid-cols-2" aria-busy={busy}>
    {error && <p role="alert" className={`${alertStyle} md:col-span-2`}>{error}</p>}
    <div><Field label="Disaster type *"><Select required value={value.disaster_type} disabled={busy} onChange={(e) => set("disaster_type", e.target.value)} {...attrs("disaster_type")}>{options(types, value.disaster_type)}</Select></Field>{message("disaster_type")}</div>
    <div><Field label="District *"><Select required value={value.district_id || ""} disabled={busy} onChange={(e) => set("district_id", Number(e.target.value))} {...attrs("district_id")}><option value="">Select district</option>{districts.map((district) => <option key={district.id} value={district.id}>{district.name}</option>)}</Select></Field>{message("district_id")}</div>
    <div><Field label="Location *"><Input required maxLength={255} value={value.location} disabled={busy} onChange={(e) => set("location", e.target.value)} placeholder="e.g. Ragama" {...attrs("location")} /></Field>{message("location")}</div>
    <div><Field label="Severity *"><Select required value={value.severity} disabled={busy} onChange={(e) => set("severity", e.target.value)} {...attrs("severity")}>{options(severities, value.severity)}</Select></Field>{message("severity")}</div>
    <div><Field label="Affected population *"><Input required min="0" step="1" type="number" value={value.affected_population} disabled={busy} onChange={(e) => set("affected_population", Number(e.target.value))} {...attrs("affected_population")} /></Field>{message("affected_population")}</div>
    <div><Field label="Medical needs"><Input min="0" step="1" type="number" value={value.medical_needs} disabled={busy} onChange={(e) => set("medical_needs", Number(e.target.value))} {...attrs("medical_needs")} /></Field>{message("medical_needs")}</div>
    <div><Field label="Vulnerable people"><Input min="0" step="1" type="number" value={value.vulnerable_people} disabled={busy} onChange={(e) => set("vulnerable_people", Number(e.target.value))} {...attrs("vulnerable_people")} /></Field>{message("vulnerable_people")}</div>
    <div><Field label="Incident status"><Select value={value.status} disabled={busy} onChange={(e) => set("status", e.target.value)} {...attrs("status")}>{options(statuses, value.status)}</Select></Field>{message("status")}</div>
    <div className="md:col-span-2"><Field label="Description"><Textarea value={value.description ?? ""} maxLength={10000} disabled={busy} onChange={(e) => set("description", e.target.value)} placeholder="Describe the situation and immediate needs" {...attrs("description")} /></Field>{message("description")}</div>
    <div className="flex justify-end gap-2 md:col-span-2"><Button type="button" variant="quiet" disabled={busy} onClick={onClose}>Cancel</Button><Button disabled={busy}>{busy ? "Saving..." : "Save incident"}</Button></div>
  </form>;
}

export function IncidentManagement({ createRequested = false, onCreateHandled }: { createRequested?: boolean; onCreateHandled?: () => void }) {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [districts, setDistricts] = useState<District[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [actionError, setActionError] = useState("");
  const [formError, setFormError] = useState("");
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState("");
  const [form, setForm] = useState<FormState>(emptyForm);
  const [editing, setEditing] = useState<Incident | null>(null);
  const [details, setDetails] = useState<Incident | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [deleting, setDeleting] = useState<number | null>(null);
  const [report, setReport] = useState("");
  const [analysis, setAnalysis] = useState<MonitoringResult | null>(null);
  const [analysisError, setAnalysisError] = useState("");
  const [analyzing, setAnalyzing] = useState(false);
  const [assessments, setAssessments] = useState<RiskAssessment[]>([]);
  const [riskLoading, setRiskLoading] = useState(false);
  const [riskError, setRiskError] = useState("");
  const pending = useRef(false);
  const loadRisk = useCallback(async () => {
    setRiskLoading(true); setRiskError("");
    try {
      const values = await apiRequest<RiskAssessment[]>("/risk-assessment/incidents");
      setAssessments(values.filter((value) => typeof value.risk_score === "number" && typeof value.risk_level === "string"));
    } catch (caught) { setRiskError(caught instanceof Error ? caught.message : "Unable to calculate risk assessments"); }
    finally { setRiskLoading(false); }
  }, []);
  const load = useCallback(async () => {
    setLoading(true); setLoadError("");
    try {
      const [items, available] = await Promise.all([apiRequest<Incident[]>("/incidents"), apiRequest<District[]>("/districts")]);
      setIncidents(items); setDistricts(available); void loadRisk();
    } catch (caught) { setLoadError(caught instanceof Error ? caught.message : "Unable to load incidents"); }
    finally { setLoading(false); }
  }, [loadRisk]);
  useEffect(() => { void load(); }, [load]);
  const resetFeedback = () => { setFormError(""); setFieldErrors({}); setActionError(""); setNotice(""); };
  const openCreate = useCallback(() => {
    setEditing(null); setForm({ ...emptyForm, district_id: districts[0]?.id ?? 0 });
    setFormError(""); setFieldErrors({}); setActionError(""); setNotice(""); setReport(""); setAnalysis(null); setAnalysisError(""); setFormOpen(true);
  }, [districts]);
  useEffect(() => {
    if (createRequested && !loading && !loadError && districts.length) {
      openCreate(); onCreateHandled?.();
    }
  }, [createRequested, loading, loadError, districts, openCreate, onCreateHandled]);
  const openEdit = (incident: Incident) => {
    resetFeedback(); setEditing(incident);
    setForm({ title: incident.title, disaster_type: incident.disaster_type, district_id: incident.district_id, location: incident.location, description: incident.description ?? "", affected_population: incident.affected_population, severity: incident.severity, medical_needs: incident.medical_needs, vulnerable_people: incident.vulnerable_people, status: incident.status });
    setFormOpen(true);
  };
  const analyze = async () => {
    if (analyzing || busy || !report.trim()) { if (!report.trim()) setAnalysisError("Enter a disaster report to analyze."); return; }
    setAnalyzing(true); setAnalysisError("");
    try {
      const result = await apiRequest<MonitoringResult>("/monitoring/analyze", { method: "POST", body: JSON.stringify({ report: report.trim() }) });
      setAnalysis(result);
      const extracted = result.extraction;
      const matchingDistrict = extracted.district ? districts.find((item) => item.name.toLowerCase() === extracted.district?.toLowerCase()) : undefined;
      const indicatorText = extracted.severity_indicators.join(" ").toLowerCase();
      const severity = /critical|severe|missing|injured/.test(indicatorText) ? "Critical" : /evacuation|underwater|blocked/.test(indicatorText) ? "High" : form.severity;
      setForm((current) => ({ ...current, disaster_type: ["Flood", "Landslide", "Storm", "Other"].includes(extracted.disaster_type ?? "") ? extracted.disaster_type! : current.disaster_type, location: extracted.location ?? current.location, district_id: matchingDistrict?.id ?? current.district_id, affected_population: extracted.affected_population ?? current.affected_population, medical_needs: extracted.medical_needs ?? current.medical_needs, vulnerable_people: extracted.vulnerable_people ?? current.vulnerable_people, severity }));
    } catch (caught) { setAnalysisError(caught instanceof Error ? caught.message : "Unable to analyze report"); }
    finally { setAnalyzing(false); }
  };
  const closeForm = () => { if (!pending.current) setFormOpen(false); };
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (pending.current) return;
    setFormError(""); setFieldErrors({}); setNotice("");
    const errors: Record<string, string> = {};
    if (!form.location.trim()) errors.location = "Enter a location; spaces alone are not valid.";
    for (const key of ["affected_population", "medical_needs", "vulnerable_people"] as const) {
      if ((!editing || form[key] !== editing[key]) && (!Number.isSafeInteger(form[key]) || form[key] < 0)) errors[key] = "Enter a nonnegative whole number within the browser's safe integer range.";
    }
    if (Object.keys(errors).length) { setFieldErrors(errors); setFormError("Please correct the highlighted fields."); return; }
    pending.current = true; setBusy(true);
    try {
      const values = { ...form, location: form.location.trim() };
      // Send changed fields only when editing, preserving omitted and legacy values.
      const payload = editing ? Object.fromEntries(Object.entries(values).filter(([key, value]) => value !== (editing[key as keyof FormState] ?? ""))) : values;
      const saved = await apiRequest<Incident>(editing ? `/incidents/${editing.id}` : "/incidents", { method: editing ? "PUT" : "POST", body: JSON.stringify(payload) });
      setIncidents((current) => editing ? current.map((item) => item.id === saved.id ? saved : item) : [saved, ...current]);
      void loadRisk();
      setFormOpen(false); setNotice(editing ? "Incident updated successfully." : "Incident created successfully.");
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : "Unable to save incident");
      if (caught instanceof ApiError) setFieldErrors(caught.fieldErrors);
    } finally { pending.current = false; setBusy(false); }
  };
  const remove = async (incident: Incident) => {
    if (pending.current || !window.confirm(`Delete incident #${incident.id}?`)) return;
    pending.current = true; setDeleting(incident.id); setActionError(""); setNotice("");
    try {
      await apiRequest<void>(`/incidents/${incident.id}`, { method: "DELETE" });
      setIncidents((current) => current.filter((item) => item.id !== incident.id)); setNotice("Incident deleted successfully.");
    } catch (caught) { setActionError(caught instanceof Error ? caught.message : "Unable to delete incident"); }
    finally { pending.current = false; setDeleting(null); }
  };
  const unavailable = loading || Boolean(loadError) || districts.length === 0;
  const assessmentFor = (incident: Incident) => assessments.find((assessment) => assessment.incident_id === incident.id);
  const displayIncidents = assessments.length ? incidents.slice().sort((left, right) => {
    const leftAssessment = assessmentFor(left); const rightAssessment = assessmentFor(right);
    const incompleteOrder = Number((leftAssessment?.assessment_status ?? "Needs information") !== "Complete") - Number((rightAssessment?.assessment_status ?? "Needs information") !== "Complete");
    return incompleteOrder || (rightAssessment?.risk_score ?? right.risk_score) - (leftAssessment?.risk_score ?? left.risk_score) || left.id - right.id;
  }) : incidents;
  return <>
    <Card><CardHeader><div><h2 className="text-[13px] font-bold">Incident Register</h2><p className="mt-0.5 text-[10px] text-muted">Persistent disaster reports and their assessed priority</p></div><div className="flex gap-2"><Button variant="quiet" onClick={() => void loadRisk()} disabled={riskLoading}>{riskLoading ? "Assessing..." : "Recalculate risk"}</Button><Button onClick={openCreate} disabled={unavailable || deleting !== null}>+ Add incident</Button></div></CardHeader>
      {notice && <p role="status" className="mx-4 mt-3 rounded-lg bg-[#eaf8f1] p-3 text-xs text-[#16734f]">{notice}</p>}
      {(loadError || actionError || riskError) && <div className="mx-4 mt-3"><p role="alert" className={alertStyle}>{loadError || actionError || riskError}</p>{loadError && <Button variant="quiet" className="mt-2" onClick={() => void load()}>Retry</Button>}</div>}
      {loading ? <p className="p-8 text-center text-xs text-muted">Loading incidents...</p> : loadError ? null : <>
        {districts.length === 0 && <p role="status" className="p-4 text-xs text-muted">No districts configured. Configure districts before adding incidents.</p>}
        {displayIncidents.length === 0 ? <p className="p-8 text-center text-xs text-muted">No incidents reported yet.</p> : <Table><thead><tr><Th>Incident ID</Th><Th>Disaster type</Th><Th>Location</Th><Th>District</Th><Th>Severity</Th><Th>Risk assessment</Th><Th>Affected</Th><Th>Status</Th><Th>Reported</Th><Th>Actions</Th></tr></thead><tbody>{displayIncidents.map((incident) => { const assessment = assessmentFor(incident); return <tr key={incident.id}>
          <Td><strong className="text-[#243247]">#{incident.id}</strong></Td><Td>{incident.disaster_type}</Td><Td className="[overflow-wrap:anywhere]">{incident.location}</Td><Td>{districts.find((district) => district.id === incident.district_id)?.name ?? incident.district_id}</Td><Td><Badge priority={severityTone(incident.severity)}>{incident.severity}</Badge></Td><Td><Badge priority={severityTone(assessment?.risk_level ?? incident.priority_level)}>{assessment ? `${assessment.risk_level} · ${assessment.risk_score}` : `${incident.priority_level} · ${incident.risk_score}`}</Badge>{assessment?.assessment_status === "Needs information" && <span className="ml-1 text-[9px] font-semibold text-[#a15c00]">Needs information</span>}</Td><Td>{incident.affected_population.toLocaleString()}</Td><Td>{incident.status}</Td><Td>{new Date(incident.reported_at).toLocaleDateString()}</Td><Td><div className="flex gap-1"><Button variant="quiet" onClick={() => setDetails(incident)}>View</Button><Button variant="quiet" disabled={unavailable || deleting !== null} onClick={() => openEdit(incident)}>Edit</Button><Button variant="quiet" disabled={deleting !== null} onClick={() => void remove(incident)}>{deleting === incident.id ? "Deleting..." : "Delete"}</Button></div></Td>
        </tr>; })}</tbody></Table>}
      </>}
    </Card>
    <Dialog open={formOpen} onClose={closeForm} title={editing ? "Update incident" : "Add new incident"}>
      <div className="mb-4 flex items-start justify-between"><div><div className="text-[10px] font-extrabold uppercase tracking-[1.7px] text-teal">Incident management</div><h2 className="mt-1 text-xl font-bold">{editing ? "Update incident" : "Add new incident"}</h2></div><DialogClose disabled={busy} onClick={closeForm} /></div>
      <CardContent>{!editing && <div className="mb-5 rounded-lg border border-[#e5eaf0] bg-[#f8fafc] p-3"><Field label="Natural-language report"><Textarea value={report} maxLength={10000} disabled={busy || analyzing} onChange={(event) => setReport(event.target.value)} placeholder="Describe the disaster, location, affected people and needs" /></Field><div className="mt-2 flex flex-wrap items-center gap-2"><Button type="button" variant="quiet" disabled={busy || analyzing || !report.trim()} onClick={() => void analyze()}>{analyzing ? "Analyzing..." : "Analyze report"}</Button>{analysis && <span className="text-[10px] text-muted">Source: <strong>{analysis.source === "gemini" ? "Gemini" : "Controlled fallback"}</strong></span>}</div>{analysisError && <p role="alert" className="mt-2 text-xs text-[#c33d4c]">{analysisError}</p>}{analysis && <div className="mt-3 space-y-1 text-[10px] text-muted"><p>{analysis.message}</p>{analysis.extraction.assumptions.length > 0 && <p><strong>Review assumptions:</strong> {analysis.extraction.assumptions.join(" ")}</p>}<p className="[overflow-wrap:anywhere]"><strong>Observed:</strong> {analysis.extraction.observations.join(" ") || "No additional observations extracted."}</p></div>}</div>}<IncidentForm value={form} districts={districts} busy={busy || analyzing} errors={fieldErrors} error={formError} onChange={setForm} onSubmit={submit} onClose={closeForm} /></CardContent>
    </Dialog>
    <Dialog open={Boolean(details)} onClose={() => setDetails(null)} title={details ? `Incident #${details.id}` : "Incident details"}>{details && <>
      <div className="mb-4 flex items-start justify-between"><div className="min-w-0"><div className="text-[10px] font-extrabold uppercase tracking-[1.7px] text-teal">Incident #{details.id}</div><h2 className="mt-1 text-xl font-bold [overflow-wrap:anywhere]">{details.title}</h2></div><DialogClose onClick={() => setDetails(null)} /></div>
      <div className="grid min-w-0 gap-3 text-xs [overflow-wrap:anywhere] md:grid-cols-2"><p><strong>Disaster type:</strong> {details.disaster_type}</p><p><strong>District:</strong> {districts.find((district) => district.id === details.district_id)?.name ?? details.district_id}</p><p><strong>Location:</strong> {details.location}</p><p><strong>Severity:</strong> {details.severity}</p><p><strong>Affected population:</strong> {details.affected_population.toLocaleString()}</p><p><strong>Medical needs:</strong> {details.medical_needs}</p><p><strong>Vulnerable people:</strong> {details.vulnerable_people}</p><p><strong>Status:</strong> {details.status}</p><p className="min-w-0 md:col-span-2"><strong>Description:</strong> {details.description || "No description provided."}</p><p><strong>Risk score:</strong> {assessmentFor(details)?.risk_score ?? details.risk_score}/100</p><p><strong>Risk level:</strong> {assessmentFor(details)?.risk_level ?? details.priority_level}</p><p><strong>Assessment status:</strong> {assessmentFor(details)?.assessment_status ?? "Stored incident assessment"}</p>{assessmentFor(details)?.assessment_source && <p><strong>Assessment source:</strong> {assessmentFor(details)?.assessment_source} ({Math.round((assessmentFor(details)?.assessment_confidence ?? 0) * 100)}% confidence)</p>}<p className="md:col-span-2"><strong>Priority reason:</strong> {assessmentFor(details)?.priority_reason || "Stored incident assessment."}</p><p className="md:col-span-2"><strong>Impact assessment:</strong> {assessmentFor(details)?.impact_assessment || "Not available."}</p><p className="md:col-span-2"><strong>Assessment factors:</strong> {assessmentFor(details)?.factors.map((factor) => factor.explanation).join(" ") ?? "Stored incident assessment."}</p>{(assessmentFor(details)?.resource_recommendations?.length ?? 0) > 0 && <p className="md:col-span-2"><strong>Resource recommendations:</strong> {assessmentFor(details)?.resource_recommendations?.map((item) => `${item.category}: ${item.quantity ?? "estimate needed"} (${item.urgency})`).join("; ")}</p>}{(assessmentFor(details)?.limitations.length ?? 0) > 0 && <p className="md:col-span-2 text-[#a15c00]"><strong>Limitations:</strong> {assessmentFor(details)?.limitations.join(" ")}</p>}<p><strong>Reported:</strong> {new Date(details.reported_at).toLocaleString()}</p></div>
    </>}</Dialog>
  </>;
}

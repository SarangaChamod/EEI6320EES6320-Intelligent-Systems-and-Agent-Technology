"use client";

import { cn } from "@/lib/utils";
import type { Page } from "@/components/dashboard/types";

const items: { id: Page; icon: string; label: string }[] = [
  { id: "overview", icon: "▦", label: "Overview" },
  { id: "incidents", icon: "⌖", label: "Incidents" },
  { id: "resources", icon: "♧", label: "Resources" },
  { id: "agents", icon: "⬡", label: "AI Agents" },
  { id: "activity", icon: "≡", label: "Activity" },
];

export function Sidebar({ page, onPageChange }: { page: Page; onPageChange: (page: Page) => void }) {
  return <aside className="w-[62px] shrink-0 border-r border-line bg-white px-2 py-4 md:w-[220px] md:px-4 md:py-6">
    <div className="mb-6 flex items-center gap-2.5 px-1 md:px-2.5"><div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-[#39c8d8] to-[#3477ff] text-lg font-extrabold text-[#071321]">R</div><div className="hidden md:block"><strong className="block text-base tracking-tight">ResQ Command</strong><small className="text-[11px] text-muted">Emergency coordination</small></div></div>
    <div className="mb-2 hidden px-3 text-[10px] font-bold tracking-[1.5px] text-[#8a96a8] md:block">WORKSPACE</div>
    <nav className="space-y-0.5">{items.map((item) => <button key={item.id} aria-label={item.label} aria-current={page === item.id ? "page" : undefined} onClick={() => onPageChange(item.id)} className={cn("flex w-full items-center justify-center gap-3 rounded-lg px-1 py-3 text-left text-[#59677a] transition md:justify-start md:px-3 md:py-2.5", page === item.id ? "bg-[#eaf3f5] text-[#075e68]" : "hover:bg-[#f4f7fa]")}><span aria-hidden="true" className="w-5 text-center text-lg">{item.icon}</span><span className="hidden text-xs md:inline">{item.label}</span></button>)}</nav>
    <div className="mt-auto hidden border-t border-line px-2.5 pt-4 text-[11px] text-muted md:block"><span className="mr-1.5 inline-block h-2 w-2 rounded-full bg-[#16845b] shadow-[0_0_0_4px_rgba(22,132,91,.1)]" />All systems operational<br /><br />Prototype v0.1 · Sample data</div>
  </aside>;
}

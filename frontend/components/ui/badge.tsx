import { cn } from "@/lib/utils";
import type { Priority } from "@/types";
import type { ReactNode } from "react";

export function Badge({ children, priority, className }: { children: ReactNode; priority?: Priority; className?: string }) {
  const tone = priority === "Critical" ? "bg-[#fff0f1] text-[#c33d4c]" : priority === "High" ? "bg-[#fff4e8] text-[#b96808]" : priority === "Medium" ? "bg-[#fff9e6] text-[#94700a]" : "bg-[#eaf8f1] text-[#16734f]";
  return <span className={cn("inline-flex whitespace-nowrap rounded-md px-2 py-1 text-[9px] font-extrabold uppercase tracking-wide", tone || "bg-[#eaf8f1] text-[#16734f]", className)}>{children}</span>;
}

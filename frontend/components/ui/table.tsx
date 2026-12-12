import * as React from "react";
import { cn } from "@/lib/utils";
export function Table({ className, ...props }: React.TableHTMLAttributes<HTMLTableElement>) { return <div className="overflow-x-auto"><table className={cn("w-full min-w-[580px] border-collapse", className)} {...props} /></div>; }
export function Th({ className, ...props }: React.ThHTMLAttributes<HTMLTableCellElement>) { return <th className={cn("border-b border-line px-3 py-2.5 text-left text-[9px] font-bold uppercase tracking-[1px] text-[#738196]", className)} {...props} />; }
export function Td({ className, ...props }: React.TdHTMLAttributes<HTMLTableCellElement>) { return <td className={cn("border-b border-[#edf0f4] px-3 py-3 text-[11px] text-[#526174] last:border-0", className)} {...props} />; }

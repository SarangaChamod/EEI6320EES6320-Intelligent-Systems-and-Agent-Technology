import * as React from "react";
import { cn } from "@/lib/utils";

export function Button({ className, variant = "primary", ...props }: React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "quiet" }) {
  return <button className={cn("inline-flex cursor-pointer items-center justify-center rounded-lg px-3.5 py-2.5 text-xs font-bold transition hover:-translate-y-px disabled:cursor-not-allowed disabled:opacity-60", variant === "primary" ? "bg-teal text-white hover:bg-[#066b75]" : "border border-[#dce3eb] bg-[#f1f5f9] text-[#435166] hover:bg-[#e7edf4]", className)} {...props} />;
}

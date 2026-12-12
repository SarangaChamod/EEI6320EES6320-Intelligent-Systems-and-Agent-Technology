import * as React from "react";
import { cn } from "@/lib/utils";

export function Field({ label, children, className }: { label: string; children: React.ReactNode; className?: string }) { return <label className={cn("flex flex-col gap-1.5 text-[10px] font-bold text-[#58677a]", className)}>{label}{children}</label>; }
export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(({ className, ...props }, ref) => <input ref={ref} className={cn("w-full rounded-lg border border-[#d6dee8] bg-white px-2.5 py-2.5 text-xs font-normal text-ink outline-none placeholder:text-[#9aa6b5] focus:border-teal", className)} {...props} />);
Input.displayName = "Input";
export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(({ className, ...props }, ref) => <textarea ref={ref} className={cn("min-h-24 w-full resize-y rounded-lg border border-[#d6dee8] bg-white px-2.5 py-2.5 text-xs font-normal text-ink outline-none placeholder:text-[#9aa6b5] focus:border-teal", className)} {...props} />);
Textarea.displayName = "Textarea";
export const Select = React.forwardRef<HTMLSelectElement, React.SelectHTMLAttributes<HTMLSelectElement>>(({ className, ...props }, ref) => <select ref={ref} className={cn("w-full rounded-lg border border-[#d6dee8] bg-white px-2.5 py-2.5 text-xs font-normal text-ink outline-none focus:border-teal", className)} {...props} />);
Select.displayName = "Select";

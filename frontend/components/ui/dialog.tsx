import { useEffect } from "react";
import { Button } from "@/components/ui/button";

export function Dialog({ open, onClose, children }: { open: boolean; onClose: () => void; children: React.ReactNode }) {
  useEffect(() => { const handler = (event: KeyboardEvent) => event.key === "Escape" && onClose(); if (open) { document.body.style.overflow = "hidden"; document.addEventListener("keydown", handler); } return () => { document.body.style.overflow = ""; document.removeEventListener("keydown", handler); }; }, [open, onClose]);
  if (!open) return null;
  return <div role="dialog" aria-modal="true" className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-[#19313a]/40 p-3 backdrop-blur-[5px]" onMouseDown={(event) => event.target === event.currentTarget && onClose()}><div className="max-h-[calc(100vh-24px)] w-full max-w-[900px] overflow-y-auto rounded-2xl border border-[#dce4ec] bg-white p-4 shadow-[0_25px_80px_rgba(25,42,70,.2)] md:p-[22px]">{children}</div></div>;
}
export function DialogClose({ onClick }: { onClick: () => void }) { return <Button variant="quiet" onClick={onClick} aria-label="Close dialog" className="h-8 w-8 px-0 text-xl leading-none">x</Button>; }

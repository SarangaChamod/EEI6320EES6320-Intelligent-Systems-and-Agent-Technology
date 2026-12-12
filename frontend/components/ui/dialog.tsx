"use client";

import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { Button } from "@/components/ui/button";

export function Dialog({ open, onClose, children, title = "Dialog" }: {
  open: boolean; onClose: () => void; children: React.ReactNode; title?: string;
}) {
  const [host, setHost] = useState<HTMLElement | null>(null);
  const dialog = useRef<HTMLDivElement>(null);
  const close = useRef(onClose);
  useEffect(() => { close.current = onClose; }, [onClose]);
  useEffect(() => {
    const element = document.createElement("div");
    document.body.appendChild(element);
    setHost(element);
    return () => { element.remove(); };
  }, []);
  useEffect(() => {
    if (!open || !host || !dialog.current) return;
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const overflow = document.body.style.overflow;
    const background = Array.from(document.body.children)
      .filter((element): element is HTMLElement => element instanceof HTMLElement && element !== host)
      .map((element) => ({ element, inert: element.inert, hidden: element.getAttribute("aria-hidden") }));
    background.forEach(({ element }) => { element.inert = true; element.setAttribute("aria-hidden", "true"); });
    document.body.style.overflow = "hidden";
    const focusable = () => Array.from(dialog.current?.querySelectorAll<HTMLElement>(
      'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href], [tabindex="0"]',
    ) ?? []).filter((element) => !element.hidden && element.tabIndex >= 0);
    const first = () => (focusable()[0] ?? dialog.current)?.focus();
    const handler = (event: KeyboardEvent) => {
      if (event.key === "Escape") { event.preventDefault(); event.stopPropagation(); close.current(); }
      if (event.key !== "Tab") return;
      const items = focusable();
      if (!items.length) { event.preventDefault(); dialog.current?.focus(); return; }
      const active = document.activeElement;
      if (!dialog.current?.contains(active)) { event.preventDefault(); first(); }
      else if (event.shiftKey && (active === items[0] || active === dialog.current)) {
        event.preventDefault(); items[items.length - 1].focus();
      } else if (!event.shiftKey && active === items[items.length - 1]) {
        event.preventDefault(); items[0].focus();
      }
    };
    const confine = (event: FocusEvent) => {
      if (event.target instanceof Node && !dialog.current?.contains(event.target)) first();
    };
    document.addEventListener("keydown", handler, true);
    document.addEventListener("focusin", confine);
    first();
    return () => {
      document.removeEventListener("keydown", handler, true);
      document.removeEventListener("focusin", confine);
      document.body.style.overflow = overflow;
      background.forEach(({ element, inert, hidden }) => {
        element.inert = inert;
        if (hidden === null) element.removeAttribute("aria-hidden");
        else element.setAttribute("aria-hidden", hidden);
      });
      if (previous?.isConnected) previous.focus();
    };
  }, [open, host]);
  if (!open || !host) return null;
  return createPortal(<div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-[#19313a]/40 p-3 backdrop-blur-[5px]"
    onMouseDown={(event) => { if (event.target === event.currentTarget) { event.preventDefault(); close.current(); } }}>
    <div ref={dialog} role="dialog" aria-modal="true" aria-label={title} tabIndex={-1}
      className="max-h-[calc(100vh-24px)] w-full max-w-[900px] overflow-y-auto rounded-2xl border border-[#dce4ec] bg-white p-4 shadow-[0_25px_80px_rgba(25,42,70,.2)] md:p-[22px]">
      {children}
    </div>
  </div>, host);
}

export function DialogClose({ onClick, disabled = false }: { onClick: () => void; disabled?: boolean }) {
  return <Button type="button" disabled={disabled} variant="quiet" onClick={onClick} aria-label="Close dialog" className="h-8 w-8 px-0 text-xl leading-none">x</Button>;
}

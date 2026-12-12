import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = { title: "ResQ Command | Disaster Response Dashboard", description: "Emergency operations coordination prototype" };

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body>{children}</body></html>; }

import type { Metadata } from "next";
import type { ReactNode } from "react";
import { GeistSans } from "geist/font/sans";
import { GeistMono } from "geist/font/mono";
import { Application } from "../components/shell";
import "./globals.css";

export const metadata: Metadata = {
  title: "ResearchGraph",
  description: "Discover Research. Connect Knowledge.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className={`${GeistSans.variable} ${GeistMono.variable}`}><Application>{children}</Application></body>
    </html>
  );
}

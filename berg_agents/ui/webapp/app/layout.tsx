/*
 * Berg Agents is a sophisticated multi-agent system built with a modular, extensible architecture.
 * The system follows a harness-based execution model with multiple specialized agents working together.
 *
 * Copyright (C) 2026 Sofia Billger Bergström <sofia.billger.bergstrom@gmail.com>
 *
 * This program is free software: you can redistribute it and/or modify
 *
 * it under the terms of the GNU Affero General Public License as
 * published by the Free Software Foundation, either version 3 of the
 * License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Affero General Public License for more details.
 *
 * You should have received a copy of the GNU Affero General Public License
 * along with this program.  If not, see <https://gnu.org/licenses/agpl-3.0.html>.
 */

import type { Metadata } from "next";

import { Nunito_Sans, Public_Sans } from "next/font/google";
import "katex/dist/katex.min.css";
import "streamdown/styles.css";
import React from "react";

import { Providers } from "./providers";

import "./globals.css";
import { cn } from "@/lib/utils";

const nunitoSans = Nunito_Sans({ subsets: ["latin"], variable: "--font-sans" });

/**
 * Public Sans, self-hosted via next/font. The `variable` option exposes
 * `--font-public-sans`
 */
/*eslint @typescript-eslint/no-unused-vars: "off"*/
const publicSans = Public_Sans({
  subsets: ["latin"],
  variable: "--font-public-sans",
  display: "swap"});

export const metadata: Metadata = {
  title: "Berg Agents Web UI",
  description: "A web interface for the Berg Agents application.",
  icons: {
    icon: [
      { url: "/favicon/favicon.ico" },
      { url: "/favicon/favicon-96x96.png", sizes: "96x96", type: "image/png" },
      { url: "/favicon/favicon.svg", type: "image/svg+xml" },
      { url: "/favicon/favicon-16x16.png", sizes: "16x16", type: "image/png" },
      {
        url: "/favicon/favicon.svg.png",
        sizes: "any",
        type: "image/png"}],
    apple: [
      {
        url: "/favicon/apple-touch-icon.png",
        sizes: "180x180",
        href: "/favicon/apple-touch-icon.png",
        rel: "apple-touch-icon"}]},
  manifest: "/favicon/site.webmanifest"};

/**
 * Pre-hydration theme script: reads the stored theme (`berg-theme`, falling
 * back to the legacy `berg-preset` key) or the OS preference and applies the
 * `.dark` class + `data-theme` before first paint, so the correct
 * tokens apply with no light-flash. Must stay dependency-free and inline.
 */
const THEME_INIT_SCRIPT = `(function(){try{var s=localStorage.getItem("berg-theme")||localStorage.getItem("berg-preset");var d=s?s==="dark":window.matchMedia("(prefers-color-scheme: dark)").matches;var r=document.documentElement;r.classList.toggle("dark",d);r.setAttribute("data-theme",d?"dark":"light");r.setAttribute("data-berg-preset",d?"dark":"light");}catch(e){}})();`;

export default function RootLayout({
  children}: {
  children: React.ReactNode;
}) {
  return (
    <html
      suppressHydrationWarning
      className={cn("font-sans", nunitoSans.variable)}
      lang="en"
    >
      <head>
        <meta content="BergAgents" name="apple-mobile-web-app-title" />
        <link href="/favicon/site.webmanifest" rel="manifest" />
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="flex h-dvh flex-col overflow-hidden">
        <Providers>
          <div className="flex min-h-0 flex-1 flex-col" id="root">
            {children}
          </div>
        </Providers>
      </body>
    </html>
  );
}

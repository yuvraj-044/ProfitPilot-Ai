import type { Metadata } from "next";
import {
  DM_Sans,
  IBM_Plex_Mono,
  Instrument_Serif,
  Manrope,
} from "next/font/google";
import "./globals.css";
import { AnalyticsFilterProvider } from "@/hooks/useAnalyticsFilters";
import { WorkspaceShell } from "@/components/shell/WorkspaceShell";
import { SystemStatusProvider } from "@/hooks/useSystemStatus";

const dmSans = DM_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-dm-sans",
});

const manrope = Manrope({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-manrope",
});

const instrumentSerif = Instrument_Serif({
  subsets: ["latin"],
  weight: "400",
  style: ["normal", "italic"],
  variable: "--font-instrument-serif",
});

const ibmPlexMono = IBM_Plex_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-ibm-plex-mono",
});

export const metadata: Metadata = {
  title: "ProfitPilot AI — Business Growth & Decision Intelligence",
  description:
    "Clarity for every business decision. Editorial industrial business intelligence workspace.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html
      lang="en"
      className={`${dmSans.variable} ${manrope.variable} ${instrumentSerif.variable} ${ibmPlexMono.variable}`}
    >
      <body className="font-sans antialiased selection:bg-signal selection:text-text-signal">
        <SystemStatusProvider>
          <AnalyticsFilterProvider>
            <WorkspaceShell>{children}</WorkspaceShell>
          </AnalyticsFilterProvider>
        </SystemStatusProvider>
      </body>
    </html>
  );
}

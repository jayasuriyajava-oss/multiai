import type { Metadata } from "next";
import "./globals.css";
import { NavigationShell } from "@/components/NavigationShell";

export const metadata: Metadata = {
  title: "Multi-Agent Data Analyst for Enterprise Decision Support",
  description: "Enterprise decision support platform backed by generic query engine and real dataset profiling.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <NavigationShell>{children}</NavigationShell>
      </body>
    </html>
  );
}

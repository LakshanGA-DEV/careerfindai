import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { Shell } from "@/components/layout/shell";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "CareerForge AI: from your skills to your dream job", template: "%s | CareerForge AI" },
  description: "Find the right companies, learn the exact skills, and practise like a real interview, all in one place.",
};

export const viewport: Viewport = { themeColor: "#080611", colorScheme: "dark" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}

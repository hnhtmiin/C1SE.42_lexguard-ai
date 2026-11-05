import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LexGuard AI | Admin Dashboard",
  description: "Administration dashboard for the LexGuard AI platform.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
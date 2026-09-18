// Bố cục chung: sidebar và khung trang.
//
// SPRINT 0 — khung tối thiểu để `npm run dev` chạy được.
// Next.js App Router BẮT BUỘC file này phải export default một component
// có thẻ <html> và <body>. Không có là lỗi build ngay.
//
// Sprint 1: thêm sidebar thật (src/components/), kiểm tra đăng nhập, v.v.

import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "LexGuard AI — Quản trị",
  description: "Dashboard quản trị hệ thống LexGuard AI",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}

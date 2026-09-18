// Trang Overview: thống kê ẩn danh.
//
// SPRINT 0 — trang tạm để xác nhận cài đặt thành công. Xoá khi bắt đầu Sprint 1.

export default function OverviewPage() {
  return (
    <main style={{ padding: "48px", maxWidth: "720px" }}>
      <h1>LexGuard AI — Web quản trị</h1>
      <p>✅ Cài đặt thành công. Môi trường Next.js đã chạy được.</p>
      <p>
        Sprint 1: bắt đầu viết trang thật trong <code>src/app/</code>. Các route
        đã tạo sẵn khung:
      </p>
      <ul>
        <li><code>/login</code> — đăng nhập quản trị viên</li>
        <li><code>/legal-corpus</code> — quản lý kho luật</li>
        <li><code>/accounts</code> — quản lý tài khoản</li>
        <li><code>/settings</code> — cài đặt</li>
      </ul>
    </main>
  );
}

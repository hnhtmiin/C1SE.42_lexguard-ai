"use client";

import { ReactNode, useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";

interface AdminUser {
  id: string;
  email: string;
  role: string;
}

interface AdminLayoutProps {
  children: ReactNode;
}

const navigation = [
  {
    label: "OVERVIEW",
    items: [
      { name: "Dashboard", path: "/", icon: "▦" },
    ],
  },
  {
    label: "MANAGEMENT",
    items: [
        { name: "Accounts", path: "/accounts", icon: "♙" },
        { name: "Legal Corpus", path: "/legal-corpus", icon: "▤" },
        { name: "Analyses", path: "/analyses", icon: "⌕" },
    ],
},
  {
    label: "SYSTEM",
    items: [
      { name: "Settings", path: "/settings", icon: "⚙" },
    ],
  },
];

export default function AdminLayout({ children }: AdminLayoutProps) {
  const router = useRouter();
  const pathname = usePathname();

  const [user, setUser] = useState<AdminUser | null>(null);
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    const token = sessionStorage.getItem("lexguard_admin_access_token");
    const storedUser = sessionStorage.getItem("lexguard_admin_user");

    if (!token || !storedUser) {
      router.replace("/login");
      return;
    }

    try {
      const parsedUser = JSON.parse(storedUser) as AdminUser;

      if (parsedUser.role !== "admin") {
        sessionStorage.removeItem("lexguard_admin_access_token");
        sessionStorage.removeItem("lexguard_admin_user");
        router.replace("/login");
        return;
      }

      setUser(parsedUser);
      setChecking(false);
    } catch {
      sessionStorage.removeItem("lexguard_admin_access_token");
      sessionStorage.removeItem("lexguard_admin_user");
      router.replace("/login");
    }
  }, [router]);

  function handleLogout() {
    sessionStorage.removeItem("lexguard_admin_access_token");
    sessionStorage.removeItem("lexguard_admin_user");
    router.replace("/login");
  }

  const currentPage =
    navigation
      .flatMap((group) => group.items)
      .find((item) => item.path === pathname)?.name || "Dashboard";

  if (checking) {
    return (
      <div className="admin-loading">
        <div className="loading-spinner" />
        <p>Checking access permissions...</p>
      </div>
    );
  }

  return (
    <div className="admin-layout">
      <aside className="admin-sidebar">
        <Link href="/" className="admin-brand">
          <div className="admin-brand-icon">✓</div>

          <div>
            <strong>LexGuard AI</strong>
            <span>ADMINISTRATION</span>
          </div>
        </Link>

        <div className="sidebar-divider" />

        <nav className="sidebar-navigation">
          {navigation.map((group) => (
            <div className="nav-group" key={group.label}>
              <p className="nav-group-title">{group.label}</p>

              {group.items.map((item) => {
                const active = pathname === item.path;

                return (
                  <Link
                    key={item.path}
                    href={item.path}
                    className={`nav-item ${active ? "active" : ""}`}
                  >
                    <span className="nav-icon">{item.icon}</span>
                    <span>{item.name}</span>

                    {active && <span className="nav-active-indicator" />}
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="sidebar-status">
            <span className="status-dot" />
            <span>Admin Portal Ready</span>
          </div>

          <div className="sidebar-version">
            LexGuard AI · Admin v1.0
          </div>
        </div>
      </aside>

      <div className="admin-main">
        <header className="admin-header">
          <div>
            <p className="header-breadcrumb">LexGuard AI / Admin</p>
            <h1>{currentPage}</h1>
          </div>

          <div className="header-user">
            <div className="header-user-info">
              <strong>Administrator</strong>
              <span>{user?.email}</span>
            </div>

            <div className="user-avatar">
              {user?.email?.charAt(0).toUpperCase() || "A"}
            </div>

            <button
              type="button"
              className="logout-button"
              onClick={handleLogout}
              title="Log out"
              aria-label="Log out"
            >
              ↪
            </button>
          </div>
        </header>

        <main className="admin-content">{children}</main>
      </div>
    </div>
  );
}

"use client";

import {
  FormEvent,
  useCallback,
  useEffect,
  useState,
} from "react";
import AdminLayout from "../../components/admin-layout";

const API_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api"
).replace(/\/+$/, "");

interface Account {
  id: string;
  email: string;
  role: string;
  auth_provider: string;
  is_active: boolean;
  created_at: string;
}

interface AccountResponse {
  items: Account[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export default function AccountsPage() {
  const [data, setData] = useState<AccountResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatingAccountId, setUpdatingAccountId] = useState<string | null>(
    null
  );

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [role, setRole] = useState("");
  const [active, setActive] = useState("");
  const [page, setPage] = useState(1);

  const fetchAccounts = useCallback(async () => {
    const token = sessionStorage.getItem("lexguard_admin_access_token");

    if (!token) {
      setError("Authentication required. Please log in again.");
      setLoading(false);
      return;
    }

    setLoading(true);
    setError("");

    try {
      const params = new URLSearchParams({
        page: String(page),
        page_size: "10",
      });

      if (search.trim()) params.set("search", search.trim());
      if (role) params.set("role", role);
      if (active !== "") params.set("is_active", active);

      const response = await fetch(
        `${API_URL}/admin/accounts?${params.toString()}`,
        {
          method: "GET",
          headers: {
            Accept: "application/json",
            Authorization: `Bearer ${token}`,
          },
        }
      );

      if (response.status === 401) {
        throw new Error("Your session has expired. Please log in again.");
      }

      if (response.status === 403) {
        throw new Error("Administrator permission is required.");
      }

      if (!response.ok) {
        const result = await response.json().catch(() => null);

        throw new Error(
          result?.error?.message ||
            result?.detail?.message ||
            result?.detail ||
            "Failed to load accounts."
        );
      }

      const result: AccountResponse = await response.json();
      setData(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "An unexpected error occurred."
      );
    } finally {
      setLoading(false);
    }
  }, [page, search, role, active]);

  useEffect(() => {
    fetchAccounts();
  }, [fetchAccounts]);

  async function handleAccountStatusToggle(account: Account) {
    const nextStatus = !account.is_active;

    if (
      account.is_active &&
      !window.confirm(
        `Are you sure you want to deactivate ${account.email}?`
      )
    ) {
      return;
    }

    const token = sessionStorage.getItem("lexguard_admin_access_token");

    if (!token) {
      setError("Authentication required. Please log in again.");
      return;
    }

    setUpdatingAccountId(account.id);
    setError("");

    try {
      const response = await fetch(
        `${API_URL}/admin/accounts/${account.id}/status`,
        {
          method: "PATCH",
          headers: {
            Accept: "application/json",
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            is_active: nextStatus,
          }),
        }
      );

      const result = await response.json().catch(() => null);

      if (!response.ok) {
        const detail = result?.detail;

        throw new Error(
          result?.error?.message ||
            (typeof detail === "string" ? detail : detail?.message) ||
            "Failed to update account status."
        );
      }

      await fetchAccounts();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "An unexpected error occurred."
      );
    } finally {
      setUpdatingAccountId(null);
    }
  }

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    setSearch(searchInput);
  }

  function clearFilters() {
    setSearchInput("");
    setSearch("");
    setRole("");
    setActive("");
    setPage(1);
  }

  function formatDate(value: string) {
    return new Date(value).toLocaleString("en-US", {
      year: "numeric",
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function getRoleClass(value: string) {
    return value === "admin" ? "account-role-admin" : "account-role-user";
  }

  return (
    <AdminLayout>
      <div className="dashboard-page">
        <section className="dashboard-welcome">
          <div>
            <p className="section-eyebrow">MANAGEMENT</p>
            <h2>Account Management</h2>
            <p>
              View and monitor user accounts registered on the platform.
            </p>
          </div>
        </section>

        <section className="dashboard-panel" style={{ padding: "24px" }}>
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "16px",
              flexWrap: "wrap",
              marginBottom: "22px",
            }}
          >
            <div>
              <h3>Registered Accounts</h3>
              <p style={{ color: "#6B6B6B", marginTop: "6px" }}>
                {data
                  ? `${data.total} accounts found`
                  : "Manage platform accounts"}
              </p>
            </div>

            <button
              type="button"
              onClick={fetchAccounts}
              disabled={loading || updatingAccountId !== null}
              style={{
                padding: "10px 18px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
                background: "#FFFFFF",
                cursor:
                  loading || updatingAccountId !== null
                    ? "not-allowed"
                    : "pointer",
              }}
            >
              {loading ? "Refreshing..." : "Refresh"}
            </button>
          </div>

          <form
            onSubmit={handleSearch}
            style={{
              display: "flex",
              gap: "10px",
              flexWrap: "wrap",
              marginBottom: "16px",
            }}
          >
            <input
              type="text"
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Search by email address..."
              style={{
                flex: "1",
                minWidth: "220px",
                padding: "11px 14px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
              }}
            />

            <button
              type="submit"
              style={{
                padding: "10px 20px",
                border: "none",
                borderRadius: "8px",
                background: "#14203B",
                color: "#FFFFFF",
                cursor: "pointer",
              }}
            >
              Search
            </button>
          </form>

          <div
            style={{
              display: "flex",
              gap: "12px",
              flexWrap: "wrap",
              marginBottom: "20px",
            }}
          >
            <select
              value={role}
              onChange={(event) => {
                setRole(event.target.value);
                setPage(1);
              }}
              style={{
                padding: "10px 14px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
                background: "#FFFFFF",
              }}
            >
              <option value="">All roles</option>
              <option value="user">User</option>
              <option value="admin">Admin</option>
            </select>

            <select
              value={active}
              onChange={(event) => {
                setActive(event.target.value);
                setPage(1);
              }}
              style={{
                padding: "10px 14px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
                background: "#FFFFFF",
              }}
            >
              <option value="">All statuses</option>
              <option value="true">Active</option>
              <option value="false">Inactive</option>
            </select>

            <button
              type="button"
              onClick={clearFilters}
              style={{
                padding: "10px 14px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
                background: "#FFFFFF",
                cursor: "pointer",
              }}
            >
              Clear filters
            </button>
          </div>

          {error && (
            <div
              style={{
                padding: "14px",
                marginBottom: "16px",
                borderRadius: "8px",
                background: "#FEECEC",
                color: "#B42318",
              }}
            >
              {error}
            </div>
          )}

          <div style={{ overflowX: "auto" }}>
            <table
              style={{
                width: "100%",
                minWidth: "950px",
                borderCollapse: "collapse",
              }}
            >
              <thead>
                <tr style={{ background: "#F6F2EA", textAlign: "left" }}>
                  {[
                    "Account ID",
                    "Email Address",
                    "Role",
                    "Provider",
                    "Status",
                    "Created At",
                  ].map((heading) => (
                    <th
                      key={heading}
                      style={{
                        padding: "14px 12px",
                        color: "#6B6B6B",
                        fontSize: "12px",
                        whiteSpace: "nowrap",
                      }}
                    >
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>
                {loading && !data ? (
                  <tr>
                    <td
                      colSpan={6}
                      style={{ padding: "32px", textAlign: "center" }}
                    >
                      Loading accounts...
                    </td>
                  </tr>
                ) : data?.items.length ? (
                  data.items.map((account) => {
                    const updating = updatingAccountId === account.id;

                    return (
                      <tr
                        key={account.id}
                        style={{ borderBottom: "1px solid #EEEEEE" }}
                      >
                        <td
                          title={account.id}
                          style={{
                            padding: "14px 12px",
                            fontSize: "12px",
                            maxWidth: "150px",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                          }}
                        >
                          {account.id}
                        </td>

                        <td style={{ padding: "14px 12px" }}>
                          {account.email}
                        </td>

                        <td style={{ padding: "14px 12px" }}>
                          <span className={getRoleClass(account.role)}>
                            {account.role.toUpperCase()}
                          </span>
                        </td>

                        <td style={{ padding: "14px 12px" }}>
                          {account.auth_provider === "google"
                            ? "Google"
                            : "Local"}
                        </td>

                        <td style={{ padding: "14px 12px" }}>
                          <button
                            type="button"
                            role="switch"
                            aria-checked={account.is_active}
                            aria-label={
                              account.is_active
                                ? `Deactivate ${account.email}`
                                : `Activate ${account.email}`
                            }
                            title={
                              account.is_active
                                ? "Deactivate this account"
                                : "Activate this account"
                            }
                            onClick={() =>
                              handleAccountStatusToggle(account)
                            }
                            disabled={
                              updatingAccountId !== null || loading
                            }
                            style={{
                              width: "44px",
                              height: "24px",
                              padding: "3px",
                              border: "none",
                              borderRadius: "999px",
                              background: account.is_active
                                ? "#4F956F"
                                : "#D8D2C0",
                              display: "flex",
                              alignItems: "center",
                              justifyContent: account.is_active
                                ? "flex-end"
                                : "flex-start",
                              cursor:
                                updatingAccountId !== null || loading
                                  ? "not-allowed"
                                  : "pointer",
                              opacity:
                                updatingAccountId !== null || loading
                                  ? 0.6
                                  : 1,
                              transition: "background 0.2s ease",
                            }}
                          >
                            <span
                              style={{
                                display: "block",
                                width: "18px",
                                height: "18px",
                                borderRadius: "50%",
                                background: "#FFFFFF",
                                boxShadow: "0 1px 3px rgba(0, 0, 0, 0.2)",
                                transition: "all 0.2s ease",
                              }}
                            />
                          </button>

                          {updating && (
                            <span
                              style={{
                                marginLeft: "8px",
                                fontSize: "12px",
                              }}
                            >
                              Updating...
                            </span>
                          )}
                        </td>

                        <td
                          style={{
                            padding: "14px 12px",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {formatDate(account.created_at)}
                        </td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td
                      colSpan={6}
                      style={{
                        padding: "36px",
                        textAlign: "center",
                        color: "#6B6B6B",
                      }}
                    >
                      {error
                        ? "Unable to load accounts."
                        : "No accounts found."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "12px",
              flexWrap: "wrap",
              marginTop: "20px",
            }}
          >
            <p style={{ color: "#6B6B6B", fontSize: "14px" }}>
              Page {data?.page ?? page} of {data?.total_pages ?? 0}
              {" · "}
              {data?.total ?? 0} total accounts
            </p>

            <div style={{ display: "flex", gap: "8px" }}>
              <button
                type="button"
                disabled={!data || page <= 1 || loading}
                onClick={() => setPage((current) => current - 1)}
                style={{
                  padding: "9px 16px",
                  border: "1px solid #D8D8D8",
                  borderRadius: "8px",
                  background: "#FFFFFF",
                  cursor: "pointer",
                  opacity: !data || page <= 1 || loading ? 0.5 : 1,
                }}
              >
                Previous
              </button>

              <button
                type="button"
                disabled={!data || page >= data.total_pages || loading}
                onClick={() => setPage((current) => current + 1)}
                style={{
                  padding: "9px 16px",
                  border: "1px solid #D8D8D8",
                  borderRadius: "8px",
                  background: "#FFFFFF",
                  cursor: "pointer",
                  opacity:
                    !data || page >= data.total_pages || loading ? 0.5 : 1,
                }}
              >
                Next
              </button>
            </div>
          </div>
        </section>
      </div>
    </AdminLayout>
  );
}

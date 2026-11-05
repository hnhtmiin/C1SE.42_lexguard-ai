
"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import AdminLayout from "../../components/admin-layout";

const API_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api"
).replace(/\/+$/, "");

interface AnalysisItem {
  session_id: string;
  contract_type: string;
  source_type: string;
  status: string;
  created_at: string;
  completed_at: string | null;
  total_clauses: number;
  high_risk: number;
  medium_risk: number;
  low_risk: number;
}

interface AnalysisResponse {
  items: AnalysisItem[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export default function AnalysesPage() {
  const [data, setData] = useState<AnalysisResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [contractType, setContractType] = useState("");
  const [page, setPage] = useState(1);

  const fetchAnalyses = useCallback(async () => {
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
      if (status) params.set("status", status);
      if (contractType) params.set("contract_type", contractType);

      const response = await fetch(
        `${API_URL}/admin/analyses?${params.toString()}`,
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
        throw new Error("You do not have permission to access this page.");
      }

      if (!response.ok) {
        const result = await response.json().catch(() => null);
        throw new Error(
          result?.error?.message ||
            result?.detail ||
            "Failed to load analysis records."
        );
      }

      const result: AnalysisResponse = await response.json();
      setData(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "An unexpected error occurred."
      );
    } finally {
      setLoading(false);
    }
  }, [page, search, status, contractType]);

  useEffect(() => {
    fetchAnalyses();
  }, [fetchAnalyses]);

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    setSearch(searchInput);
  }

  function handleFilterChange(
    setter: (value: string) => void,
    value: string
  ) {
    setter(value);
    setPage(1);
  }

  function formatDate(value: string | null) {
    if (!value) return "—";

    return new Date(value).toLocaleString("en-US", {
      year: "numeric",
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function formatLabel(value: string) {
    return value
      .replace(/_/g, " ")
      .replace(/\b\w/g, (char) => char.toUpperCase());
  }

  function getStatusClass(value: string) {
    switch (value.toLowerCase()) {
      case "completed":
        return "status-completed";
      case "failed":
        return "status-failed";
      case "analyzing":
        return "status-processing";
      case "extracted":
        return "status-extracted";
      default:
        return "";
    }
  }

  return (
    <AdminLayout>
      <div className="dashboard-page">
        <section className="dashboard-welcome">
          <div>
            <p className="section-eyebrow">MANAGEMENT</p>
            <h2>Contract Analyses</h2>
            <p>
              Monitor and review contract analysis activities across the
              platform.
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
              marginBottom: "20px",
            }}
          >
            <div>
              <h3>Analysis Records</h3>
              <p style={{ color: "#6B6B6B", marginTop: "6px" }}>
                {data ? `${data.total} records found` : "View all analysis sessions"}
              </p>
            </div>

            <button
              type="button"
              onClick={fetchAnalyses}
              disabled={loading}
              style={{
                padding: "10px 18px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
                background: "#FFFFFF",
                cursor: loading ? "not-allowed" : "pointer",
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
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              placeholder="Search by session ID..."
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
              value={status}
              onChange={(event) =>
                handleFilterChange(setStatus, event.target.value)
              }
              style={{
                padding: "10px 14px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
                background: "#FFFFFF",
              }}
            >
              <option value="">All statuses</option>
              <option value="extracted">Extracted</option>
              <option value="analyzing">Analyzing</option>
              <option value="completed">Completed</option>
              <option value="failed">Failed</option>
            </select>

            <select
              value={contractType}
              onChange={(event) =>
                handleFilterChange(setContractType, event.target.value)
              }
              style={{
                padding: "10px 14px",
                border: "1px solid #D8D8D8",
                borderRadius: "8px",
                background: "#FFFFFF",
              }}
            >
              <option value="">All contract types</option>
              <option value="labor">Labor</option>
              <option value="lease">Lease</option>
            </select>

            <button
              type="button"
              onClick={() => {
                setSearchInput("");
                setSearch("");
                setStatus("");
                setContractType("");
                setPage(1);
              }}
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
                borderCollapse: "collapse",
                minWidth: "1050px",
              }}
            >
              <thead>
                <tr style={{ background: "#F6F2EA", textAlign: "left" }}>
                  {[
                    "Session ID",
                    "Contract",
                    "Source",
                    "Status",
                    "Total Clauses",
                    "High Risk",
                    "Medium Risk",
                    "Low Risk",
                    "Created At",
                  ].map((heading) => (
                    <th
                      key={heading}
                      style={{
                        padding: "14px 12px",
                        fontSize: "12px",
                        color: "#6B6B6B",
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
                    <td colSpan={9} style={{ padding: "32px", textAlign: "center" }}>
                      Loading analysis records...
                    </td>
                  </tr>
                ) : data?.items.length ? (
                  data.items.map((item) => (
                    <tr
                      key={item.session_id}
                      style={{ borderBottom: "1px solid #EEEEEE" }}
                    >
                      <td
                        title={item.session_id}
                        style={{
                          padding: "14px 12px",
                          fontSize: "12px",
                          maxWidth: "160px",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                        }}
                      >
                        {item.session_id}
                      </td>
                      <td style={{ padding: "14px 12px" }}>
                        {formatLabel(item.contract_type)}
                      </td>
                      <td style={{ padding: "14px 12px" }}>
                        {formatLabel(item.source_type)}
                      </td>
                      <td style={{ padding: "14px 12px" }}>
                        <span className={getStatusClass(item.status)}>
                          {formatLabel(item.status)}
                        </span>
                      </td>
                      <td style={{ padding: "14px 12px", textAlign: "center" }}>
                        {item.total_clauses}
                      </td>
                      <td style={{ padding: "14px 12px", textAlign: "center", color: "#DC2626" }}>
                        {item.high_risk}
                      </td>
                      <td style={{ padding: "14px 12px", textAlign: "center", color: "#D97706" }}>
                        {item.medium_risk}
                      </td>
                      <td style={{ padding: "14px 12px", textAlign: "center", color: "#16A34A" }}>
                        {item.low_risk}
                      </td>
                      <td style={{ padding: "14px 12px", whiteSpace: "nowrap" }}>
                        {formatDate(item.created_at)}
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td
                      colSpan={9}
                      style={{
                        padding: "36px",
                        textAlign: "center",
                        color: "#6B6B6B",
                      }}
                    >
                      {error
                        ? "Unable to load analysis records."
                        : "No analysis records found."}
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
              {data?.total ?? 0} total records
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

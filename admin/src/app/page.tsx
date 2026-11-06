
"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import AdminLayout from "../components/admin-layout";

const API_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api"
).replace(/\/+$/, "");

type RiskItem = {
  risk_level: string;
  count: number;
};

type ContractItem = {
  contract_type: string;
  count: number;
};

type TrendItem = {
  date: string | null;
  count: number;
};

type ViolationItem = {
  category: string;
  count: number;
};

type OverviewResponse = {
  total_analyses: number;
  total_clauses: number;
  total_violations: number;
  risk_distribution: RiskItem[];
};

type RisksResponse = {
  distribution: RiskItem[];
  total_clauses: number;
};

type ContractsResponse = {
  distribution: ContractItem[];
  total_analyses: number;
};

type TrendsResponse = {
  period: string;
  data: TrendItem[];
};

type ViolationsResponse = {
  total_violations: number;
  categories: ViolationItem[];
};

type DashboardData = {
  overview: OverviewResponse;
  risks: RisksResponse;
  contracts: ContractsResponse;
  trends: TrendsResponse;
  violations: ViolationsResponse;
};

const emptyDashboard: DashboardData = {
  overview: {
    total_analyses: 0,
    total_clauses: 0,
    total_violations: 0,
    risk_distribution: [],
  },
  risks: {
    distribution: [],
    total_clauses: 0,
  },
  contracts: {
    distribution: [],
    total_analyses: 0,
  },
  trends: {
    period: "week",
    data: [],
  },
  violations: {
    total_violations: 0,
    categories: [],
  },
};

async function fetchAdminAPI<T>(
  endpoint: string,
  token: string
): Promise<T> {
  const response = await fetch(`${API_URL}${endpoint}`, {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
    },
    cache: "no-store",
  });

  const result = await response.json().catch(() => null);

  if (!response.ok) {
    const message =
      result?.detail ||
      result?.error?.message ||
      `Request failed with status ${response.status}`;

    throw new Error(
      typeof message === "string"
        ? message
        : JSON.stringify(message)
    );
  }

  return result as T;
}

function formatNumber(value: number): string {
  return new Intl.NumberFormat("en-US").format(value || 0);
}

function formatLabel(value: string): string {
  return value
    .replace(/[_-]/g, " ")
    .replace(/\b\w/g, (character) => character.toUpperCase());
}

function formatDate(value: string | null, period: string): string {
  if (!value) return "Unknown";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return value;

  if (period === "month") {
    return date.toLocaleDateString("en-US", {
      month: "short",
      year: "numeric",
    });
  }

  if (period === "week") {
    return date.toLocaleDateString("en-US", {
      day: "2-digit",
      month: "short",
    });
  }

  return date.toLocaleDateString("en-US", {
    weekday: "short",
    day: "2-digit",
  });
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="dashboard-empty">
      <span className="empty-icon">▤</span>
      <p>{message}</p>
    </div>
  );
}

function RiskColor({ level }: { level: string }) {
  const normalized = level.toLowerCase();

  if (normalized.includes("critical")) return "critical";
  if (normalized.includes("high")) return "high";
  if (normalized.includes("medium")) return "medium";
  if (normalized.includes("low")) return "low";

  return "unknown";
}

export default function DashboardPage() {
  const router = useRouter();

  const [token, setToken] = useState("");
  const [period, setPeriod] = useState("week");
  const [dashboard, setDashboard] =
    useState<DashboardData>(emptyDashboard);

  const [loading, setLoading] = useState(true);
  const [hasLoaded, setHasLoaded] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const storedToken = sessionStorage.getItem(
      "lexguard_admin_access_token"
    );

    if (!storedToken) {
      router.replace("/login");
      return;
    }

    setToken(storedToken);
  }, [router]);

  const loadDashboard = useCallback(
    async (showRefresh = false) => {
      if (!token) return;

      if (showRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      try {
        const [
          overview,
          risks,
          contracts,
          trends,
          violations,
        ] = await Promise.all([
          fetchAdminAPI<OverviewResponse>(
            "/admin/stats/overview",
            token
          ),
          fetchAdminAPI<RisksResponse>(
            "/admin/stats/risks",
            token
          ),
          fetchAdminAPI<ContractsResponse>(
            "/admin/stats/contracts",
            token
          ),
          fetchAdminAPI<TrendsResponse>(
            `/admin/stats/trends?period=${period}`,
            token
          ),
          fetchAdminAPI<ViolationsResponse>(
            "/admin/stats/violations",
            token
          ),
        ]);

        setDashboard({
          overview,
          risks,
          contracts,
          trends,
          violations,
        });
      } catch (err) {
        if (err instanceof Error) {
          setError(err.message);

          if (
            err.message.toLowerCase().includes("unauthorized") ||
            err.message.includes("401")
          ) {
            sessionStorage.removeItem(
              "lexguard_admin_access_token"
            );
            sessionStorage.removeItem("lexguard_admin_user");
            router.replace("/login");
          }
        } else {
          setError("Unable to load dashboard data.");
        }
      } finally {
        setLoading(false);
        setRefreshing(false);
        setHasLoaded(true);
      }
    },
    [token, period, router]
  );

  useEffect(() => {
    if (token) {
      loadDashboard();
    }
  }, [token, loadDashboard]);

  const averageClauses =
    dashboard.overview.total_analyses > 0
      ? (
          dashboard.overview.total_clauses /
          dashboard.overview.total_analyses
        ).toFixed(1)
      : "0";

  const maximumTrend = Math.max(
    1,
    ...dashboard.trends.data.map((item) => item.count)
  );

  const maximumViolation = Math.max(
    1,
    ...dashboard.violations.categories.map((item) => item.count)
  );

  const maximumContract = Math.max(
    1,
    ...dashboard.contracts.distribution.map((item) => item.count)
  );

  if (loading && !hasLoaded) {
    return (
      <AdminLayout>
        <div className="dashboard-loading">
          <div className="loading-spinner" />
          <p>Loading dashboard...</p>
        </div>
      </AdminLayout>
    );
  }

  return (
    <AdminLayout>
      <div className="dashboard-page">
        <section className="dashboard-welcome">
          <div>
            <p className="section-eyebrow">OVERVIEW</p>
            <h2>Welcome back, Administrator</h2>
            <p>
              Monitor contract analysis and legal risk statistics.
            </p>
          </div>

          <div className="dashboard-actions">
            <div className="dashboard-date">
              <span>▣</span>
              {new Date().toLocaleDateString("en-US", {
                day: "2-digit",
                month: "long",
                year: "numeric",
              })}
            </div>

            <button
              type="button"
              className="dashboard-refresh"
              onClick={() => loadDashboard(true)}
              disabled={refreshing || loading}
            >
              {refreshing ? "Refreshing..." : "↻ Refresh"}
            </button>
          </div>
        </section>

        {error && (
          <div className="dashboard-error" role="alert">
            <span>ⓘ</span>
            <div>
              <strong>Unable to load dashboard data</strong>
              <p>{error}</p>
            </div>
            <button
              type="button"
              onClick={() => loadDashboard(true)}
            >
              Retry
            </button>
          </div>
        )}

        <section className="statistics-grid">
          <article className="stat-card">
            <div className="stat-card-top">
              <span className="stat-label">Total Analyses</span>
              <div className="stat-icon blue">⌕</div>
            </div>
            <h3>
              {formatNumber(dashboard.overview.total_analyses)}
            </h3>
            <div className="stat-footer">
              <span>Completed contract analyses</span>
            </div>
          </article>

          <article className="stat-card">
            <div className="stat-card-top">
              <span className="stat-label">Total Clauses</span>
              <div className="stat-icon gold">▤</div>
            </div>
            <h3>
              {formatNumber(dashboard.overview.total_clauses)}
            </h3>
            <div className="stat-footer">
              <span>Recorded analyzed clauses</span>
            </div>
          </article>

          <article className="stat-card">
            <div className="stat-card-top">
              <span className="stat-label">Total Violations</span>
              <div className="stat-icon purple">⚑</div>
            </div>
            <h3>
              {formatNumber(dashboard.overview.total_violations)}
            </h3>
            <div className="stat-footer">
              <span>Clauses with recorded violations</span>
            </div>
          </article>

          <article className="stat-card">
            <div className="stat-card-top">
              <span className="stat-label">
                Average Clauses / Analysis
              </span>
              <div className="stat-icon green">◫</div>
            </div>
            <h3>{averageClauses}</h3>
            <div className="stat-footer">
              <span>Average recorded clauses</span>
            </div>
          </article>
        </section>

        <section className="dashboard-main-grid">
          <article className="dashboard-panel activity-chart-panel">
            <div className="panel-heading">
              <div>
                <h3>Analysis Trends</h3>
                <p>Number of analyses over time</p>
              </div>

              <select
                className="dashboard-select"
                value={period}
                onChange={(event) => setPeriod(event.target.value)}
              >
                <option value="day">Daily</option>
                <option value="week">Weekly</option>
                <option value="month">Monthly</option>
              </select>
            </div>

            {dashboard.trends.data.length === 0 ? (
              <EmptyState message="No analysis trend data available yet." />
            ) : (
              <div className="activity-chart">
                {dashboard.trends.data.map((item, index) => (
                  <div
                    className="chart-column"
                    key={`${item.date}-${index}`}
                  >
                    <span className="chart-value">
                      {item.count}
                    </span>

                    <div className="chart-bar-wrapper">
                      <div
                        className="chart-bar"
                        style={{
                          height: `${Math.max(
                            5,
                            (item.count / maximumTrend) * 100
                          )}%`,
                        }}
                        title={`${item.count} analyses`}
                      />
                    </div>

                    <span>
                      {formatDate(item.date, period)}
                    </span>
                  </div>
                ))}
              </div>
            )}

            <div className="chart-legend">
              <span className="legend-dot" />
              <span>Contract analyses</span>
            </div>
          </article>

          <article className="dashboard-panel">
            <div className="panel-heading">
              <div>
                <h3>Risk Distribution</h3>
                <p>Analyzed clauses by risk level</p>
              </div>
              <span className="panel-period">
                {formatNumber(dashboard.risks.total_clauses)} Clauses
              </span>
            </div>

            {dashboard.risks.distribution.length === 0 ? (
              <EmptyState message="No risk data available yet." />
            ) : (
              <div className="distribution-list">
                {dashboard.risks.distribution.map((item) => {
                  const percentage =
                    dashboard.risks.total_clauses > 0
                      ? (item.count /
                          dashboard.risks.total_clauses) *
                        100
                      : 0;

                  const color = RiskColor({
                    level: item.risk_level,
                  });

                  return (
                    <div
                      className="distribution-item"
                      key={item.risk_level}
                    >
                      <div className="distribution-info">
                        <span className="distribution-name">
                          <span
                            className={`risk-dot ${color}`}
                          />
                          {formatLabel(item.risk_level)}
                        </span>
                        <strong>{formatNumber(item.count)}</strong>
                      </div>

                      <div className="distribution-track">
                        <div
                          className={`distribution-fill ${color}`}
                          style={{ width: `${percentage}%` }}
                        />
                      </div>

                      <span className="distribution-percent">
                        {percentage.toFixed(1)}%
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </article>
        </section>

        <section className="dashboard-secondary-grid">
          <article className="dashboard-panel">
            <div className="panel-heading">
              <div>
                <h3>Contract Statistics</h3>
                <p>Analyses grouped by contract type</p>
              </div>
              <span className="panel-period">
                {formatNumber(dashboard.contracts.total_analyses)} Analyses
              </span>
            </div>

            {dashboard.contracts.distribution.length === 0 ? (
              <EmptyState message="No contract statistics available yet." />
            ) : (
              <div className="horizontal-chart-list">
                {dashboard.contracts.distribution.map((item) => {
                  const percentage =
                    (item.count / maximumContract) * 100;

                  return (
                    <div
                      className="horizontal-chart-item"
                      key={item.contract_type}
                    >
                      <div className="horizontal-chart-heading">
                        <span>
                          {formatLabel(item.contract_type)}
                        </span>
                        <strong>{formatNumber(item.count)}</strong>
                      </div>

                      <div className="distribution-track">
                        <div
                          className="distribution-fill contract-fill"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </article>

          <article className="dashboard-panel">
            <div className="panel-heading">
              <div>
                <h3>Violation Categories</h3>
                <p>Recorded violations by category</p>
              </div>
              <span className="panel-period">
                {formatNumber(
                  dashboard.violations.total_violations
                )}{" "}
                Violations
              </span>
            </div>

            {dashboard.violations.categories.length === 0 ? (
              <EmptyState message="No violation categories available yet." />
            ) : (
              <div className="horizontal-chart-list">
                {dashboard.violations.categories.map((item) => {
                  const percentage =
                    (item.count / maximumViolation) * 100;

                  return (
                    <div
                      className="horizontal-chart-item"
                      key={item.category}
                    >
                      <div className="horizontal-chart-heading">
                        <span>{formatLabel(item.category)}</span>
                        <strong>{formatNumber(item.count)}</strong>
                      </div>

                      <div className="distribution-track">
                        <div
                          className="distribution-fill violation-fill"
                          style={{ width: `${percentage}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </article>
        </section>

        <p className="dashboard-data-note">
          Statistics are aggregated anonymously. No personal user
          information or individual contract content is displayed.
        </p>
      </div>
    </AdminLayout>
  );
}

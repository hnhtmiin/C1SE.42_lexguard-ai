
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

interface LegalSummary {
  total_documents: number;
  total_chunks: number;
  labor_documents: number;
  civil_documents: number;
}

interface LegalDocument {
  id: string;
  title: string;
  law_type: string;
  version: string | null;
  effective_date: string | null;
  source: string | null;
  total_chunks: number;
}

interface LegalDocumentResponse {
  items: LegalDocument[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

interface LegalChunk {
  id: string;
  legal_document_id: string;
  chapter: string | null;
  article_number: string;
  title: string | null;
  content: string;
}

interface LegalChunkResponse {
  items: LegalChunk[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export default function LegalCorpusPage() {
  const [summary, setSummary] = useState<LegalSummary | null>(null);
  const [data, setData] = useState<LegalDocumentResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [summaryError, setSummaryError] = useState("");
  const [error, setError] = useState("");

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [lawType, setLawType] = useState("");
  const [page, setPage] = useState(1);

  const [selectedDocument, setSelectedDocument] =
    useState<LegalDocument | null>(null);
  const [chunkData, setChunkData] =
    useState<LegalChunkResponse | null>(null);

  const [chunkSearchInput, setChunkSearchInput] = useState("");
  const [chunkSearch, setChunkSearch] = useState("");
  const [chunkPage, setChunkPage] = useState(1);

  const [chunkLoading, setChunkLoading] = useState(false);
  const [chunkError, setChunkError] = useState("");

  const getToken = () =>
    sessionStorage.getItem("lexguard_admin_access_token");

  const handleApiError = async (response: Response, fallback: string) => {
    if (response.status === 401) {
      throw new Error("Your session has expired. Please log in again.");
    }

    if (response.status === 403) {
      throw new Error("Administrator permission is required.");
    }

    if (response.status === 404) {
      throw new Error("The requested resource was not found.");
    }

    if (!response.ok) {
      const result = await response.json().catch(() => null);

      throw new Error(
        result?.error?.message ||
          result?.detail ||
          fallback
      );
    }
  };

  const fetchSummary = useCallback(async () => {
    const token = getToken();

    if (!token) {
      setSummaryError("Authentication required. Please log in again.");
      return;
    }

    setSummaryError("");

    try {
      const response = await fetch(
        `${API_URL}/admin/legal-corpus/summary`,
        {
          headers: {
            Accept: "application/json",
            Authorization: `Bearer ${token}`,
          },
        }
      );

      await handleApiError(response, "Failed to load legal corpus statistics.");

      const result: LegalSummary = await response.json();
      setSummary(result);
    } catch (err) {
      setSummaryError(
        err instanceof Error ? err.message : "An unexpected error occurred."
      );
    }
  }, []);

  const fetchDocuments = useCallback(async () => {
    const token = getToken();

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
      if (lawType) params.set("law_type", lawType);

      const response = await fetch(
        `${API_URL}/admin/legal-corpus/documents?${params.toString()}`,
        {
          headers: {
            Accept: "application/json",
            Authorization: `Bearer ${token}`,
          },
        }
      );

      await handleApiError(response, "Failed to load legal documents.");

      const result: LegalDocumentResponse = await response.json();
      setData(result);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "An unexpected error occurred."
      );
    } finally {
      setLoading(false);
    }
  }, [page, search, lawType]);

  const fetchChunks = useCallback(async () => {
    if (!selectedDocument) return;

    const token = getToken();

    if (!token) {
      setChunkError("Authentication required. Please log in again.");
      setChunkLoading(false);
      return;
    }

    setChunkLoading(true);
    setChunkError("");

    try {
      const params = new URLSearchParams({
        page: String(chunkPage),
        page_size: "10",
      });

      if (chunkSearch.trim()) {
        params.set("search", chunkSearch.trim());
      }

      const response = await fetch(
        `${API_URL}/admin/legal-corpus/documents/${selectedDocument.id}/chunks?${params.toString()}`,
        {
          headers: {
            Accept: "application/json",
            Authorization: `Bearer ${token}`,
          },
        }
      );

      await handleApiError(response, "Failed to load legal articles.");

      const result: LegalChunkResponse = await response.json();
      setChunkData(result);
    } catch (err) {
      setChunkError(
        err instanceof Error ? err.message : "An unexpected error occurred."
      );
    } finally {
      setChunkLoading(false);
    }
  }, [selectedDocument, chunkPage, chunkSearch]);

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  useEffect(() => {
    fetchChunks();
  }, [fetchChunks]);

  function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPage(1);
    setSearch(searchInput);
  }

  function handleChunkSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setChunkPage(1);
    setChunkSearch(chunkSearchInput);
  }

  function clearFilters() {
    setSearchInput("");
    setSearch("");
    setLawType("");
    setPage(1);
  }

  function openDocument(document: LegalDocument) {
    setSelectedDocument(document);
    setChunkData(null);
    setChunkSearchInput("");
    setChunkSearch("");
    setChunkPage(1);
    setChunkError("");
  }

  function closeDocument() {
    setSelectedDocument(null);
    setChunkData(null);
    setChunkSearchInput("");
    setChunkSearch("");
    setChunkPage(1);
  }

  function formatDate(value: string | null) {
    if (!value) return "Not specified";

    return new Date(value).toLocaleDateString("en-US", {
      year: "numeric",
      month: "short",
      day: "2-digit",
    });
  }

  function formatLawType(value: string) {
    switch (value.toLowerCase()) {
      case "labor":
        return "Labor Law";
      case "civil":
        return "Civil Law";
      default:
        return value;
    }
  }

  const cardStyle = {
    padding: "22px",
    background: "#FFFFFF",
    border: "1px solid #EEEEEE",
    borderRadius: "12px",
    flex: "1",
    minWidth: "180px",
  } as const;

  const labelStyle = {
    color: "#6B6B6B",
    fontSize: "13px",
    marginBottom: "10px",
  } as const;

  const valueStyle = {
    color: "#14203B",
    fontSize: "28px",
    fontWeight: 700,
  } as const;

  const inputStyle = {
    padding: "11px 14px",
    border: "1px solid #D8D8D8",
    borderRadius: "8px",
    background: "#FFFFFF",
  } as const;

  const secondaryButtonStyle = {
    padding: "10px 16px",
    border: "1px solid #D8D8D8",
    borderRadius: "8px",
    background: "#FFFFFF",
    cursor: "pointer",
  } as const;

  const primaryButtonStyle = {
    padding: "10px 18px",
    border: "none",
    borderRadius: "8px",
    background: "#14203B",
    color: "#FFFFFF",
    cursor: "pointer",
  } as const;

  return (
    <AdminLayout>
      <div className="dashboard-page">
        <section className="dashboard-welcome">
          <div>
            <p className="section-eyebrow">MANAGEMENT</p>
            <h2>Legal Corpus Management</h2>
            <p>
              Browse legal documents and review the articles used by the
              LexGuard legal knowledge base.
            </p>
          </div>
        </section>

        {summaryError && (
          <div
            style={{
              padding: "14px",
              marginBottom: "16px",
              borderRadius: "8px",
              background: "#FEECEC",
              color: "#B42318",
            }}
          >
            {summaryError}
          </div>
        )}

        {/* SUMMARY CARDS */}

        <section
          style={{
            display: "flex",
            gap: "16px",
            flexWrap: "wrap",
            marginBottom: "24px",
          }}
        >
          <div style={cardStyle}>
            <p style={labelStyle}>Total Documents</p>
            <p style={valueStyle}>
              {summary?.total_documents ?? "—"}
            </p>
          </div>

          <div style={cardStyle}>
            <p style={labelStyle}>Total Legal Chunks</p>
            <p style={valueStyle}>
              {summary?.total_chunks ?? "—"}
            </p>
          </div>

          <div style={cardStyle}>
            <p style={labelStyle}>Labor Laws</p>
            <p style={valueStyle}>
              {summary?.labor_documents ?? "—"}
            </p>
          </div>

          <div style={cardStyle}>
            <p style={labelStyle}>Civil Laws</p>
            <p style={valueStyle}>
              {summary?.civil_documents ?? "—"}
            </p>
          </div>
        </section>

        {/* DOCUMENT DETAILS */}

        {selectedDocument ? (
          <section
            className="dashboard-panel"
            style={{ padding: "24px" }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-start",
                gap: "16px",
                flexWrap: "wrap",
                marginBottom: "24px",
              }}
            >
              <div>
                <button
                  type="button"
                  onClick={closeDocument}
                  style={{
                    ...secondaryButtonStyle,
                    marginBottom: "16px",
                  }}
                >
                  ← Back to Documents
                </button>

                <h3>{selectedDocument.title}</h3>

                <p style={{ color: "#6B6B6B", marginTop: "8px" }}>
                  {formatLawType(selectedDocument.law_type)}
                  {" · "}
                  {selectedDocument.version || "Version not specified"}
                </p>
              </div>

              <span
                style={{
                  padding: "7px 12px",
                  borderRadius: "20px",
                  background: "#F2F4F7",
                  color: "#344054",
                  fontSize: "12px",
                  fontWeight: 600,
                }}
              >
                {chunkData?.total ?? selectedDocument.total_chunks} Articles
              </span>
            </div>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
                gap: "12px",
                padding: "18px",
                background: "#F9FAFB",
                borderRadius: "10px",
                marginBottom: "24px",
              }}
            >
              <div>
                <p style={labelStyle}>Document Type</p>
                <strong>{formatLawType(selectedDocument.law_type)}</strong>
              </div>

              <div>
                <p style={labelStyle}>Version</p>
                <strong>{selectedDocument.version || "Not specified"}</strong>
              </div>

              <div>
                <p style={labelStyle}>Effective Date</p>
                <strong>{formatDate(selectedDocument.effective_date)}</strong>
              </div>

              <div>
                <p style={labelStyle}>Source</p>
                <strong>{selectedDocument.source || "Not specified"}</strong>
              </div>
            </div>

            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
                gap: "12px",
                flexWrap: "wrap",
                marginBottom: "18px",
              }}
            >
              <div>
                <h3>Legal Articles</h3>
                <p style={{ color: "#6B6B6B", marginTop: "6px" }}>
                  Search by chapter, article number, title, or content.
                </p>
              </div>

              <button
                type="button"
                onClick={fetchChunks}
                disabled={chunkLoading}
                style={secondaryButtonStyle}
              >
                {chunkLoading ? "Refreshing..." : "Refresh"}
              </button>
            </div>

            <form
              onSubmit={handleChunkSearch}
              style={{
                display: "flex",
                gap: "10px",
                flexWrap: "wrap",
                marginBottom: "18px",
              }}
            >
              <input
                value={chunkSearchInput}
                onChange={(event) =>
                  setChunkSearchInput(event.target.value)
                }
                placeholder="Search legal articles..."
                style={{ ...inputStyle, flex: 1, minWidth: "220px" }}
              />

              <button type="submit" style={primaryButtonStyle}>
                Search
              </button>

              <button
                type="button"
                onClick={() => {
                  setChunkSearchInput("");
                  setChunkSearch("");
                  setChunkPage(1);
                }}
                style={secondaryButtonStyle}
              >
                Clear
              </button>
            </form>

            {chunkError && (
              <div
                style={{
                  padding: "14px",
                  marginBottom: "16px",
                  borderRadius: "8px",
                  background: "#FEECEC",
                  color: "#B42318",
                }}
              >
                {chunkError}
              </div>
            )}

            <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
              {chunkLoading && !chunkData ? (
                <p style={{ padding: "30px", textAlign: "center" }}>
                  Loading legal articles...
                </p>
              ) : chunkData?.items.length ? (
                chunkData.items.map((chunk) => (
                  <article
                    key={chunk.id}
                    style={{
                      border: "1px solid #E8E8E8",
                      borderRadius: "10px",
                      padding: "18px",
                    }}
                  >
                    <div
                      style={{
                        display: "flex",
                        justifyContent: "space-between",
                        alignItems: "flex-start",
                        gap: "12px",
                        flexWrap: "wrap",
                        marginBottom: "12px",
                      }}
                    >
                      <div>
                        <p
                          style={{
                            color: "#C79A3C",
                            fontSize: "12px",
                            fontWeight: 700,
                            marginBottom: "6px",
                          }}
                        >
                          {chunk.chapter || "Chapter not specified"}
                        </p>

                        <h4 style={{ color: "#14203B" }}>
                          Article {chunk.article_number}
                          {chunk.title ? ` – ${chunk.title}` : ""}
                        </h4>
                      </div>
                    </div>

                    <p
                      style={{
                        color: "#444444",
                        lineHeight: 1.7,
                        whiteSpace: "pre-wrap",
                        overflowWrap: "anywhere",
                      }}
                    >
                      {chunk.content}
                    </p>
                  </article>
                ))
              ) : (
                <p
                  style={{
                    padding: "32px",
                    textAlign: "center",
                    color: "#6B6B6B",
                  }}
                >
                  {chunkError
                    ? "Unable to load legal articles."
                    : "No legal articles found."}
                </p>
              )}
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
                Page {chunkData?.page ?? chunkPage} of{" "}
                {chunkData?.total_pages ?? 0}
                {" · "}
                {chunkData?.total ?? 0} total articles
              </p>

              <div style={{ display: "flex", gap: "8px" }}>
                <button
                  type="button"
                  disabled={!chunkData || chunkPage <= 1 || chunkLoading}
                  onClick={() => setChunkPage((current) => current - 1)}
                  style={{
                    ...secondaryButtonStyle,
                    opacity:
                      !chunkData || chunkPage <= 1 || chunkLoading ? 0.5 : 1,
                  }}
                >
                  Previous
                </button>

                <button
                  type="button"
                  disabled={
                    !chunkData ||
                    chunkPage >= chunkData.total_pages ||
                    chunkLoading
                  }
                  onClick={() => setChunkPage((current) => current + 1)}
                  style={{
                    ...secondaryButtonStyle,
                    opacity:
                      !chunkData ||
                      chunkPage >= chunkData.total_pages ||
                      chunkLoading
                        ? 0.5
                        : 1,
                  }}
                >
                  Next
                </button>
              </div>
            </div>
          </section>
        ) : (
          /* DOCUMENT LIST */

          <section
            className="dashboard-panel"
            style={{ padding: "24px" }}
          >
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
                <h3>Legal Documents</h3>
                <p style={{ color: "#6B6B6B", marginTop: "6px" }}>
                  {data
                    ? `${data.total} documents found`
                    : "Browse the legal knowledge base"}
                </p>
              </div>

              <button
                type="button"
                onClick={() => {
                  fetchDocuments();
                  fetchSummary();
                }}
                disabled={loading}
                style={secondaryButtonStyle}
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
                placeholder="Search by document title or legal content..."
                style={{
                  ...inputStyle,
                  flex: 1,
                  minWidth: "220px",
                }}
              />

              <button type="submit" style={primaryButtonStyle}>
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
                value={lawType}
                onChange={(event) => {
                  setLawType(event.target.value);
                  setPage(1);
                }}
                style={inputStyle}
              >
                <option value="">All document types</option>
                <option value="labor">Labor Law</option>
                <option value="civil">Civil Law</option>
              </select>

              <button
                type="button"
                onClick={clearFilters}
                style={secondaryButtonStyle}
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
                      "Document Title",
                      "Type",
                      "Version",
                      "Effective Date",
                      "Legal Articles",
                      "Source",
                      "Actions",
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
                        colSpan={7}
                        style={{ padding: "32px", textAlign: "center" }}
                      >
                        Loading legal documents...
                      </td>
                    </tr>
                  ) : data?.items.length ? (
                    data.items.map((document) => (
                      <tr
                        key={document.id}
                        style={{ borderBottom: "1px solid #EEEEEE" }}
                      >
                        <td
                          style={{
                            padding: "14px 12px",
                            maxWidth: "260px",
                            fontWeight: 600,
                            color: "#14203B",
                          }}
                        >
                          {document.title}
                        </td>

                        <td style={{ padding: "14px 12px" }}>
                          <span
                            style={{
                              display: "inline-block",
                              padding: "5px 10px",
                              borderRadius: "20px",
                              background:
                                document.law_type === "labor"
                                  ? "#FFF4E5"
                                  : "#EEF4FF",
                              color:
                                document.law_type === "labor"
                                  ? "#B54708"
                                  : "#3538CD",
                              fontSize: "12px",
                              fontWeight: 600,
                              whiteSpace: "nowrap",
                            }}
                          >
                            {formatLawType(document.law_type)}
                          </span>
                        </td>

                        <td style={{ padding: "14px 12px" }}>
                          {document.version || "—"}
                        </td>

                        <td
                          style={{
                            padding: "14px 12px",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {formatDate(document.effective_date)}
                        </td>

                        <td style={{ padding: "14px 12px", textAlign: "center" }}>
                          {document.total_chunks}
                        </td>

                        <td
                          style={{
                            padding: "14px 12px",
                            maxWidth: "180px",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                          }}
                          title={document.source || ""}
                        >
                          {document.source || "—"}
                        </td>

                        <td style={{ padding: "14px 12px" }}>
                          <button
                            type="button"
                            onClick={() => openDocument(document)}
                            style={primaryButtonStyle}
                          >
                            View Details
                          </button>
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td
                        colSpan={7}
                        style={{
                          padding: "36px",
                          textAlign: "center",
                          color: "#6B6B6B",
                        }}
                      >
                        {error
                          ? "Unable to load legal documents."
                          : "No legal documents found."}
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
                {data?.total ?? 0} total documents
              </p>

              <div style={{ display: "flex", gap: "8px" }}>
                <button
                  type="button"
                  disabled={!data || page <= 1 || loading}
                  onClick={() => setPage((current) => current - 1)}
                  style={{
                    ...secondaryButtonStyle,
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
                    ...secondaryButtonStyle,
                    opacity:
                      !data || page >= data.total_pages || loading ? 0.5 : 1,
                  }}
                >
                  Next
                </button>
              </div>
            </div>
          </section>
        )}
      </div>
    </AdminLayout>
  );
}

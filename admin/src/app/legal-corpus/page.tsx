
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

interface PreviewArticle {
  chapter: string | null;
  article_number: string;
  title: string;
  content: string;
}

interface PreviewAppendix {
  appendix_number: string;
  title: string | null;
  content: string;
}

interface PreviewChanges {
  them: number;
  cap_nhat: number;
  khong_doi: number;
  xoa: number;
  phu_luc_them: number;
  phu_luc_cap_nhat: number;
  phu_luc_khong_doi: number;
  phu_luc_xoa: number;
}

interface LegalPreview {
  filename: string;
  file_type: string;
  title: string;
  law_type: string;
  version: string;
  effective_date: string | null;
  source: string | null;
  total_articles: number;
  total_chunks: number;
  total_appendices: number;
  articles: PreviewArticle[];
  appendices: PreviewAppendix[];
  warnings: string[];
  errors: string[];
  version_exists: boolean;
  suggested_action: "add" | "replace";
  changes: PreviewChanges;
}

interface SaveResult {
  success?: boolean;
  mode?: string;
  version?: string;
  them?: number;
  cap_nhat?: number;
  khong_doi?: number;
  xoa?: number;
  phu_luc_them?: number;
  phu_luc_cap_nhat?: number;
  phu_luc_khong_doi?: number;
  phu_luc_xoa?: number;
  [key: string]: unknown;
}

async function handleApiError(
  response: Response,
  fallback: string
): Promise<void> {
  if (response.status === 401) {
    throw new Error("Your session has expired. Please log in again.");
  }

  if (response.status === 403) {
    throw new Error("Administrator permission is required.");
  }

  if (response.ok) {
    return;
  }

  const result = await response.json().catch(() => null);

  const detail = result?.detail;
  const message =
    result?.error?.message ||
    (typeof detail === "string"
      ? detail
      : detail
        ? JSON.stringify(detail)
        : fallback);

  throw new Error(message);
}

export default function LegalCorpusPage() {
  // Existing document list
  const [summary, setSummary] = useState<LegalSummary | null>(null);
  const [data, setData] = useState<LegalDocumentResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [summaryError, setSummaryError] = useState("");
  const [error, setError] = useState("");

  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [lawType, setLawType] = useState("");
  const [page, setPage] = useState(1);

  // Existing document details
  const [selectedDocument, setSelectedDocument] =
    useState<LegalDocument | null>(null);
  const [chunkData, setChunkData] =
    useState<LegalChunkResponse | null>(null);
  const [chunkSearchInput, setChunkSearchInput] = useState("");
  const [chunkSearch, setChunkSearch] = useState("");
  const [chunkPage, setChunkPage] = useState(1);
  const [chunkLoading, setChunkLoading] = useState(false);
  const [chunkError, setChunkError] = useState("");

  // Upload and preview
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadLawType, setUploadLawType] = useState("labor");
  const [uploadVersion, setUploadVersion] = useState("");
  const [uploadEffectiveDate, setUploadEffectiveDate] = useState("");
  const [uploadSource, setUploadSource] = useState("");

  const [preview, setPreview] = useState<LegalPreview | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewError, setPreviewError] = useState("");
  const [saveLoading, setSaveLoading] = useState(false);
  const [saveError, setSaveError] = useState("");
  const [saveSuccess, setSaveSuccess] = useState<SaveResult | null>(null);

  const getToken = () =>
    sessionStorage.getItem("lexguard_admin_access_token");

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

      await handleApiError(
        response,
        "Failed to load legal corpus statistics."
      );

      const result: LegalSummary = await response.json();
      setSummary(result);
    } catch (err) {
      setSummaryError(
        err instanceof Error
          ? err.message
          : "An unexpected error occurred."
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
        err instanceof Error
          ? err.message
          : "An unexpected error occurred."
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
        err instanceof Error
          ? err.message
          : "An unexpected error occurred."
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

  // Preview must be repeated whenever upload metadata changes.
  function invalidatePreview() {
    setPreview(null);
    setPreviewError("");
    setSaveError("");
    setSaveSuccess(null);
  }

  function updateUploadFile(file: File | null) {
    setUploadFile(file);
    invalidatePreview();

    if (file && !uploadTitle.trim()) {
      setUploadTitle(file.name.replace(/\.[^.]+$/, ""));
    }
  }

  async function handlePreview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!uploadFile) {
      setPreviewError("Please select a PDF, DOCX, or TXT file.");
      return;
    }

    const token = getToken();

    if (!token) {
      setPreviewError("Authentication required. Please log in again.");
      return;
    }

    setPreviewLoading(true);
    setPreviewError("");
    setSaveError("");
    setSaveSuccess(null);
    setPreview(null);

    try {
      const formData = new FormData();
      formData.append("file", uploadFile);
      formData.append("title", uploadTitle.trim());
      formData.append("law_type", uploadLawType);
      formData.append("version", uploadVersion.trim());

      if (uploadEffectiveDate) {
        formData.append("effective_date", uploadEffectiveDate);
      }

      if (uploadSource.trim()) {
        formData.append("source", uploadSource.trim());
      }

      const response = await fetch(
        `${API_URL}/admin/legal-corpus/preview`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
          },
          body: formData,
        }
      );

      await handleApiError(response, "Failed to preview legal document.");

      const result: LegalPreview = await response.json();
      setPreview(result);
    } catch (err) {
      setPreviewError(
        err instanceof Error
          ? err.message
          : "An unexpected error occurred."
      );
    } finally {
      setPreviewLoading(false);
    }
  }

  async function handleSave() {
    if (!preview || !uploadFile) return;

    const token = getToken();

    if (!token) {
      setSaveError("Authentication required. Please log in again.");
      return;
    }

    setSaveLoading(true);
    setSaveError("");
    setSaveSuccess(null);

    try {
      const formData = new FormData();
      formData.append("file", uploadFile);
      formData.append("title", uploadTitle.trim());
      formData.append("law_type", uploadLawType);
      formData.append("version", uploadVersion.trim());
      formData.append("mode", preview.suggested_action);

      if (uploadEffectiveDate) {
        formData.append("effective_date", uploadEffectiveDate);
      }

      if (uploadSource.trim()) {
        formData.append("source", uploadSource.trim());
      }

      const response = await fetch(
        `${API_URL}/admin/legal-corpus/save`,
        {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`,
          },
          body: formData,
        }
      );

      await handleApiError(response, "Failed to save legal document.");

      const result: SaveResult = await response.json();
      setSaveSuccess(result);
      setPreview(null);

      await Promise.all([fetchSummary(), fetchDocuments()]);
    } catch (err) {
      setSaveError(
        err instanceof Error
          ? err.message
          : "An unexpected error occurred."
      );
    } finally {
      setSaveLoading(false);
    }
  }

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
    width: "100%",
    boxSizing: "border-box" as const,
  };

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

  const messageStyle = {
    padding: "14px",
    marginBottom: "16px",
    borderRadius: "8px",
  } as const;

  return (
    <AdminLayout>
      <div className="dashboard-page">
        <section className="dashboard-welcome">
          <div>
            <p className="section-eyebrow">MANAGEMENT</p>
            <h2>Legal Corpus Management</h2>
            <p>
              Upload, preview, add, and replace legal documents.
              Review the legal documents currently stored in PostgreSQL.
            </p>
          </div>
        </section>

        {summaryError && (
          <div
            style={{
              ...messageStyle,
              background: "#FEECEC",
              color: "#B42318",
            }}
          >
            {summaryError}
          </div>
        )}

        {/* SUMMARY */}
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

        {/* UPLOAD AND PREVIEW */}
        {!selectedDocument && (
          <section
            className="dashboard-panel"
            style={{ padding: "24px", marginBottom: "24px" }}
          >
            <div style={{ marginBottom: "20px" }}>
              <h3>Upload Legal Document</h3>
              <p style={{ color: "#6B6B6B", marginTop: "6px" }}>
                Select a PDF, DOCX, or TXT file. Preview the changes
                before saving them.
              </p>
            </div>

            <form onSubmit={handlePreview}>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                  gap: "16px",
                }}
              >
                <label>
                  <span style={{ ...labelStyle, display: "block" }}>
                    Document title *
                  </span>
                  <input
                    required
                    maxLength={255}
                    value={uploadTitle}
                    onChange={(event) => {
                      setUploadTitle(event.target.value);
                      invalidatePreview();
                    }}
                    placeholder="Enter legal document title"
                    style={inputStyle}
                  />
                </label>

                <label>
                  <span style={{ ...labelStyle, display: "block" }}>
                    Law type *
                  </span>
                  <select
                    required
                    value={uploadLawType}
                    onChange={(event) => {
                      setUploadLawType(event.target.value);
                      invalidatePreview();
                    }}
                    style={inputStyle}
                  >
                    <option value="labor">Labor Law</option>
                    <option value="civil">Civil Law</option>
                  </select>
                </label>

                <label>
                  <span style={{ ...labelStyle, display: "block" }}>
                    Version *
                  </span>
                  <input
                    required
                    maxLength={50}
                    value={uploadVersion}
                    onChange={(event) => {
                      setUploadVersion(event.target.value);
                      invalidatePreview();
                    }}
                    placeholder="Example: 45/2019/QH14"
                    style={inputStyle}
                  />
                </label>

                <label>
                  <span style={{ ...labelStyle, display: "block" }}>
                    Effective date
                  </span>
                  <input
                    type="date"
                    value={uploadEffectiveDate}
                    onChange={(event) => {
                      setUploadEffectiveDate(event.target.value);
                      invalidatePreview();
                    }}
                    style={inputStyle}
                  />
                </label>

                <label>
                  <span style={{ ...labelStyle, display: "block" }}>
                    Source
                  </span>
                  <input
                    maxLength={255}
                    value={uploadSource}
                    onChange={(event) => {
                      setUploadSource(event.target.value);
                      invalidatePreview();
                    }}
                    placeholder="Document source"
                    style={inputStyle}
                  />
                </label>

                <label>
                  <span style={{ ...labelStyle, display: "block" }}>
                    Legal document file *
                  </span>
                  <input
                    required
                    type="file"
                    accept=".pdf,.docx,.txt"
                    onChange={(event) =>
                      updateUploadFile(event.target.files?.[0] ?? null)
                    }
                    style={inputStyle}
                  />
                </label>
              </div>

              {uploadFile && (
                <p
                  style={{
                    marginTop: "12px",
                    color: "#475467",
                    fontSize: "13px",
                  }}
                >
                  Selected: {uploadFile.name} (
                  {(uploadFile.size / 1024 / 1024).toFixed(2)} MB)
                </p>
              )}

              {previewError && (
                <div
                  style={{
                    ...messageStyle,
                    marginTop: "16px",
                    background: "#FEECEC",
                    color: "#B42318",
                  }}
                >
                  {previewError}
                </div>
              )}

              <div style={{ marginTop: "18px" }}>
                <button
                  type="submit"
                  disabled={previewLoading || saveLoading}
                  style={{
                    ...primaryButtonStyle,
                    opacity: previewLoading || saveLoading ? 0.6 : 1,
                  }}
                >
                  {previewLoading ? "Generating preview..." : "Preview"}
                </button>
              </div>
            </form>

            {/* PREVIEW RESULT */}
            {preview && (
              <div
                style={{
                  marginTop: "28px",
                  paddingTop: "24px",
                  borderTop: "1px solid #EEEEEE",
                }}
              >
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
                    <h3>Preview Result</h3>
                    <p style={{ color: "#6B6B6B", marginTop: "6px" }}>
                      {preview.filename} · {preview.file_type.toUpperCase()}
                    </p>
                  </div>

                  <span
                    style={{
                      padding: "7px 12px",
                      borderRadius: "20px",
                      background:
                        preview.suggested_action === "replace"
                          ? "#FFF4E5"
                          : "#ECFDF3",
                      color:
                        preview.suggested_action === "replace"
                          ? "#B54708"
                          : "#027A48",
                      fontSize: "12px",
                      fontWeight: 700,
                    }}
                  >
                    {preview.suggested_action.toUpperCase()} SUGGESTED
                  </span>
                </div>

                {/* PREVIEW METADATA */}
                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
                    gap: "12px",
                    marginBottom: "20px",
                  }}
                >
                  <div style={cardStyle}>
                    <p style={labelStyle}>Articles found</p>
                    <p style={valueStyle}>{preview.total_articles}</p>
                  </div>

                  <div style={cardStyle}>
                    <p style={labelStyle}>Chunks found</p>
                    <p style={valueStyle}>{preview.total_chunks}</p>
                  </div>

                  <div style={cardStyle}>
                    <p style={labelStyle}>Appendices found</p>
                    <p style={valueStyle}>{preview.total_appendices ?? preview.appendices?.length ?? 0}</p>
                  </div>

                  <div style={cardStyle}>
                    <p style={labelStyle}>Version exists</p>
                    <p style={{ ...valueStyle, fontSize: "20px" }}>
                      {preview.version_exists ? "Yes" : "No"}
                    </p>
                  </div>
                </div>

                {/* ARTICLE CHANGE SUMMARY */}
                <h4 style={{ marginBottom: "12px" }}>
                  Article Change Summary
                </h4>

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))",
                    gap: "12px",
                    marginBottom: "20px",
                  }}
                >
                  {[
                    ["To add", preview.changes.them],
                    ["To update", preview.changes.cap_nhat],
                    ["Unchanged", preview.changes.khong_doi],
                    ["To delete", preview.changes.xoa],
                  ].map(([label, count]) => (
                    <div
                      key={String(label)}
                      style={{
                        padding: "14px",
                        border: "1px solid #EEEEEE",
                        borderRadius: "8px",
                      }}
                    >
                      <p style={labelStyle}>{label}</p>
                      <strong style={{ fontSize: "22px", color: "#14203B" }}>
                        {count}
                      </strong>
                    </div>
                  ))}
                </div>

                {/* APPENDIX CHANGE SUMMARY */}
                <h4 style={{ marginBottom: "12px" }}>
                  Appendix Change Summary
                </h4>

                <div
                  style={{
                    display: "grid",
                    gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))",
                    gap: "12px",
                    marginBottom: "20px",
                  }}
                >
                  {[
                    ["To add", preview.changes.phu_luc_them],
                    ["To update", preview.changes.phu_luc_cap_nhat],
                    ["Unchanged", preview.changes.phu_luc_khong_doi],
                    ["To delete", preview.changes.phu_luc_xoa],
                  ].map(([label, count]) => (
                    <div
                      key={String(label)}
                      style={{
                        padding: "14px",
                        border: "1px solid #EEEEEE",
                        borderRadius: "8px",
                      }}
                    >
                      <p style={labelStyle}>{label}</p>
                      <strong style={{ fontSize: "22px", color: "#14203B" }}>
                        {count}
                      </strong>
                    </div>
                  ))}
                </div>

                {preview.errors.length > 0 && (
                  <div
                    style={{
                      ...messageStyle,
                      background: "#FEECEC",
                      color: "#B42318",
                    }}
                  >
                    <strong>Preview errors</strong>
                    <ul style={{ paddingLeft: "20px", marginTop: "8px" }}>
                      {preview.errors.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {preview.warnings.length > 0 && (
                  <div
                    style={{
                      ...messageStyle,
                      background: "#FFFAEB",
                      color: "#B54708",
                    }}
                  >
                    <strong>Warnings</strong>
                    <ul style={{ paddingLeft: "20px", marginTop: "8px" }}>
                      {preview.warnings.map((item, index) => (
                        <li key={index}>{item}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* EXTRACTED ARTICLES */}
                <h4 style={{ marginBottom: "10px" }}>
                  Extracted Articles (first 5)
                </h4>

                <div
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: "10px",
                    marginBottom: "24px",
                  }}
                >
                  {preview.articles.slice(0, 5).map((article, index) => (
                    <article
                      key={`${article.article_number}-${index}`}
                      style={{
                        padding: "14px",
                        border: "1px solid #EEEEEE",
                        borderRadius: "8px",
                      }}
                    >
                      <strong>
                        Article {article.article_number}
                        {article.title ? ` — ${article.title}` : ""}
                      </strong>

                      {article.chapter && (
                        <p
                          style={{
                            color: "#6B6B6B",
                            fontSize: "12px",
                            marginTop: "5px",
                          }}
                        >
                          {article.chapter}
                        </p>
                      )}

                      <p
                        style={{
                          marginTop: "8px",
                          color: "#475467",
                          whiteSpace: "pre-wrap",
                          overflowWrap: "anywhere",
                          lineHeight: 1.6,
                        }}
                      >
                        {article.content.slice(0, 500)}
                        {article.content.length > 500 ? "..." : ""}
                      </p>
                    </article>
                  ))}

                  {preview.articles.length === 0 && (
                    <p style={{ color: "#6B6B6B" }}>
                      No articles were extracted.
                    </p>
                  )}
                </div>

                {/* EXTRACTED APPENDICES */}
                <h4 style={{ marginBottom: "10px" }}>
                  Extracted Appendices ({preview.total_appendices ?? preview.appendices?.length ?? 0})
                </h4>

                <div
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: "14px",
                    marginBottom: "24px",
                  }}
                >
                  {(preview.appendices ?? []).map((appendix, index) => (
                    <article
                      key={`${appendix.appendix_number}-${index}`}
                      style={{
                        border: "1px solid #D8E2F0",
                        borderRadius: "10px",
                        overflow: "hidden",
                      }}
                    >
                      <div
                        style={{
                          padding: "14px 16px",
                          background: "#F6F8FC",
                          borderBottom: "1px solid #D8E2F0",
                        }}
                      >
                        <strong style={{ color: "#14203B" }}>
                          Appendix {appendix.appendix_number}
                          {appendix.title ? ` — ${appendix.title}` : ""}
                        </strong>

                        <p
                          style={{
                            marginTop: "5px",
                            color: "#6B6B6B",
                            fontSize: "12px",
                          }}
                        >
                          {appendix.content.length.toLocaleString()} characters
                        </p>
                      </div>

                      <div
                        style={{
                          padding: "16px",
                          maxHeight: "480px",
                          overflowY: "auto",
                          background: "#FFFFFF",
                        }}
                      >
                        <pre
                          style={{
                            margin: 0,
                            whiteSpace: "pre-wrap",
                            overflowWrap: "anywhere",
                            fontFamily: "inherit",
                            fontSize: "14px",
                            lineHeight: 1.7,
                            color: "#344054",
                          }}
                        >
                          {appendix.content}
                        </pre>
                      </div>
                    </article>
                  ))}

                  {(!preview.appendices || preview.appendices.length === 0) && (
                    <div
                      style={{
                        padding: "18px",
                        border: "1px dashed #D8D8D8",
                        borderRadius: "8px",
                        color: "#6B6B6B",
                      }}
                    >
                      No appendices were extracted from this document.
                    </div>
                  )}
                </div>

                {saveError && (
                  <div
                    style={{
                      ...messageStyle,
                      background: "#FEECEC",
                      color: "#B42318",
                    }}
                  >
                    {saveError}
                  </div>
                )}

                <div
                  style={{
                    display: "flex",
                    gap: "12px",
                    flexWrap: "wrap",
                    alignItems: "center",
                  }}
                >
                  <button
                    type="button"
                    onClick={handleSave}
                    disabled={
                      saveLoading ||
                      previewLoading ||
                      preview.errors.length > 0
                    }
                    style={{
                      ...primaryButtonStyle,
                      opacity:
                        saveLoading || preview.errors.length > 0 ? 0.6 : 1,
                    }}
                  >
                    {saveLoading
                      ? "Saving..."
                      : `Confirm ${preview.suggested_action.toUpperCase()}`}
                  </button>

                  <button
                    type="button"
                    disabled={saveLoading}
                    onClick={() => {
                      setPreview(null);
                      setSaveError("");
                    }}
                    style={secondaryButtonStyle}
                  >
                    Cancel Preview
                  </button>

                  <span style={{ color: "#6B6B6B", fontSize: "13px" }}>
                    Saving writes to PostgreSQL only.
                  </span>
                </div>
              </div>
            )}

            {saveSuccess && (
              <div
                style={{
                  ...messageStyle,
                  marginTop: "20px",
                  background: "#ECFDF3",
                  color: "#027A48",
                }}
              >
                <strong>Legal document saved successfully.</strong>
                <pre
                  style={{
                    marginTop: "10px",
                    whiteSpace: "pre-wrap",
                    overflowWrap: "anywhere",
                    color: "#344054",
                    fontSize: "12px",
                  }}
                >
                  {JSON.stringify(saveSuccess, null, 2)}
                </pre>
              </div>
            )}
          </section>
        )}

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
                onChange={(event) => setChunkSearchInput(event.target.value)}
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
                  ...messageStyle,
                  background: "#FEECEC",
                  color: "#B42318",
                }}
              >
                {chunkError}
              </div>
            )}

            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: "14px",
              }}
            >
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
                      {chunk.title ? ` — ${chunk.title}` : ""}
                    </h4>

                    <p
                      style={{
                        color: "#444444",
                        lineHeight: 1.7,
                        whiteSpace: "pre-wrap",
                        overflowWrap: "anywhere",
                        marginTop: "12px",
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
                style={{ ...inputStyle, flex: 1, minWidth: "220px" }}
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
                style={{ ...inputStyle, width: "auto" }}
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
                  ...messageStyle,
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

                        <td
                          style={{
                            padding: "14px 12px",
                            textAlign: "center",
                          }}
                        >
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

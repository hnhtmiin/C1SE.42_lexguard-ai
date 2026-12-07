
"use client";

import { FormEvent, useEffect, useState } from "react";
import AdminLayout from "../../components/admin-layout";

const API_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api"
).replace(/\/+$/, "");

interface AdminProfile {
  id: string;
  email: string;
  role: string;
  name: string | null;
  gender: string | null;
  birth_date: string | null;
}

interface ApiError {
  detail?: string | { message?: string; code?: string };
  error?: {
    message?: string;
  };
}

const inputStyle = {
  width: "100%",
  height: "44px",
  padding: "0 13px",
  border: "1px solid #dedbd3",
  borderRadius: "8px",
  outline: "none",
  background: "#fff",
  color: "#1a1a1a",
  fontSize: "13px",
};

const labelStyle = {
  display: "block",
  marginBottom: "8px",
  color: "#14203b",
  fontSize: "11px",
  fontWeight: 700 as const,
  letterSpacing: "0.7px",
};

const buttonStyle = {
  minHeight: "42px",
  padding: "0 18px",
  border: "none",
  borderRadius: "8px",
  background: "#14203b",
  color: "#fff",
  fontSize: "12px",
  fontWeight: 600,
  cursor: "pointer",
};

function getErrorMessage(data: ApiError, fallback: string): string {
  if (typeof data.detail === "string") {
    return data.detail;
  }

  if (data.detail && typeof data.detail === "object") {
    return data.detail.message || data.detail.code || fallback;
  }

  return data.error?.message || fallback;
}

export default function SettingsPage() {
  const [profile, setProfile] = useState<AdminProfile | null>(null);

  const [name, setName] = useState("");
  const [gender, setGender] = useState("");
  const [birthDate, setBirthDate] = useState("");

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [loadingProfile, setLoadingProfile] = useState(true);
  const [savingProfile, setSavingProfile] = useState(false);
  const [changingPassword, setChangingPassword] = useState(false);

  const [profileError, setProfileError] = useState("");
  const [profileSuccess, setProfileSuccess] = useState("");

  const [passwordError, setPasswordError] = useState("");
  const [passwordSuccess, setPasswordSuccess] = useState("");

  async function apiRequest(
    path: string,
    method: string = "GET",
    body?: object
  ) {
    const token = sessionStorage.getItem("lexguard_admin_access_token");

    if (!token) {
      throw new Error("Your session has expired. Please log in again.");
    }

    const response = await fetch(`${API_URL}${path}`, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/json",
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });

    if (response.status === 204) {
      return null;
    }

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(
        getErrorMessage(
          data as ApiError,
          `Request failed (${response.status}).`
        )
      );
    }

    return data;
  }

  async function loadProfile() {
    setLoadingProfile(true);
    setProfileError("");

    try {
      const data = (await apiRequest(
        "/admin/settings/profile"
      )) as AdminProfile;

      setProfile(data);
      setName(data.name || "");
      setGender(data.gender || "");
      setBirthDate(data.birth_date || "");
    } catch (error) {
      setProfileError(
        error instanceof Error
          ? error.message
          : "Unable to load administrator profile."
      );
    } finally {
      setLoadingProfile(false);
    }
  }

  useEffect(() => {
    void loadProfile();
  }, []);

  async function handleUpdateProfile(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setProfileError("");
    setProfileSuccess("");

    if (!name.trim()) {
      setProfileError("Please enter your display name.");
      return;
    }

    setSavingProfile(true);

    try {
      const data = (await apiRequest(
        "/admin/settings/profile",
        "PUT",
        {
          name: name.trim(),
          gender: gender || null,
          birth_date: birthDate || null,
        }
      )) as AdminProfile;

      setProfile(data);
      setName(data.name || "");
      setGender(data.gender || "");
      setBirthDate(data.birth_date || "");

      setProfileSuccess("Your profile has been updated successfully.");
    } catch (error) {
      setProfileError(
        error instanceof Error
          ? error.message
          : "Unable to update profile."
      );
    } finally {
      setSavingProfile(false);
    }
  }

  async function handleChangePassword(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setPasswordError("");
    setPasswordSuccess("");

    if (!currentPassword || !newPassword || !confirmPassword) {
      setPasswordError("Please fill in all password fields.");
      return;
    }

    if (newPassword !== confirmPassword) {
      setPasswordError("New password and confirmation do not match.");
      return;
    }

    if (
      newPassword.length < 8 ||
      !/[A-Z]/.test(newPassword) ||
      !/[a-z]/.test(newPassword) ||
      !/[0-9]/.test(newPassword) ||
      !/[^A-Za-z0-9]/.test(newPassword)
    ) {
      setPasswordError(
        "Password must contain at least 8 characters, including uppercase, lowercase, a number and a special character."
      );
      return;
    }

    if (newPassword.length > 72) {
      setPasswordError("Password cannot exceed 72 characters.");
      return;
    }

    setChangingPassword(true);

    try {
      await apiRequest(
        "/admin/settings/password",
        "PATCH",
        {
          current_password: currentPassword,
          new_password: newPassword,
        }
      );

      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");

      setPasswordSuccess(
        "Password changed successfully. Please sign in again when your current session expires."
      );
    } catch (error) {
      setPasswordError(
        error instanceof Error
          ? error.message
          : "Unable to change password."
      );
    } finally {
      setChangingPassword(false);
    }
  }

  return (
    <AdminLayout>
      <main style={{ maxWidth: "1100px", margin: "0 auto" }}>
        <div style={{ marginBottom: "25px" }}>
          <p className="section-eyebrow">SYSTEM</p>

          <h2
            style={{
              marginBottom: "8px",
              color: "#14203b",
              fontSize: "23px",
              fontWeight: 700,
            }}
          >
            Account Settings
          </h2>

          <p style={{ color: "#777", fontSize: "12px", lineHeight: 1.7 }}>
            Manage your administrator profile and account security.
          </p>
        </div>

        {loadingProfile ? (
          <div className="dashboard-loading">
            <div className="loading-spinner" />
            <p>Loading administrator profile...</p>
          </div>
        ) : (
          <>
            {/* ACCOUNT INFORMATION */}
            <section style={sectionStyle}>
              <div style={sectionHeaderStyle}>
                <div>
                  <h3 style={sectionTitleStyle}>Profile Information</h3>
                  <p style={sectionDescriptionStyle}>
                    View and update your administrator information.
                  </p>
                </div>

                <div style={avatarStyle}>
                  {(profile?.name || profile?.email || "A")
                    .charAt(0)
                    .toUpperCase()}
                </div>
              </div>

              {profileError && (
                <div className="login-error" style={{ marginBottom: "18px" }}>
                  {profileError}
                  <button
                    type="button"
                    onClick={() => void loadProfile()}
                    style={{
                      display: "block",
                      marginTop: "8px",
                      border: "none",
                      background: "transparent",
                      color: "#14203b",
                      fontWeight: 700,
                      textDecoration: "underline",
                    }}
                  >
                    Retry
                  </button>
                </div>
              )}

              {profile && (
                <form onSubmit={handleUpdateProfile}>
                  <div style={formGridStyle}>
                    <div>
                      <label style={labelStyle}>EMAIL ADDRESS</label>
                      <input
                        value={profile.email}
                        disabled
                        style={disabledInputStyle}
                      />
                      <p style={helperStyle}>
                        Email address cannot be changed here.
                      </p>
                    </div>

                    <div>
                      <label style={labelStyle}>ACCOUNT ROLE</label>
                      <input
                        value={profile.role.toUpperCase()}
                        disabled
                        style={disabledInputStyle}
                      />
                      <p style={helperStyle}>
                        Administrator permissions are read-only.
                      </p>
                    </div>

                    <div>
                      <label htmlFor="profile-name" style={labelStyle}>
                        DISPLAY NAME
                      </label>
                      <input
                        id="profile-name"
                        type="text"
                        value={name}
                        onChange={(event) => setName(event.target.value)}
                        maxLength={100}
                        placeholder="Enter your display name"
                        required
                        style={inputStyle}
                        disabled={savingProfile}
                      />
                    </div>

                    <div>
                      <label htmlFor="profile-gender" style={labelStyle}>
                        GENDER
                      </label>
                      <select
                        id="profile-gender"
                        value={gender}
                        onChange={(event) => setGender(event.target.value)}
                        style={inputStyle}
                        disabled={savingProfile}
                      >
                        <option value="">Not specified</option>
                        <option value="Nam">Nam</option>
                        <option value="Nữ">Nữ</option>
                        <option value="Khác">Khác</option>
                      </select>
                    </div>

                    <div>
                      <label htmlFor="profile-birth-date" style={labelStyle}>
                        DATE OF BIRTH
                      </label>
                      <input
                        id="profile-birth-date"
                        type="date"
                        value={birthDate}
                        onChange={(event) => setBirthDate(event.target.value)}
                        style={inputStyle}
                        disabled={savingProfile}
                      />
                    </div>
                  </div>

                  {profileSuccess && (
                    <div style={successStyle}>{profileSuccess}</div>
                  )}

                  <div style={buttonRowStyle}>
                    <button
                      type="submit"
                      style={buttonStyle}
                      disabled={savingProfile}
                    >
                      {savingProfile ? "SAVING..." : "SAVE CHANGES"}
                    </button>
                  </div>
                </form>
              )}
            </section>

            {/* CHANGE PASSWORD */}
            <section style={sectionStyle}>
              <div style={{ marginBottom: "22px" }}>
                <h3 style={sectionTitleStyle}>Account Security</h3>
                <p style={sectionDescriptionStyle}>
                  Change your password to keep your administrator account secure.
                </p>
              </div>

              <form onSubmit={handleChangePassword}>
                <div style={passwordGridStyle}>
                  <div>
                    <label htmlFor="current-password" style={labelStyle}>
                      CURRENT PASSWORD
                    </label>
                    <input
                      id="current-password"
                      type="password"
                      autoComplete="current-password"
                      value={currentPassword}
                      onChange={(event) =>
                        setCurrentPassword(event.target.value)
                      }
                      placeholder="Enter current password"
                      maxLength={72}
                      required
                      style={inputStyle}
                      disabled={changingPassword}
                    />
                  </div>

                  <div>
                    <label htmlFor="new-password" style={labelStyle}>
                      NEW PASSWORD
                    </label>
                    <input
                      id="new-password"
                      type="password"
                      autoComplete="new-password"
                      value={newPassword}
                      onChange={(event) => setNewPassword(event.target.value)}
                      placeholder="Enter new password"
                      maxLength={72}
                      required
                      style={inputStyle}
                      disabled={changingPassword}
                    />
                  </div>

                  <div>
                    <label htmlFor="confirm-password" style={labelStyle}>
                      CONFIRM NEW PASSWORD
                    </label>
                    <input
                      id="confirm-password"
                      type="password"
                      autoComplete="new-password"
                      value={confirmPassword}
                      onChange={(event) =>
                        setConfirmPassword(event.target.value)
                      }
                      placeholder="Confirm new password"
                      maxLength={72}
                      required
                      style={inputStyle}
                      disabled={changingPassword}
                    />
                  </div>
                </div>

                <p style={helperStyle}>
                  Use at least 8 characters with uppercase, lowercase, a
                  number and a special character.
                </p>

                {passwordError && (
                  <div
                    className="login-error"
                    style={{ marginTop: "16px" }}
                  >
                    {passwordError}
                  </div>
                )}

                {passwordSuccess && (
                  <div style={successStyle}>{passwordSuccess}</div>
                )}

                <div style={buttonRowStyle}>
                  <button
                    type="submit"
                    style={buttonStyle}
                    disabled={changingPassword}
                  >
                    {changingPassword ? "UPDATING..." : "UPDATE PASSWORD"}
                  </button>
                </div>
              </form>
            </section>

            <p
              style={{
                marginTop: "18px",
                color: "#929292",
                fontSize: "10px",
                lineHeight: 1.7,
              }}
            >
              LexGuard AI Administration · Account Settings
            </p>
          </>
        )}
      </main>
    </AdminLayout>
  );
}

const sectionStyle = {
  padding: "25px",
  marginBottom: "20px",
  border: "1px solid #eae5dc",
  borderRadius: "11px",
  background: "#fff",
  boxShadow: "0 3px 12px rgba(20, 32, 59, 0.025)",
};

const sectionHeaderStyle = {
  display: "flex",
  alignItems: "center",
  justifyContent: "space-between",
  gap: "15px",
  marginBottom: "24px",
};

const sectionTitleStyle = {
  marginBottom: "7px",
  color: "#14203b",
  fontSize: "15px",
  fontWeight: 700,
};

const sectionDescriptionStyle = {
  color: "#929292",
  fontSize: "11px",
  lineHeight: 1.7,
};

const avatarStyle = {
  width: "46px",
  height: "46px",
  flexShrink: 0,
  display: "flex",
  alignItems: "center",
  justifyContent: "center",
  borderRadius: "50%",
  background: "#14203b",
  color: "#e5bd6b",
  fontSize: "18px",
  fontWeight: 700,
};

const formGridStyle = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
  gap: "22px",
};

const passwordGridStyle = {
  display: "grid",
  gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
  gap: "18px",
};

const disabledInputStyle = {
  ...inputStyle,
  background: "#f5f4f1",
  color: "#777",
  cursor: "not-allowed",
};

const helperStyle = {
  marginTop: "7px",
  color: "#999",
  fontSize: "10px",
  lineHeight: 1.6,
};

const buttonRowStyle = {
  display: "flex",
  justifyContent: "flex-end",
  marginTop: "22px",
};

const successStyle = {
  padding: "12px 14px",
  marginTop: "16px",
  border: "1px solid #b7e4c7",
  borderRadius: "8px",
  background: "#edf9f0",
  color: "#247344",
  fontSize: "12px",
  lineHeight: 1.6,
};

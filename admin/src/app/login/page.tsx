"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

const API_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api"
).replace(/\/+$/, "");

interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: {
    id: string;
    email: string;
    role: string;
    is_active: boolean;
  };
}

export default function LoginPage() {
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");

    if (!email.trim() || !password) {
      setError("Please enter your email address and password.");
      return;
    }

    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/auth/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          email: email.trim(),
          password,
        }),
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(
          result?.error?.message ||
            result?.detail ||
            "Invalid email address or password."
        );
      }

      const data = result as LoginResponse;

      if (!data.access_token || !data.user) {
        throw new Error("Invalid login response from the server.");
      }

      if (!data.user.is_active) {
        throw new Error("Your account has been deactivated.");
      }

      if (data.user.role !== "admin") {
        throw new Error("You do not have administrator privileges.");
      }

      sessionStorage.setItem(
        "lexguard_admin_access_token",
        data.access_token
      );

      sessionStorage.setItem(
        "lexguard_admin_user",
        JSON.stringify(data.user)
      );

      router.replace("/");
    } catch (err) {
      if (err instanceof TypeError) {
        setError(
          "Unable to connect to the backend. Please check whether the server is running."
        );
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "An unexpected error occurred. Please try again."
        );
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-logo">
          <span>✓</span>
        </div>

        <h1>LexGuard AI</h1>
        <p className="login-subtitle">Admin Dashboard</p>

        <form onSubmit={handleLogin}>
          <div className="form-group">
            <label htmlFor="email">EMAIL ADDRESS</label>

            <input
              id="email"
              type="email"
              placeholder="admin@example.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              autoComplete="username"
              required
              disabled={loading}
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">PASSWORD</label>

            <div className="password-field">
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                placeholder="Enter your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                required
                disabled={loading}
              />

              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
                aria-label={showPassword ? "Hide password" : "Show password"}
                disabled={loading}
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
          </div>

          {error && (
            <div className="login-error" role="alert">
              {error}
            </div>
          )}

          <button
            type="submit"
            className="login-button"
            disabled={loading}
          >
            {loading ? "SIGNING IN..." : "LOG IN"}
          </button>
        </form>

        <p className="login-note">
          Administrator access is restricted to authorized accounts.
        </p>
      </section>
    </main>
  );
}
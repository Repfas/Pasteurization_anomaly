"use client";

import { useState } from "react";
import "./login.css";

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      if (response.ok) {
        window.location.href = "/";
        return;
      }
      setError((await response.json()).detail);
    } catch {
      setError("Cannot reach the server.");
    }
    setBusy(false);
  }

  return (
    <div className="login">
      <div className="scene">
        <div className="speech">Great milk starts with great knowledge.</div>
        <img className="cow" src="/moo/milk.png" alt="Professor Moo" />
      </div>

      <form className="card" onSubmit={submit}>
        <div className="title">
          <img src="/logo.png" alt="" />
          <div>
            <strong>Prof. Moo</strong>
            <small>Your Milk AI Assistant</small>
          </div>
        </div>
        <h1>Moo there! <img className="moo-hand" src="/moo/hand-wave.png" alt="" /></h1>
        <h2>Ready to make every drop count?</h2>
        <p>Log in to explore smarter insights into milk pasteurization with Professor Moo.</p>

        <label className="field">
          <span>👤</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            placeholder="Username"
            autoComplete="username"
            required
          />
        </label>
        <label className="field">
          <span>🔒</span>
          <input
            type={show ? "text" : "password"}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Password"
            autoComplete="current-password"
            required
          />
          <button type="button" onClick={() => setShow(!show)} aria-label="Show password">
            {show ? "🙈" : "👁️"}
          </button>
        </label>

        {error && <div className="error" role="alert">{error}</div>}

        <button className="submit" type="submit" disabled={busy}>
          {busy ? "Logging in..." : "Log In →"}
        </button>
      </form>
    </div>
  );
}

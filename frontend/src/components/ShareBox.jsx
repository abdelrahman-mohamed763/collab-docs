import { useState } from "react";
import { api } from "../api.js";

export default function ShareBox({ doc, onShared }) {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      onShared(await api.share(doc.id, email.trim()));
      setEmail("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <aside className="card share">
      <h2>Share</h2>
      <form onSubmit={submit} className="share-form">
        <input
          type="email"
          required
          placeholder="bob@demo.com"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          aria-label="Email to share with"
        />
        <button className="primary" disabled={busy || !email.trim()}>Share</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}

      <h3>Shared with</h3>
      {doc.shared_with.length === 0 ? (
        <p className="muted small">Only you can see this document.</p>
      ) : (
        <ul className="people">
          {doc.shared_with.map((u) => (
            <li key={u.id}>
              <strong>{u.name}</strong> <span className="muted small">{u.email}</span>
            </li>
          ))}
        </ul>
      )}
    </aside>
  );
}

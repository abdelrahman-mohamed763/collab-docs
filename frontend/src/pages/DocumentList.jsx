import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api.js";

const formatDate = (iso) => new Date(iso).toLocaleString();

function DocSection({ title, docs, empty }) {
  return (
    <section className="card">
      <h2>{title}</h2>
      {docs.length === 0 ? (
        <p className="muted">{empty}</p>
      ) : (
        <ul className="doc-list">
          {docs.map((d) => (
            <li key={d.id}>
              <Link to={`/doc/${d.id}`}>{d.title}</Link>
              <span className="muted small">Edited {formatDate(d.updated_at)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

export default function DocumentList() {
  const [lists, setLists] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const fileInput = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    api.listDocuments().then(setLists).catch((e) => setError(e.message));
  }, []);

  async function run(action) {
    setError("");
    setBusy(true);
    try {
      const doc = await action();
      navigate(`/doc/${doc.id}`);
    } catch (e) {
      setError(e.message);
      setBusy(false);
    }
  }

  function onFileChosen(e) {
    const file = e.target.files[0];
    e.target.value = ""; // allow choosing the same file again after an error
    if (file) run(() => api.upload(file));
  }

  return (
    <>
      <div className="actions">
        <button className="primary" disabled={busy} onClick={() => run(() => api.createDocument("Untitled document"))}>
          New document
        </button>
        <button disabled={busy} onClick={() => fileInput.current.click()}>Upload file</button>
        <span className="muted small">Only .txt and .md, max 1 MB</span>
        <input ref={fileInput} type="file" accept=".txt,.md" hidden onChange={onFileChosen} />
      </div>

      {error && <p className="error" role="alert">{error}</p>}

      {!lists ? (
        !error && <p className="muted">Loading…</p>
      ) : (
        <>
          <DocSection title="My documents" docs={lists.owned} empty="You haven't created any documents yet." />
          <DocSection title="Shared with me" docs={lists.shared} empty="Nothing has been shared with you yet." />
        </>
      )}
    </>
  );
}

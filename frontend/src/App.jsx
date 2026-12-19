import { useEffect, useState } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { api, getUserId, setUserId } from "./api.js";
import DocumentList from "./pages/DocumentList.jsx";
import Editor from "./pages/Editor.jsx";

export default function App() {
  const [users, setUsers] = useState([]);
  const [userId, setUid] = useState(getUserId());
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .listUsers()
      .then((list) => {
        setUsers(list);
        // Forget a stored id that no longer exists (e.g. after resetting the DB).
        if (getUserId() && !list.some((u) => String(u.id) === getUserId())) chooseUser("");
      })
      .catch((e) => setError(e.message));
  }, []);

  function chooseUser(id) {
    setUserId(id || null);
    setUid(id || null);
  }

  return (
    <BrowserRouter>
      <header className="topbar">
        <Link to="/" className="brand">Docs</Link>
        <label className="login">
          Signed in as
          <select value={userId || ""} onChange={(e) => chooseUser(e.target.value)}>
            <option value="">Pick a user…</option>
            {users.map((u) => (
              <option key={u.id} value={u.id}>{u.name} ({u.email})</option>
            ))}
          </select>
        </label>
      </header>

      <main className="page">
        {error && <p className="error" role="alert">{error}</p>}
        {!userId ? (
          <p className="muted">Pick a user in the top right to get started.</p>
        ) : (
          // key: remount pages when the user changes so nothing leaks between accounts.
          <Routes key={userId}>
            <Route path="/" element={<DocumentList />} />
            <Route path="/doc/:id" element={<Editor userId={userId} />} />
            <Route path="*" element={<p>Page not found. <Link to="/">Back to documents</Link></p>} />
          </Routes>
        )}
      </main>
    </BrowserRouter>
  );
}

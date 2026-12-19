import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Underline from "@tiptap/extension-underline";
import { api } from "../api.js";
import Toolbar from "../components/Toolbar.jsx";
import ShareBox from "../components/ShareBox.jsx";

const AUTOSAVE_MS = 5000;

const STATUS_TEXT = {
  saved: "Saved",
  saving: "Saving…",
  dirty: "Unsaved changes",
  error: "Not saved",
};

export default function Editor({ userId }) {
  const { id } = useParams();
  const [doc, setDoc] = useState(null);
  const [loadError, setLoadError] = useState("");
  const [title, setTitle] = useState("");
  const [status, setStatus] = useState("saved");
  const [saveError, setSaveError] = useState("");

  // Refs hold what the save loop needs, so the 5-second timer always sees the latest values.
  const dirty = useRef({ title: false, content: false });
  const saving = useRef(false);
  const titleRef = useRef("");
  const htmlRef = useRef("");

  const editor = useEditor({
    extensions: [
      // StarterKit v3 bundles Underline; turn its copy off and add the extension explicitly.
      // Also turn off features the server-side sanitizer would strip anyway.
      StarterKit.configure({
        heading: { levels: [1, 2, 3] },
        underline: false,
        code: false,
        codeBlock: false,
        strike: false,
        horizontalRule: false,
        link: false,
      }),
      Underline,
    ],
    editable: false,
    onUpdate: ({ editor: e }) => {
      htmlRef.current = e.getHTML();
      dirty.current.content = true;
      setStatus("dirty");
    },
  });

  // Load the document.
  useEffect(() => {
    if (!editor) return;
    let cancelled = false;
    api
      .getDocument(id)
      .then((d) => {
        if (cancelled) return;
        setDoc(d);
        setTitle(d.title);
        titleRef.current = d.title;
        htmlRef.current = d.content_html;
        editor.commands.setContent(d.content_html, { emitUpdate: false });
        editor.setEditable(true, false); // false: don't fire "update", nothing changed
      })
      .catch((e) => !cancelled && setLoadError(e.message));
    return () => {
      cancelled = true;
    };
  }, [editor, id]);

  const save = useCallback(async () => {
    const { title: titleDirty, content: contentDirty } = dirty.current;
    if (saving.current || (!titleDirty && !contentDirty)) return;

    const newTitle = titleRef.current.trim();
    if (titleDirty && !newTitle) {
      setSaveError("The title can't be empty.");
      setStatus("error");
      return;
    }

    saving.current = true;
    setStatus("saving");
    // Clear the flags before awaiting: edits made while saving mark them dirty again.
    dirty.current = { title: false, content: false };
    try {
      let updated;
      if (titleDirty) updated = await api.rename(id, newTitle, userId);
      if (contentDirty) updated = await api.updateContent(id, htmlRef.current, userId);
      setDoc(updated);
      setSaveError("");
      setStatus(dirty.current.title || dirty.current.content ? "dirty" : "saved");
    } catch (e) {
      dirty.current.title ||= titleDirty;
      dirty.current.content ||= contentDirty;
      setSaveError(e.message);
      setStatus("error");
    } finally {
      saving.current = false;
    }
  }, [id, userId]);

  // Autosave every 5 seconds, plus a final save when leaving the page in-app.
  const saveRef = useRef(save);
  saveRef.current = save;
  useEffect(() => {
    const timer = setInterval(() => saveRef.current(), AUTOSAVE_MS);
    return () => {
      clearInterval(timer);
      saveRef.current();
    };
  }, []);

  // Ctrl/Cmd+S saves now; warn before closing the tab with unsaved changes.
  useEffect(() => {
    const onKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
        e.preventDefault();
        saveRef.current();
      }
    };
    const onUnload = (e) => {
      if (dirty.current.title || dirty.current.content || saving.current) e.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("beforeunload", onUnload);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("beforeunload", onUnload);
    };
  }, []);

  function onTitleChange(e) {
    setTitle(e.target.value);
    titleRef.current = e.target.value;
    dirty.current.title = true;
    setStatus("dirty");
  }

  if (loadError) {
    return (
      <div>
        <p className="error" role="alert">{loadError}</p>
        <Link to="/">← Back to documents</Link>
      </div>
    );
  }

  const isOwner = doc && doc.owner_id === Number(userId);

  return (
    <div className={`editor-layout ${isOwner ? "with-share" : ""}`}>
      <div>
        <div className="editor-header">
          <Link to="/" className="back">← Documents</Link>
          <span className={`status ${status}`} aria-live="polite">{STATUS_TEXT[status]}</span>
          <button className="primary" onClick={save} disabled={!doc || status === "saving"}>Save</button>
        </div>

        {saveError && <p className="error" role="alert">Couldn't save: {saveError}</p>}

        {!doc ? (
          <p className="muted">Loading…</p>
        ) : (
          <>
            <input
              className="title-input"
              value={title}
              onChange={onTitleChange}
              onBlur={save}
              onKeyDown={(e) => e.key === "Enter" && editor.commands.focus()}
              maxLength={200}
              aria-label="Document title"
            />
            {!isOwner && <p className="muted small">This document was shared with you. You can edit it.</p>}
            <div className="card editor-card">
              <Toolbar editor={editor} />
              <EditorContent editor={editor} className="editor-content" />
            </div>
          </>
        )}
      </div>

      {isOwner && <ShareBox doc={doc} onShared={setDoc} />}
    </div>
  );
}

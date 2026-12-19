import { useEditorState } from "@tiptap/react";

const BUTTONS = [
  { key: "bold", label: "B", title: "Bold (Ctrl+B)", run: (c) => c.toggleBold(), active: (e) => e.isActive("bold"), className: "b" },
  { key: "italic", label: "I", title: "Italic (Ctrl+I)", run: (c) => c.toggleItalic(), active: (e) => e.isActive("italic"), className: "i" },
  { key: "underline", label: "U", title: "Underline (Ctrl+U)", run: (c) => c.toggleUnderline(), active: (e) => e.isActive("underline"), className: "u" },
  { key: "h1", label: "H1", title: "Heading 1", run: (c) => c.toggleHeading({ level: 1 }), active: (e) => e.isActive("heading", { level: 1 }) },
  { key: "h2", label: "H2", title: "Heading 2", run: (c) => c.toggleHeading({ level: 2 }), active: (e) => e.isActive("heading", { level: 2 }) },
  { key: "ul", label: "• List", title: "Bullet list", run: (c) => c.toggleBulletList(), active: (e) => e.isActive("bulletList") },
  { key: "ol", label: "1. List", title: "Numbered list", run: (c) => c.toggleOrderedList(), active: (e) => e.isActive("orderedList") },
];

export default function Toolbar({ editor }) {
  // Re-render only when the active formatting under the cursor changes.
  const active = useEditorState({
    editor,
    selector: ({ editor: e }) => Object.fromEntries(BUTTONS.map((b) => [b.key, b.active(e)])),
  });

  return (
    <div className="toolbar" role="toolbar" aria-label="Formatting">
      {BUTTONS.map((b) => (
        <button
          key={b.key}
          type="button"
          title={b.title}
          aria-pressed={active[b.key]}
          className={`${b.className || ""} ${active[b.key] ? "active" : ""}`}
          onClick={() => b.run(editor.chain().focus()).run()}
        >
          {b.label}
        </button>
      ))}
    </div>
  );
}

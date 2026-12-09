import { useEffect, useRef, useState } from "react";

import { useEscapeKey } from "../lib/useEscapeKey";
import NotesSheet from "./NotesSheet";

const gripIcon = <span className="notes-tab-grip" aria-hidden="true" />;

export default function NotesDrawer({ courseId, title }: { courseId: string; title: string }) {
  const [open, setOpen] = useState(false);
  const sheetRef = useRef<HTMLElement>(null);

  useEscapeKey(open, () => setOpen(false));

  // iOS lays its keyboard over the page without resizing it, so the sheet follows the visible area.
  useEffect(() => {
    const viewport = window.visualViewport;
    const sheet = sheetRef.current;
    if (!open || !viewport || !sheet) return;
    const fit = () => {
      sheet.style.marginTop = `${viewport.offsetTop}px`;
      sheet.style.height = `${viewport.height}px`;
    };
    fit();
    viewport.addEventListener("resize", fit);
    viewport.addEventListener("scroll", fit);
    return () => {
      viewport.removeEventListener("resize", fit);
      viewport.removeEventListener("scroll", fit);
    };
  }, [open]);

  return (
    <>
      <button
        className={`notes-tab${open ? " hidden" : ""}`}
        onClick={() => setOpen(true)}
        aria-label="Open notes"
      >
        {gripIcon}
        <span>Notes</span>
      </button>

      {open && (
        <div className="notes-overlay">
          <div className="notes-backdrop" onClick={() => setOpen(false)} />
          <aside className="notes-sheet" ref={sheetRef}>
            <NotesSheet courseId={courseId} title={title} live={open} onClose={() => setOpen(false)} />
          </aside>
        </div>
      )}
    </>
  );
}

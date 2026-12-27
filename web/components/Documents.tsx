import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { errorClass, useAction } from "./useAction";

type Doc = { id: string; kind: string; filename: string; status: string; error: string | null; pages: number | null; unparsed_pages: number[] };
const STATUS: Record<string, string> = { queued: "Waiting for the worker", processing: "Reading…", ready: "Ready", failed: "Failed" };

export default function Documents({ id }: { id: string }) {
  const [docs, setDocs] = useState<Doc[] | null>(null);
  const { busy, error, run } = useAction();
  const load = useCallback(async () => setDocs(await api(`/subjects/${id}/documents`)), [id]);
  const pending = docs?.some((d) => d.status === "queued" || d.status === "processing");

  useEffect(() => { run(load); }, [load]);
  useEffect(() => {
    if (!pending) return;
    const timer = setInterval(() => load().catch(() => {}), 3000);
    return () => clearInterval(timer);
  }, [pending, load]);

  function upload(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    const files = data.getAll("file") as File[];
    run(async () => {
      for (const file of files) {
        const body = new FormData();
        body.set("kind", String(data.get("kind")));
        body.set("file", file);
        await api(`/subjects/${id}/documents`, { method: "POST", body });
      }
      form.reset();
      await load();
    });
  }

  return (
    <div className="space-y-4">
      <form onSubmit={upload} className="sheet space-y-3">
        <fieldset className="flex flex-wrap gap-4 text-sm">
          <legend className="mb-1 font-medium">What are you uploading?</legend>
          <label><input type="radio" name="kind" value="paper" defaultChecked /> Past question paper</label>
          <label><input type="radio" name="kind" value="notes" /> Notes</label>
        </fieldset>
        <label className="block text-sm">
          PDF files, scanned ones too (20 MB each)
          <input className="field mt-1" type="file" name="file" accept="application/pdf" multiple required />
        </label>
        <button className="btn" disabled={busy}>{busy ? "Uploading…" : "Upload"}</button>
        {error && <p role="alert" className={errorClass}>{error}</p>}
      </form>
      {docs?.length === 0 && <p className="text-muted">Nothing uploaded yet. Start with two or three past papers.</p>}
      <ul className="space-y-2" aria-live="polite">
        {docs?.map((d) => (
          <li key={d.id} className="sheet flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="font-medium break-words">{d.filename}</p>
              <p className="text-muted text-sm">
                {d.kind === "paper" ? "Paper" : "Notes"} · {STATUS[d.status]}{d.pages ? ` · ${d.pages} page${d.pages > 1 ? "s" : ""}` : ""}
              </p>
              {d.error && <p className="text-pen text-sm">{d.error}</p>}
              {d.unparsed_pages.length > 0 && (
                <p className="text-pen text-sm">Check page {d.unparsed_pages.join(", ")}: some questions or marks could not be read.</p>
              )}
            </div>
            <button className="btn-quiet" onClick={() => confirm(`Delete ${d.filename}?`) && run(async () => { await api(`/documents/${d.id}`, { method: "DELETE" }); await load(); })}>
              Delete
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

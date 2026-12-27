import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { errorClass, useAction } from "./useAction";

type Link = { id: string; created_at: string };

export default function Share({ id }: { id: string }) {
  const [links, setLinks] = useState<Link[]>([]);
  const [fresh, setFresh] = useState("");
  const { busy, error, run } = useAction();
  const load = async () => setLinks(await api(`/subjects/${id}/shares`));
  useEffect(() => { run(load); }, [id]);

  return (
    <div className="space-y-4">
      <div className="sheet space-y-3">
        <h2 className="text-xl">Share the question bank</h2>
        <p className="text-muted text-sm">Classmates with the link see the questions and topics. Your notes and files stay private.</p>
        <button className="btn" disabled={busy} onClick={() => run(async () => {
          const share = await api(`/subjects/${id}/shares`, { method: "POST" });
          setFresh(`${location.origin}/shared/${share.token}`);
          await load();
        })}>Create link</button>
        {fresh && (
          <div>
            <label className="block text-sm">Copy it now, it is not shown again<input className="field" readOnly value={fresh} onFocus={(e) => e.target.select()} /></label>
            <button className="btn-quiet mt-2" onClick={() => navigator.clipboard.writeText(fresh)}>Copy link</button>
          </div>
        )}
        {error && <p role="alert" className={errorClass}>{error}</p>}
      </div>
      <ul className="space-y-2">
        {links.map((l) => (
          <li key={l.id} className="sheet flex items-center justify-between gap-3 text-sm">
            Link created {new Date(l.created_at).toLocaleString()}
            <button className="btn-quiet" onClick={() => run(async () => { await api(`/shares/${l.id}`, { method: "DELETE" }); setFresh(""); await load(); })}>Revoke</button>
          </li>
        ))}
      </ul>
    </div>
  );
}

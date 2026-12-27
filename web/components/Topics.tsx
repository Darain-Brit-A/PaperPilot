import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import TopicBars, { type Topic } from "./TopicBars";
import { errorClass, useAction } from "./useAction";

type Report = { papers: number; ungrouped: number; topics: Topic[] };

export default function Topics({ id }: { id: string }) {
  const [report, setReport] = useState<Report | null>(null);
  const { busy, error, run } = useAction();
  const load = async () => setReport(await api(`/subjects/${id}/topics`));
  useEffect(() => { run(load); }, [id]);

  function rename(t: Topic) {
    const name = prompt("Topic name", t.name)?.trim();
    if (name) run(async () => { await api(`/topics/${t.id}`, { method: "PATCH", json: { name } }); await load(); });
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-muted text-sm">
          {report && `${report.papers} paper${report.papers === 1 ? "" : "s"} read`}
          {report && report.ungrouped > 0 && ` · ${report.ungrouped} new questions not grouped yet`}
        </p>
        <button className="btn" disabled={busy} onClick={() => run(async () => setReport(await api(`/subjects/${id}/topics/rebuild`, { method: "POST" })))}>
          {busy ? "Working…" : "Group questions into topics"}
        </button>
      </div>
      {error && <p role="alert" className={errorClass}>{error}</p>}
      {report && report.topics.length === 0 && <p className="text-muted">No topics yet. Upload past papers, then group them.</p>}
      {report && <TopicBars topics={report.topics} onRename={rename} />}
    </div>
  );
}

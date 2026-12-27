export type Topic = {
  id?: string; name: string; frequency: number; weight: number;
  questions: { label: string; marks: number | null; text: string; paper?: string }[];
};

export default function TopicBars({ topics, onRename }: { topics: Topic[]; onRename?: (t: Topic) => void }) {
  const most = Math.max(1, ...topics.map((t) => t.frequency));
  return (
    <ol className="space-y-3">
      {topics.map((t, i) => (
        <li key={t.id ?? i} className="sheet">
          <div className="flex items-baseline justify-between gap-3">
            <h3 className="min-w-0 text-lg break-words">{t.name}</h3>
            <p className="text-muted shrink-0 text-sm">
              in {t.frequency} paper{t.frequency > 1 ? "s" : ""} · {Math.round(t.weight * 100)}% of marks
            </p>
          </div>
          <div aria-hidden className="bg-paper mt-2 h-2 rounded-full">
            <div className="bg-pen h-2 rounded-full" style={{ width: `${(t.frequency / most) * 100}%` }} />
          </div>
          <details className="mt-2 text-sm">
            <summary className="cursor-pointer">{t.questions.length} question{t.questions.length > 1 ? "s" : ""}</summary>
            <ul className="divide-rule mt-1 divide-y">
              {t.questions.map((q, n) => (
                <li key={n} className="flex justify-between gap-3 py-2">
                  <span className="min-w-0">{q.text}{q.paper && <span className="text-muted"> ({q.paper}, Q{q.label})</span>}</span>
                  <span className="text-muted shrink-0">{q.marks ?? "?"} marks</span>
                </li>
              ))}
            </ul>
            {onRename && <button className="btn-quiet mt-2" onClick={() => onRename(t)}>Rename topic</button>}
          </details>
        </li>
      ))}
    </ol>
  );
}

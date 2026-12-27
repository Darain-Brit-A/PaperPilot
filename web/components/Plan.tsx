import { useState } from "react";
import { api } from "@/lib/api";
import { errorClass, useAction } from "./useAction";

type Result = { days: { date: string; type: "study" | "revision"; topics: string[] }[]; left_out: string[] };
const day = (iso: string) => new Date(`${iso}T00:00`).toLocaleDateString(undefined, { weekday: "short", day: "numeric", month: "short" });
const localToday = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in the browser's timezone

export default function Plan({ id }: { id: string }) {
  const [result, setResult] = useState<Result | null>(null);
  const { busy, error, run } = useAction();

  function make(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = new FormData(e.currentTarget);
    run(async () => {
      setResult(null);
      setResult(await api(`/subjects/${id}/plan`, {
        method: "POST",
        json: { exam_date: data.get("exam"), hours_per_day: Number(data.get("hours")), today: localToday() },
      }));
    });
  }

  return (
    <div className="space-y-4">
      <form onSubmit={make} className="sheet flex flex-wrap items-end gap-3">
        <label className="text-sm">Exam date<input className="field" type="date" name="exam" required /></label>
        <label className="text-sm">Study hours a day<input className="field w-32" type="number" name="hours" min={1} max={16} defaultValue={4} /></label>
        <button className="btn" disabled={busy}>Plan my revision</button>
        {error && <p role="alert" className={`${errorClass} w-full`}>{error}</p>}
      </form>
      {result && (
        <>
          <ol className="sheet divide-rule divide-y">
            {result.days.map((d) => (
              <li key={d.date} className="grid gap-1 py-3 first:pt-0 last:pb-0 sm:grid-cols-[9rem_1fr]">
                <p className="font-medium">{day(d.date)}</p>
                <div>
                  {d.type === "revision" && <p className="text-pen text-sm">Revision</p>}
                  <p className="text-sm">{d.topics.join(" · ") || "Catch up and rest"}</p>
                </div>
              </li>
            ))}
          </ol>
          {result.left_out.length > 0 && <p className="text-pen text-sm">These do not fit before the exam: {result.left_out.join(", ")}.</p>}
          <p className="text-muted text-sm">Topics carrying the most marks come first, at about two hours each.</p>
        </>
      )}
    </div>
  );
}

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { errorClass, useAction } from "./useAction";

type Section = { name: string; count: number; marks: number; choice: boolean };
type Paper = {
  total_marks: number; seed: number;
  shortfall: { section: string; marks: number; needed: number; available: number }[];
  sections: { name: string; items: { number: number; marks: number; options: { text: string }[] }[] }[];
};

export default function Mock({ id }: { id: string }) {
  const [sections, setSections] = useState<Section[] | null>(null);
  const [seed, setSeed] = useState(1);
  const [paper, setPaper] = useState<Paper | null>(null);
  const { busy, error, run } = useAction();
  useEffect(() => { run(async () => setSections((await api(`/subjects/${id}/format`)).sections)); }, [id]);

  const change = (i: number, patch: Partial<Section>) => setSections(sections!.map((s, n) => (n === i ? { ...s, ...patch } : s)));

  function make(e: React.FormEvent) {
    e.preventDefault();
    run(async () => {
      setPaper(null);
      if (sections!.length) await api(`/subjects/${id}/format`, { method: "PUT", json: { sections } });
      setPaper(await api(`/subjects/${id}/mock`, { method: "POST", json: { seed } }));
    });
  }

  return (
    <div className="space-y-4">
      <form onSubmit={make} className="sheet space-y-3 print:hidden">
        <h2 className="text-xl">Paper format</h2>
        <p className="text-muted text-sm">Read from your latest paper. Correct it to match your university.</p>
        {sections?.map((s, i) => (
          <fieldset key={i} className="grid grid-cols-2 items-end gap-2 text-sm sm:grid-cols-[1fr_6rem_6rem_auto_auto]">
            <legend className="sr-only">Section {i + 1}</legend>
            <label>Name<input className="field" value={s.name} required maxLength={60} onChange={(e) => change(i, { name: e.target.value })} /></label>
            <label>Questions<input className="field" type="number" min={1} max={50} value={s.count} onChange={(e) => change(i, { count: +e.target.value })} /></label>
            <label>Marks each<input className="field" type="number" min={1} max={100} value={s.marks} onChange={(e) => change(i, { marks: +e.target.value })} /></label>
            <label className="py-2"><input type="checkbox" checked={s.choice} onChange={(e) => change(i, { choice: e.target.checked })} /> either / or</label>
            <button type="button" className="btn-quiet" onClick={() => setSections(sections.filter((_, n) => n !== i))}>Remove</button>
          </fieldset>
        ))}
        <div className="flex flex-wrap items-end gap-3">
          <button type="button" className="btn-quiet" onClick={() => setSections([...(sections ?? []), { name: `Part ${"ABCDEFGHIJ"[sections?.length ?? 0] ?? ""}`, count: 5, marks: 2, choice: false }])}>Add section</button>
          <label className="text-sm">Paper number<input className="field w-28" type="number" min={0} value={seed} onChange={(e) => setSeed(+e.target.value)} /></label>
          <button className="btn" disabled={busy || !sections?.length}>Make paper</button>
        </div>
        {error && <p role="alert" className={errorClass}>{error}</p>}
      </form>
      {paper && paper.shortfall.length > 0 && (
        <div className="sheet" role="alert">
          <h2 className="text-xl">Not enough past questions</h2>
          <ul className="text-sm">
            {paper.shortfall.map((s) => <li key={s.marks}>{s.section}: needs {s.needed} different {s.marks}-mark questions, you have {s.available}.</li>)}
          </ul>
          <p className="text-muted text-sm">Upload more papers or lower the counts.</p>
        </div>
      )}
      {paper && paper.sections.length > 0 && (
        <article className="sheet space-y-6 print:border-0">
          <header className="border-ink flex items-baseline justify-between border-b-2 pb-2">
            <h2 className="text-2xl">Mock paper {paper.seed}</h2>
            <p>{paper.total_marks} marks</p>
          </header>
          {paper.sections.map((s) => (
            <section key={s.name}>
              <h3 className="mb-2 text-center text-lg">{s.name}</h3>
              <ol className="space-y-3">
                {s.items.map((item) => (
                  <li key={item.number} className="grid grid-cols-[2rem_1fr_3rem] gap-1">
                    <span>{item.number}.</span>
                    <div>
                      {item.options.map((o, n) => (
                        <div key={n}>
                          {n > 0 && <p className="text-muted my-1 text-center text-sm">OR</p>}
                          <p>{item.options.length > 1 && `(${"ab"[n]}) `}{o.text}</p>
                        </div>
                      ))}
                    </div>
                    <span className="text-pen text-right">({item.marks})</span>
                  </li>
                ))}
              </ol>
            </section>
          ))}
          <button className="btn-quiet print:hidden" onClick={() => window.print()}>Print or save as PDF</button>
        </article>
      )}
    </div>
  );
}

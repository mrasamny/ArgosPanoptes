import { Link, useSearchParams } from "react-router";
import { problemText, useTerms } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, SelectField, tableStyles, usePageTitle } from "../ui";
import { formatDate, useReviewQueue } from "./workflow";

/** The review queue (UI design §8.1): submitted assessments the caller may return or
 * finalize, for a term with its sessions. A self-submitted assessment says why the caller
 * cannot finalize it (AC-27.3). */
export function ReviewQueuePage() {
  usePageTitle("Review queue");
  const [params, setParams] = useSearchParams();
  const terms = useTerms();
  const top = (terms.data ?? []).filter((t) => !t.parent_term_id);
  const termId = params.get("term") ? Number(params.get("term")) : null;
  const queue = useReviewQueue(termId);
  const term = top.find((t) => t.id === termId);
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Assessments", to: "/assessments" }, { label: "Review queue" }]} />
      <h1>Review queue · {term ? term.name : "all open terms"}</h1>
      <SelectField
        label="Term"
        value={termId ? String(termId) : ""}
        onChange={(v) => setParams(v ? { term: v } : {}, { replace: true })}
        options={[{ value: "", label: "All open terms" }, ...top.map((t) => ({ value: String(t.id), label: t.name }))]}
      />
      {terms.isError && <Alert tone="error" title={problemText(terms.error)} />}
      {queue.isError && <Alert tone="error" title={problemText(queue.error)} />}
      {queue.data && queue.data.length === 0 && <p>No assessment is waiting for your review. Instructors submit their sections from the section workspace.</p>}
      {queue.data && queue.data.length > 0 && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Submitted assessments</caption>
            <thead>
              <tr>
                <th scope="col">Section</th>
                <th scope="col">Instructor</th>
                <th scope="col">Submitted</th>
                <th scope="col">Warnings</th>
                <th scope="col">Action</th>
              </tr>
            </thead>
            <tbody>
              {queue.data.map((q) => (
                <tr key={q.unit_id}>
                  <th scope="row">
                    {q.label} {q.course_title}
                  </th>
                  <td>{q.instructors.join(", ") || "—"}</td>
                  <td>
                    {formatDate(q.submitted_at)}
                    {q.submitted_by_you ? " by you" : q.submitted_by ? ` by ${q.submitted_by}` : ""}
                  </td>
                  <td>{q.warnings}</td>
                  <td>
                    {q.can_finalize ? (
                      <Link to={`/assessments/${q.unit_id}?step=review`}>Review{q.fallback ? " (Administrator finalization)" : ""}</Link>
                    ) : (
                      <>
                        <Link to={`/assessments/${q.unit_id}?step=review`}>Open</Link>
                        {q.finalize_note && <span> · {q.finalize_note}</span>}
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

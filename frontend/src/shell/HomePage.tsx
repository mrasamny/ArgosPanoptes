import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { api } from "../api/client";
import { call, problemText, useTerms } from "../admin/data";
import { defaultTermId } from "../curriculum/data";
import { useMyFindings } from "../findings/data";
import { useReportScope } from "../reports/data";
import { useMyUnits } from "../assessments/data";
import { formatDate, useTasks, type Task } from "../assessments/workflow";
import { STATUS } from "../sections/data";
import { Alert, tableStyles, usePageTitle } from "../ui";
import styles from "./pages.module.css";
import { useSession } from "./session";

/** Home (UI design §5): the task list first (AC-27.7), merged across roles, then the
 * sections the user teaches. There are no email notifications: this list is the channel. */
export function HomePage() {
  usePageTitle("Home");
  const { data: session } = useSession();
  const tasks = useTasks();
  const teaches = session?.navigation.includes("assessments");
  return (
    <>
      <h1>Welcome, {session?.user.display_name}</h1>
      <section aria-labelledby="tasks-heading">
        <h2 id="tasks-heading">Your tasks{tasks.data ? ` (${tasks.data.length})` : ""}</h2>
        {tasks.isError && <Alert tone="error" title={problemText(tasks.error)} />}
        {tasks.data && tasks.data.length === 0 && <p className={styles.empty}>You have no tasks right now.</p>}
        {tasks.data && tasks.data.length > 0 && (
          <ul className={styles.tasks}>
            {tasks.data.map((t) => (
              <TaskItem key={`${t.kind}-${t.unit_id ?? t.link}`} task={t} />
            ))}
          </ul>
        )}
      </section>
      {teaches && <MySections />}
      {session?.navigation.includes("sections") && <ProgressSummary />}
      <RecentFindings />
    </>
  );
}

/** "Recent findings you wrote" (UI design §5.1), with a link to all of them. */
function RecentFindings() {
  const mine = useMyFindings();
  if (!mine.data || mine.data.length === 0) return null;
  return (
    <section aria-labelledby="findings-heading">
      <h2 id="findings-heading">Recent findings you wrote ({mine.data.length})</h2>
      <ul>
        {mine.data.slice(0, 3).map((f) => (
          <li key={f.id}>
            {f.subject}
            {f.needs_review ? " · needs your review" : ` · “${(f.body.split("\n")[0] ?? "").slice(0, 80)}${f.body.length > 80 ? "…" : ""}”`}
          </li>
        ))}
      </ul>
      <p>
        <Link to="/findings">All findings</Link>
      </p>
    </section>
  );
}

const ACTION: Record<string, string> = {
  not_started: "Start assessment",
  in_progress: "Continue",
  returned: "Revise",
  review: "Open review queue",
  fallback: "Open review queue",
  confirmations: "Review",
  unstaffed: "Assign",
  pending_assignment: "Assign",
  findings_review: "Review findings",
  correction: "Open section",
  system_alert: "System status",
};

function TaskItem({ task }: { task: Task }) {
  return (
    <li>
      <span>{task.text}</span>
      {task.detail && <span className={styles.detail}> · “{task.detail}”</span>}
      {task.due && <span className={task.overdue ? styles.overdue : undefined}> · {task.overdue ? "Overdue: due" : "Due"} {formatDate(task.due)}</span>} <Link to={task.link}>{ACTION[task.kind] ?? "Open"}</Link>
    </li>
  );
}

function MySections() {
  const units = useMyUnits();
  if (!units.data || units.data.length === 0) return null;
  return (
    <section aria-labelledby="sections-heading">
      <h2 id="sections-heading">Your sections</h2>
      <div className={tableStyles.wrap}>
        <table className={tableStyles.table}>
          <caption>Sections you teach or were assigned</caption>
          <thead>
            <tr>
              <th scope="col">Section</th>
              <th scope="col">Term</th>
              <th scope="col">Status</th>
              <th scope="col">Evidence</th>
            </tr>
          </thead>
          <tbody>
            {units.data.map((u) => (
              <tr key={u.id}>
                <th scope="row">
                  <Link to={`/assessments/${u.id}`}>{u.label}</Link>
                </th>
                <td>{u.term_name}</td>
                <td>{STATUS[u.status] ?? u.status}</td>
                <td>{u.instruments === 0 ? "—" : `${u.instruments} instrument${u.instruments === 1 ? "" : "s"}`}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

/** The Director dashboard (UI design §5.2): progress over the sections the user sees in
 * full detail (courses whose responsible program they manage; BR-R09, BR-R15), courses
 * pending assignment, and the program reports they can open. */
function ProgressSummary() {
  const terms = useTerms();
  const term = defaultTermId(terms.data ?? []);
  const name = terms.data?.find((t) => t.id === term)?.name;
  const progress = useQuery({
    queryKey: ["sections", "progress", term ?? 0],
    enabled: term !== null,
    queryFn: () => call(api.GET("/api/v1/sections/progress", { params: { query: { term: term ?? 0 } } })),
  });
  const scope = useReportScope(term);
  if (term === null || !progress.data) return null;
  const mine = progress.data.filter((p) => p.full_detail && p.status !== "not_required");
  const finalized = mine.filter((p) => p.status === "finalized").length;
  const counts = Object.entries(STATUS)
    .filter(([s]) => s !== "not_required")
    .map(([s, label]) => `${label} ${mine.filter((p) => p.status === s).length}`)
    .join(" · ");
  const pending = new Set(progress.data.filter((p) => p.pending_assignment).map((p) => p.course_id)).size;
  const programs = scope.data?.programs ?? [];
  return (
    <>
      {mine.length > 0 && (
        <section aria-labelledby="progress-heading">
          <h2 id="progress-heading">Assessment progress · {name}</h2>
          <p>{counts}</p>
          <p>
            <progress max={mine.length} value={finalized} aria-describedby="progress-text" /> <span id="progress-text">{finalized} of {mine.length} required sections finalized</span> ·{" "}
            <Link to="/sections?tab=progress">Progress view</Link>
          </p>
          {pending > 0 && <p>Courses pending responsible-program assignment: {pending} (an Administrator must assign)</p>}
        </section>
      )}
      {programs.length > 0 && (
        <section aria-labelledby="programs-heading">
          <h2 id="programs-heading">Program reports · {name}</h2>
          <ul>
            {programs.map((p) => (
              <li key={p.id}>
                <Link to={`/reports?term=${term}&program=${p.id}`}>{p.label}</Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}

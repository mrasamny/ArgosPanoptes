import { Link } from "react-router";
import { problemText } from "../admin/data";
import { STATUS } from "../sections/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, tableStyles, usePageTitle } from "../ui";
import { useMyUnits } from "./data";

/** My assessments (UI design §4.3, S-03): the sections and section groups the user teaches.
 * The Director's review queue arrives with the workflow (I-8). */
export function AssessmentsPage() {
  usePageTitle("Assessments");
  const units = useMyUnits();
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Assessments" }]} />
      <h1>Assessments</h1>
      {units.isError && <Alert tone="error" title={problemText(units.error)} />}
      {units.data && units.data.length === 0 && <p>You are not assigned to any section.</p>}
      {units.data && units.data.length > 0 && (
        <div className={tableStyles.wrap}>
          <table className={tableStyles.table}>
            <caption>Your sections</caption>
            <thead>
              <tr>
                <th scope="col">Section</th>
                <th scope="col">Course</th>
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
                  <td>{u.course_title}</td>
                  <td>{u.term_name}</td>
                  <td>{STATUS[u.status] ?? u.status}</td>
                  <td>{u.instruments === 0 ? "—" : `${u.instruments} instrument${u.instruments === 1 ? "" : "s"}`}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}

import { Link } from "react-router";
import { problemText } from "../admin/data";
import adminStyles from "../admin/admin.module.css";
import { Breadcrumb } from "../shell/Layout";
import { Alert, usePageTitle } from "../ui";
import { useCurriculumPrograms } from "./data";

/** Curriculum area (UI design §4.2): programs in the user's scope, courses and CLOs, and
 * mappings needing confirmation. */
export function CurriculumHome() {
  usePageTitle("Curriculum");
  const programs = useCurriculumPrograms();
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Curriculum" }]} />
      <h1>Curriculum</h1>
      {programs.isError && <Alert tone="error" title={problemText(programs.error)} />}
      <ul className={adminStyles.grid}>
        <li>
          <Link className={adminStyles.tile} to="/curriculum/courses">
            <strong>Courses and CLOs</strong>
            <p>Curriculum inclusions, responsible programs, CLOs and bulk course import.</p>
          </Link>
        </li>
        <li>
          <Link className={adminStyles.tile} to="/curriculum/confirmations">
            <strong>Mappings needing confirmation</strong>
            <p>Mappings to shared CLOs that another unit revised.</p>
          </Link>
        </li>
      </ul>
      <h2>Programs</h2>
      {programs.data && programs.data.length === 0 && <p>No program is in your scope.</p>}
      <ul className={adminStyles.grid}>
        {programs.data?.map((p) => (
          <li key={p.id}>
            <Link className={adminStyles.tile} to={`/curriculum/programs/${p.id}`}>
              <strong>
                {p.name} ({p.code})
              </strong>
              <p>
                {p.owning_unit_name}
                {p.can_manage ? "" : " · read only"}
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

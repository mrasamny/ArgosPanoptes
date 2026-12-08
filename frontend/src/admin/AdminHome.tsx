import { Link } from "react-router";
import { usePageTitle } from "../ui";
import { Breadcrumb } from "../shell/Layout";
import styles from "./admin.module.css";

/** The Admin area (UI design §4.2): one entry per administration screen. */
export const ADMIN_AREAS = [
  { to: "/admin/users", title: "Users and roles", text: "Accounts, role assignments, identity links and sign-in controls." },
  { to: "/admin/terms", title: "Terms, sessions and periods", text: "The academic calendar, in sequence order." },
  { to: "/admin/organization", title: "Colleges, departments and programs", text: "The organization and its programs." },
  { to: "/admin/frameworks", title: "Frameworks", text: "Accreditation agencies, frameworks, versions and outcomes." },
  { to: "/admin/settings", title: "Settings", text: "Institution-wide targets and thresholds." },
  { to: "/admin/audit", title: "Audit log", text: "Search every recorded change and sign-in." },
  { to: "/admin/system", title: "System status", text: "Backups, the purge ledger and corrections not yet recorded." },
];

export function AdminHome() {
  usePageTitle("Admin");
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin" }]} />
      <h1>Admin</h1>
      <ul className={styles.grid}>
        {ADMIN_AREAS.map((a) => (
          <li key={a.to}>
            <Link to={a.to} className={styles.tile}>
              <strong>{a.title}</strong>
              <p>{a.text}</p>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}

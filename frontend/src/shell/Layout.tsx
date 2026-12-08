import { useCallback, useState, type ReactNode } from "react";
import { Button as AriaButton, Header, Menu, MenuItem, MenuSection, MenuTrigger, Popover } from "react-aria-components";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import type { Session } from "../api/client";
import { Alert } from "../ui";
import { DEFAULT_HELP, HELP } from "./help";
import styles from "./Layout.module.css";
import { SIGN_OUT_FAILED, useSignOut } from "./session";
import { OperationsBanner } from "./OperationsBanner";
import { SessionTimeout } from "./SessionTimeout";

/** Header areas (UI design §4.1), shown only when the session's navigation includes them
 * and the area exists. Areas are added as their increments deliver them. */
const AREAS: { key: string; label: string; to: string; end?: boolean }[] = [
  { key: "home", label: "Home", to: "/", end: true },
  { key: "assessments", label: "Assessments", to: "/assessments" },
  { key: "reports", label: "Reports", to: "/reports" },
  { key: "curriculum", label: "Curriculum", to: "/curriculum" },
  { key: "sections", label: "Sections", to: "/sections" },
  { key: "admin", label: "Admin", to: "/admin" },
];

export interface Crumb {
  label: string;
  to?: string;
}

export function Breadcrumb({ items }: { items: Crumb[] }) {
  return (
    <nav aria-label="Breadcrumb" className={styles.breadcrumb}>
      <ol>
        {items.map((c, i) => (
          <li key={`${c.label}-${i}`}>
            {c.to && i < items.length - 1 ? <Link to={c.to}>{c.label}</Link> : <span aria-current={i === items.length - 1 ? "page" : undefined}>{c.label}</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}

function HelpPanel({ onClose }: { onClose: () => void }) {
  const { pathname } = useLocation();
  const help = HELP[pathname] ?? HELP[pathname.replace(/\/\d+$/, "/:id")] ?? DEFAULT_HELP;
  return (
    <aside id="help-panel" className={styles.help} aria-labelledby="help-title">
      <h2 id="help-title">{help.title}</h2>
      {help.body.map((p) => (
        <p key={p}>{p}</p>
      ))}
      <AriaButton className={styles.helpClose} onPress={onClose}>
        Close help
      </AriaButton>
    </aside>
  );
}

function UserMenu({ session, onSignOutFailed }: { session: Session; onSignOutFailed: (failed: boolean) => void }) {
  const navigate = useNavigate();
  const signOut = useSignOut();
  return (
    <MenuTrigger>
      <AriaButton className={styles.headerButton} aria-label={`Account menu for ${session.user.display_name}`}>
        {session.user.display_name} ▾
      </AriaButton>
      <Popover placement="bottom end">
        <Menu
          className={styles.menu}
          onAction={(key) => {
            if (key === "password") navigate("/account/password");
            if (key === "signout") {
              onSignOutFailed(false);
              void signOut().then((ok) => onSignOutFailed(!ok));
            }
          }}
        >
          <MenuSection>
            <Header className={styles.menuHeader}>Signed in as {session.user.username}</Header>
            {session.auth_method === "local" && (
              <MenuItem id="password" className={styles.menuItem}>
                Change password
              </MenuItem>
            )}
            <MenuItem id="signout" className={styles.menuItem}>
              Sign out
            </MenuItem>
          </MenuSection>
        </Menu>
      </Popover>
    </MenuTrigger>
  );
}

export function Layout({ session, banner }: { session: Session; banner?: ReactNode }) {
  const [helpOpen, setHelpOpen] = useState(() => window.matchMedia?.("(min-width: 1280px)").matches ?? true);
  const [signOutFailed, setSignOutFailed] = useState(false);
  const navigate = useNavigate();
  const onExpired = useCallback(() => navigate("/sign-in", { state: { expired: true } }), [navigate]);
  const areas = AREAS.filter((a) => session.navigation.includes(a.key));
  return (
    <>
      <a className={styles.skip} href="#main">
        Skip to main content
      </a>
      <header className={styles.header}>
        <Link to="/" className={styles.brand}>
          Argos
        </Link>
        <nav aria-label="Main" className={styles.nav}>
          <ul>
            {areas.map((a) => (
              <li key={a.key}>
                <NavLink to={a.to} end={a.end} className={styles.navLink}>
                  {a.label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        <div className={styles.tools}>
          <AriaButton className={styles.headerButton} aria-expanded={helpOpen} aria-controls="help-panel" onPress={() => setHelpOpen((o) => !o)}>
            <span aria-hidden="true">?</span>
            <span className="visually-hidden">Help</span>
          </AriaButton>
          <UserMenu session={session} onSignOutFailed={setSignOutFailed} />
        </div>
      </header>
      <div className={styles.body}>
        <main id="main" tabIndex={-1} className={styles.main}>
          {signOutFailed && <Alert tone="error" title={SIGN_OUT_FAILED} />}
          {banner}
          <SessionTimeout session={session} onExpired={onExpired} />
          <OperationsBanner />
          <Outlet />
        </main>
        {helpOpen && <HelpPanel onClose={() => setHelpOpen(false)} />}
      </div>
    </>
  );
}

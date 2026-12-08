import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Navigate, Outlet, Route, Routes, useLocation, useNavigate, useHref } from "react-router";
import { RouterProvider } from "react-aria-components";
import { lazy, Suspense } from "react";
import { HomePage } from "./shell/HomePage";
import { Layout } from "./shell/Layout";
import { NotFoundPage } from "./shell/NotFoundPage";
import { PasswordChangePage } from "./shell/PasswordChangePage";
import { useSession } from "./shell/session";
import { SignInPage } from "./shell/SignInPage";
import { TotpPage } from "./shell/TotpPage";
import { Alert } from "./ui";

// The Admin area is loaded on first use (route-level code splitting, UI design §16).
const AdminHome = lazy(() => import("./admin/AdminHome").then((m) => ({ default: m.AdminHome })));
const ReportsPage = lazy(() => import("./reports/ReportsPage").then((m) => ({ default: m.ReportsPage })));
const SystemPage = lazy(() => import("./admin/SystemPage").then((m) => ({ default: m.SystemPage })));
const AuditPage = lazy(() => import("./admin/AuditPage").then((m) => ({ default: m.AuditPage })));
const FrameworksPage = lazy(() => import("./admin/FrameworksPage").then((m) => ({ default: m.FrameworksPage })));
const OrganizationPage = lazy(() => import("./admin/OrganizationPage").then((m) => ({ default: m.OrganizationPage })));
const SettingsPage = lazy(() => import("./admin/SettingsPage").then((m) => ({ default: m.SettingsPage })));
const TermsPage = lazy(() => import("./admin/TermsPage").then((m) => ({ default: m.TermsPage })));
const UserDetailPage = lazy(() => import("./admin/UserDetailPage").then((m) => ({ default: m.UserDetailPage })));
const UsersPage = lazy(() => import("./admin/UsersPage").then((m) => ({ default: m.UsersPage })));
// The Curriculum area, likewise (I-3).
const CurriculumHome = lazy(() => import("./curriculum/CurriculumHome").then((m) => ({ default: m.CurriculumHome })));
const ProgramPage = lazy(() => import("./curriculum/ProgramPage").then((m) => ({ default: m.ProgramPage })));
const MapPage = lazy(() => import("./curriculum/MapPage").then((m) => ({ default: m.MapPage })));
const CoursesPage = lazy(() => import("./curriculum/CoursesPage").then((m) => ({ default: m.CoursesPage })));
const CourseDetailPage = lazy(() => import("./curriculum/CourseDetailPage").then((m) => ({ default: m.CourseDetailPage })));
const SectionsPage = lazy(() => import("./sections/SectionsPage").then((m) => ({ default: m.SectionsPage })));
const SectionDetailPage = lazy(() => import("./sections/SectionDetailPage").then((m) => ({ default: m.SectionDetailPage })));
const AssessmentsPage = lazy(() => import("./assessments/AssessmentsPage").then((m) => ({ default: m.AssessmentsPage })));
const WorkspacePage = lazy(() => import("./assessments/WorkspacePage").then((m) => ({ default: m.WorkspacePage })));
const ReviewQueuePage = lazy(() => import("./assessments/ReviewQueuePage").then((m) => ({ default: m.ReviewQueuePage })));
const FindingsPage = lazy(() => import("./findings/FindingsPage").then((m) => ({ default: m.FindingsPage })));
const SnapshotPage = lazy(() => import("./reports/SnapshotPage").then((m) => ({ default: m.SnapshotPage })));
const ConfirmationsPage = lazy(() => import("./curriculum/ConfirmationsPage").then((m) => ({ default: m.ConfirmationsPage })));

export function makeQueryClient() {
  return new QueryClient({ defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } } });
}

function Protected() {
  const { data: session, isPending, isError } = useSession();
  const location = useLocation();
  if (isPending) return <p role="status">Loading…</p>;
  if (isError) return <Alert tone="error" title="Argos could not be reached. Try again in a moment." />;
  if (!session) return <Navigate to="/sign-in" replace state={{ from: location.pathname }} />;
  if (session.must_change_password && location.pathname !== "/account/password") {
    return <Navigate to="/account/password" replace />;
  }
  // AC-02.4: a local Administrator proves TOTP before anything else.
  if (!session.must_change_password && session.totp_required && location.pathname !== "/account/totp") {
    return <Navigate to="/account/totp" replace />;
  }
  return <Layout session={session} />;
}

/** The Admin area: only for sessions whose navigation includes it (an Administrator who
 * satisfied MFA). The server refuses every call otherwise; this avoids an empty page. */
function AdminOnly() {
  const { data: session } = useSession();
  if (!session?.navigation.includes("admin")) return <NotFoundPage />;
  return (
    <Suspense fallback={<p role="status">Loading…</p>}>
      <Outlet />
    </Suspense>
  );
}

/** An area shown only to sessions whose navigation includes it (UI design §4.1): the
 * server refuses every call otherwise; this avoids an empty page. */
function AreaOnly({ area }: { area: string }) {
  const { data: session } = useSession();
  if (!session?.navigation.includes(area)) return <NotFoundPage />;
  return (
    <Suspense fallback={<p role="status">Loading…</p>}>
      <Outlet />
    </Suspense>
  );
}

function Lazy() {
  return (
    <Suspense fallback={<p role="status">Loading…</p>}>
      <Outlet />
    </Suspense>
  );
}

export function AppRoutes() {
  const navigate = useNavigate();
  return (
    <RouterProvider navigate={(to) => void navigate(to)} useHref={useHref}>
      <Routes>
        <Route path="/sign-in" element={<SignInPage />} />
        <Route element={<Protected />}>
          <Route index element={<HomePage />} />
          <Route path="/account/password" element={<PasswordChangePage />} />
          <Route path="/account/totp" element={<TotpPage />} />
          <Route path="/admin" element={<AdminOnly />}>
            <Route index element={<AdminHome />} />
            <Route path="users" element={<UsersPage />} />
            <Route path="users/:id" element={<UserDetailPage />} />
            <Route path="terms" element={<TermsPage />} />
            <Route path="organization" element={<OrganizationPage />} />
            <Route path="frameworks" element={<FrameworksPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="audit" element={<AuditPage />} />
            <Route path="system" element={<SystemPage />} />
          </Route>
          <Route path="/curriculum" element={<AreaOnly area="curriculum" />}>
            <Route index element={<CurriculumHome />} />
            <Route path="programs/:program" element={<ProgramPage />} />
            <Route path="programs/:program/map" element={<MapPage />} />
            <Route path="courses" element={<CoursesPage />} />
            <Route path="courses/:course" element={<CourseDetailPage />} />
            <Route path="confirmations" element={<ConfirmationsPage />} />
          </Route>
          <Route path="/sections" element={<AreaOnly area="sections" />}>
            <Route index element={<SectionsPage />} />
            <Route path=":section" element={<SectionDetailPage />} />
          </Route>
          <Route path="/assessments" element={<AreaOnly area="assessments" />}>
            <Route index element={<AssessmentsPage />} />
          </Route>
          {/* The review queue: Directors, and Administrators for the BR-R15 fallback. */}
          <Route path="/assessments/review" element={<Lazy />}>
            <Route index element={<ReviewQueuePage />} />
          </Route>
          {/* A unit's workspace is also opened by Administrators (correction) and Directors (read),
              from the section page; the server decides (AC-03.1). */}
          <Route path="/assessments/:unit" element={<Lazy />}>
            <Route index element={<WorkspacePage />} />
          </Route>
          <Route path="/reports" element={<AreaOnly area="reports" />}>
            <Route index element={<ReportsPage />} />
            <Route path="snapshots/:snapshot" element={<SnapshotPage />} />
          </Route>
          {/* Your own findings: anyone signed in who has written one (UI design §12). */}
          <Route path="/findings" element={<Lazy />}>
            <Route index element={<FindingsPage />} />
          </Route>
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </RouterProvider>
  );
}

export function App({ client }: { client: QueryClient }) {
  return (
    <QueryClientProvider client={client}>
      <AppRoutes />
    </QueryClientProvider>
  );
}

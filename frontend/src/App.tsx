import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Navigate, Route, Routes, useLocation, useNavigate, useHref } from "react-router";
import { RouterProvider } from "react-aria-components";
import { HomePage } from "./shell/HomePage";
import { Layout } from "./shell/Layout";
import { NotFoundPage } from "./shell/NotFoundPage";
import { PasswordChangePage } from "./shell/PasswordChangePage";
import { useSession } from "./shell/session";
import { SignInPage } from "./shell/SignInPage";
import { Alert } from "./ui";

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
  return <Layout session={session} />;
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

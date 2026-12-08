import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { api } from "../api/client";
import { call } from "../admin/data";
import { Alert } from "../ui";

/** Banners under the header, after the session warning (UI design §4.1): corrections not yet
 * recorded (§7.5), for their submitter and Administrators; then system notices, for
 * Administrators (§10.8). Both come from the server (`/notices`, the matching part of the task
 * list): the screen infers nothing. Read once a minute at most. */
export function OperationsBanner() {
  const tasks = useQuery({ queryKey: ["notices"], queryFn: () => call(api.GET("/api/v1/notices")), staleTime: 60_000, refetchInterval: 60_000 });
  const corrections = tasks.data?.filter((t) => t.kind === "correction") ?? [];
  const notices = tasks.data?.filter((t) => t.kind === "system_alert") ?? [];
  const [first] = corrections;
  const [notice] = notices;
  return (
    <>
      {first && (
        <Alert tone="warning" title={corrections.length === 1 ? "A correction is not yet recorded." : `${corrections.length} corrections are not yet recorded.`}>
          {first.detail} <Link to={first.link}>{corrections.length === 1 ? "Open the section" : "Open the first"}</Link>
        </Alert>
      )}
      {notice && (
        <Alert tone="warning" title="System notice">
          {notice.text}
          {notices.length > 1 ? ` (and ${notices.length - 1} more)` : ""} <Link to="/admin/system">System status</Link>
        </Alert>
      )}
    </>
  );
}

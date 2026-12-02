import { Link } from "react-router";
import { usePageTitle } from "../ui";

export function NotFoundPage() {
  usePageTitle("Page not found");
  return (
    <>
      <h1>Page not found</h1>
      <p>
        This page does not exist, or you do not have access to it. <Link to="/">Go to Home</Link>.
      </p>
    </>
  );
}

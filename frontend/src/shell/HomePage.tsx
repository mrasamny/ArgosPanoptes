import { usePageTitle } from "../ui";
import styles from "./pages.module.css";
import { useSession } from "./session";

/** Home: task list and dashboard (UI design §5). The task list fills in as the increments
 * that create tasks are delivered (I-8). */
export function HomePage() {
  usePageTitle("Home");
  const { data: session } = useSession();
  return (
    <>
      <h1>Welcome, {session?.user.display_name}</h1>
      <section aria-labelledby="tasks-heading">
        <h2 id="tasks-heading">Your tasks</h2>
        <p className={styles.empty}>You have no tasks right now.</p>
      </section>
    </>
  );
}

import { useQueries } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api/client";
import adminStyles from "../admin/admin.module.css";
import { call, problemText, useInvalidate } from "../admin/data";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, usePageTitle } from "../ui";
import styles from "./curriculum.module.css";
import { CKEYS, useCurriculumPrograms, type Confirmation } from "./data";

/** S-17 Mappings needing confirmation (UI design §9.5; AC-08.2): per program, the old and
 * new CLO text side by side, and "Confirm mapping" or "End mapping". */
export function ConfirmationsPage() {
  usePageTitle("Mappings needing confirmation");
  const programs = useCurriculumPrograms();
  const invalidate = useInvalidate();
  const list = programs.data ?? [];
  const results = useQueries({
    queries: list.map((p) => ({
      queryKey: CKEYS.confirmations(p.id),
      queryFn: () => call(api.GET("/api/v1/programs/{program_id}/confirmations", { params: { path: { program_id: p.id } } })),
    })),
  });
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  async function decide(programId: number, item: Confirmation, confirm: boolean) {
    try {
      await call(
        api.POST("/api/v1/programs/{program_id}/confirmations/{mapping_id}", {
          params: { path: { program_id: programId, mapping_id: item.mapping_id } },
          body: { confirm },
        }),
      );
      setMessage({ tone: "success", text: confirm ? `The mapping of ${item.course} ${item.revised?.code ?? ""} to ${item.plo_code} was confirmed.` : `The mapping to ${item.plo_code} was ended.` });
      await invalidate(CKEYS.all);
    } catch (err) {
      setMessage({ tone: "error", text: problemText(err) });
    }
  }

  const total = results.reduce((n, r) => n + (r.data?.length ?? 0), 0);
  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Curriculum", to: "/curriculum" }, { label: "Mappings needing confirmation" }]} />
      <h1>Mappings needing confirmation</h1>
      <p>When another unit revises a shared CLO, your mapping to it does not count from the revision's term until you confirm it.</p>
      {message && <Alert tone={message.tone} title={message.text} />}
      {results.every((r) => r.isSuccess) && total === 0 && <p>No mapping needs confirmation.</p>}
      {list.map((p, i) => {
        const items = results[i]?.data ?? [];
        if (items.length === 0) return null;
        return (
          <section key={p.id} className={adminStyles.section} aria-labelledby={`conf-${p.id}`}>
            <h2 id={`conf-${p.id}`}>
              {p.name} ({p.code})
            </h2>
            {items.map((item) => (
              <article key={item.mapping_id} className={adminStyles.form} aria-label={`${item.course} to ${item.plo_code}`}>
                <h3>
                  {item.course} {item.revised?.code} → {item.plo_code}
                </h3>
                <p className={styles.help}>
                  Revised by {item.owning_unit_name} from {item.effective_from_code}.
                </p>
                <div className={styles.side}>
                  <div>
                    <h4>Before</h4>
                    <p>{item.previous ? `${item.previous.code}: ${item.previous.description}` : "Not recorded."}</p>
                  </div>
                  <div>
                    <h4>Revised</h4>
                    <p>{item.revised ? `${item.revised.code}: ${item.revised.description}` : "Not in effect."}</p>
                  </div>
                </div>
                {p.can_manage && (
                  <div className={styles.actions}>
                    <Button onPress={() => void decide(p.id, item, true)}>Confirm mapping</Button>
                    <Button variant="secondary" onPress={() => void decide(p.id, item, false)}>
                      End mapping
                    </Button>
                  </div>
                )}
              </article>
            ))}
          </section>
        );
      })}
    </>
  );
}

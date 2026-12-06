import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api/client";
import { Breadcrumb } from "../shell/Layout";
import { Alert, Button, Modal, SelectField, TextField, tableStyles, usePageTitle } from "../ui";
import { KEYS, call, problemText, useInvalidate, useTerms, type Setting } from "./data";

/** S-23 Settings (UI design §10.7): institution-wide targets and thresholds. A change is a
 * new version effective from a term; finalized results keep their values. k = 5 is fixed. */
export function SettingsPage() {
  usePageTitle("Settings");
  const settings = useQuery({ queryKey: KEYS.settings, queryFn: () => call(api.GET("/api/v1/settings")) });
  const [editing, setEditing] = useState<Setting | null>(null);
  const [message, setMessage] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  return (
    <>
      <Breadcrumb items={[{ label: "Home", to: "/" }, { label: "Admin", to: "/admin" }, { label: "Settings" }]} />
      <h1>Settings</h1>
      {message && <Alert tone={message.tone} title={message.text} />}
      {settings.isError && <Alert tone="error" title={problemText(settings.error)} />}
      {settings.data && (
        <>
          <div className={tableStyles.wrap}>
            <table className={tableStyles.table}>
              <caption>Institution-wide values</caption>
              <thead>
                <tr>
                  <th scope="col">Setting</th>
                  <th scope="col">Versions (value, effective from)</th>
                  <th scope="col">Default</th>
                  <th scope="col">
                    <span className="visually-hidden">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {settings.data.settings.map((s) => (
                  <tr key={s.key}>
                    <th scope="row">{s.label}</th>
                    <td>
                      <ul>
                        {s.versions.map((v) => (
                          <li key={v.version_no}>
                            {v.value} · {v.effective_from_code ? `from ${v.effective_from_code}` : "from the start"}
                          </li>
                        ))}
                      </ul>
                    </td>
                    <td>{s.default}</td>
                    <td>
                      <Button variant="secondary" aria-label={`Change ${s.label}`} onPress={() => setEditing(s)}>
                        Change
                      </Button>
                    </td>
                  </tr>
                ))}
                <tr>
                  <th scope="row">Small-population threshold (k)</th>
                  <td>{settings.data.small_population_k} students · fixed, not configurable</td>
                  <td>{settings.data.small_population_k}</td>
                  <td />
                </tr>
              </tbody>
            </table>
          </div>
        </>
      )}
      {editing && <ChangeSetting setting={editing} onClose={() => setEditing(null)} onDone={setMessage} />}
    </>
  );
}

function ChangeSetting({ setting, onClose, onDone }: { setting: Setting; onClose: () => void; onDone: (m: { tone: "success" | "error"; text: string }) => void }) {
  const invalidate = useInvalidate();
  const terms = useTerms();
  const [value, setValue] = useState(setting.versions[setting.versions.length - 1]?.value ?? "");
  const [term, setTerm] = useState("");
  const [error, setError] = useState<string | null>(null);

  async function save() {
    setError(null);
    try {
      await call(api.POST("/api/v1/settings/{key}", { params: { path: { key: setting.key } }, body: { value, effective_from_term_id: Number(term) } }));
      onDone({ tone: "success", text: `${setting.label} is ${value} from the chosen term.` });
      onClose();
      await invalidate(KEYS.settings);
    } catch (err) {
      setError(problemText(err));
    }
  }

  return (
    <Modal
      title={`Change ${setting.label}`}
      isOpen
      onOpenChange={(open) => !open && onClose()}
      actions={
        <>
          <Button variant="secondary" onPress={onClose}>
            Cancel
          </Button>
          <Button isDisabled={!term || !value} onPress={() => void save()}>
            Save
          </Button>
        </>
      }
    >
      <p>Finalized results keep the values they were finalized with.</p>
      {error && <Alert tone="error" title={error} />}
      <TextField label="New value" inputMode="decimal" value={value} onChange={setValue} isRequired />
      <SelectField
        label="Effective from term"
        value={term}
        onChange={setTerm}
        placeholder="Choose…"
        isRequired
        options={(terms.data ?? []).filter((t) => !t.parent_term_id).map((t) => ({ value: String(t.id), label: `${t.name} (${t.code})` }))}
      />
    </Modal>
  );
}

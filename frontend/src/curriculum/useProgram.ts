import { useState } from "react";
import { useParams } from "react-router";
import { useTerms } from "../admin/data";
import { defaultTermId, useCurriculumPrograms } from "./data";

/** The program in the route, whether the user manages it, and the selected term. */
export function useProgramContext() {
  const { program: raw } = useParams();
  const programId = Number(raw);
  const programs = useCurriculumPrograms();
  const terms = useTerms();
  const program = programs.data?.find((p) => p.id === programId);
  const [chosen, setChosen] = useState<number | null>(null);
  const termId = chosen ?? defaultTermId(terms.data ?? []);
  return { programId, program, programs, terms: terms.data ?? [], termId, setTermId: setChosen };
}

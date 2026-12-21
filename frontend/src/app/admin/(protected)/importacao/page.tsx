import { ImportWorkspace } from "@/components/import-workspace";
import { loadDemoProcurement } from "@/lib/demo-procurement";
export default async function Page() {
  const { records } = await loadDemoProcurement();
  return <ImportWorkspace knownIds={records.map((record) => record.id)} />;
}

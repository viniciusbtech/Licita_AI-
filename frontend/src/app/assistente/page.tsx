import { ProcurementWorkspace } from "@/components/procurement-workspace";
import { loadDemoProcurement } from "@/lib/demo-procurement";
export default async function Page() {
  return <ProcurementWorkspace {...await loadDemoProcurement()} view="assistant" />;
}

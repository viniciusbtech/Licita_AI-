import { PageHeading, StatePanel } from "@/components/ui";
export default function Page() {
  return (
    <>
      <PageHeading eyebrow="administration" title="importTitle" description="importDescription" />
      <StatePanel state="empty" title="featureEmptyTitle" description="featureEmptyDescription" />
    </>
  );
}

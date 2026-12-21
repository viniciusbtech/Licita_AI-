import { PageHeading, StatePanel } from "@/components/ui";
export default function Page() {
  return (
    <>
      <PageHeading
        eyebrow="administration"
        title="documentsTitle"
        description="documentsDescription"
      />
      <StatePanel state="empty" title="featureEmptyTitle" description="featureEmptyDescription" />
    </>
  );
}

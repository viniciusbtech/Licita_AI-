import Link from "next/link";
import { StatePanel, Translated } from "@/components/ui";
export default function NotFound() {
  return (
    <StatePanel
      state="empty"
      title="notFoundTitle"
      description="notFoundDescription"
      action={
        <Link className="button" href="/">
          <Translated message="backDashboard" />
        </Link>
      }
    />
  );
}

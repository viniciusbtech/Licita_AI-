"use client";
import { Button, StatePanel, Translated } from "@/components/ui";
export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <StatePanel
      state="error"
      action={
        <Button onClick={reset}>
          <Translated message="retry" />
        </Button>
      }
    />
  );
}

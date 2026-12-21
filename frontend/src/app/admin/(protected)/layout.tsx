"use client";
import { useLanguage } from "@/lib/i18n";
import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import Link from "next/link";
import { UploadCloud, Files, ShieldCheck, LogOut } from "lucide-react";
import { useSession } from "@/lib/session";
import { Button, StatePanel } from "@/components/ui";

const links = [
  { href: "/admin/importacao", label: "import", icon: UploadCloud },
  { href: "/admin/documentos", label: "documents", icon: Files },
] as const;
export default function ProtectedLayout({ children }: { children: ReactNode }) {
  const { t } = useLanguage();
  const { loading, session, signOut } = useSession();
  const router = useRouter();
  const path = usePathname();
  useEffect(() => {
    if (!loading && !session) router.replace("/admin/login");
  }, [loading, session, router]);
  if (loading || !session) return <StatePanel state="loading" title="adminAccess" />;
  return (
    <div className="admin-grid">
      <aside className="panel admin-sidebar">
        <div className="admin-profile">
          <ShieldCheck size={24} />
          <div>
            <strong>{t("administrator")}</strong>
            <small>{session.email}</small>
          </div>
        </div>
        <nav aria-label={t("administration")}>
          {links.map(({ href, label, icon: Icon }) => (
            <Link
              key={href}
              href={href}
              className={path === href ? "active" : ""}
              aria-current={path === href ? "page" : undefined}
            >
              <Icon size={18} />
              {t(label)}
            </Link>
          ))}
        </nav>
        <Button
          className="secondary"
          onClick={() => {
            signOut();
            router.replace("/admin/login");
          }}
        >
          <LogOut size={17} /> {t("endSession")}
        </Button>
      </aside>
      <div>{children}</div>
    </div>
  );
}

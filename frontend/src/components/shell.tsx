"use client";
import { useLanguage } from "@/lib/i18n";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  FileText,
  Sparkles,
  ShieldCheck,
  LogOut,
  Landmark,
  ArrowUpRight,
  Sun,
  Moon,
} from "lucide-react";
import { useEffect, useSyncExternalStore, type ReactNode } from "react";
import { useSession } from "@/lib/session";
import { demoMode } from "@/lib/api";

const themeKey = "licita:theme";
const themeChangeEvent = "licita:theme-change";

function subscribeTheme(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(themeChangeEvent, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(themeChangeEvent, onChange);
  };
}

function getTheme() {
  return localStorage.getItem(themeKey) === "dark";
}

function getServerTheme() {
  return false;
}

const links = [
  { href: "/", label: "dashboard", icon: BarChart3 },
  { href: "/processos", label: "processes", icon: FileText },
  { href: "/assistente", label: "assistant", icon: Sparkles },
] as const;
export function Shell({ children }: { children: ReactNode }) {
  const path = usePathname();
  const { t, locale, setLocale } = useLanguage();
  const router = useRouter();
  const { session, signOut } = useSession();
  const dark = useSyncExternalStore(subscribeTheme, getTheme, getServerTheme);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark]);
  function toggleTheme() {
    localStorage.setItem(themeKey, dark ? "light" : "dark");
    window.dispatchEvent(new Event(themeChangeEvent));
  }
  return (
    <div className="site">
      <a className="skip-link" href="#conteudo">
        {t("skip")}
      </a>
      <header className="topbar">
        <div className="topbar-inner">
          <Link href="/" className="brand">
            <span className="brand-mark">
              <Landmark size={23} aria-hidden />
            </span>
            <span>
              Licita<span className="brand-accent">_AI</span>
              <small>{t("brandSubtitle")}</small>
            </span>
          </Link>
          <nav aria-label={t("mainNavigation")} className="main-nav">
            {links.map(({ href, label, icon: Icon }) => (
              <Link
                key={href}
                href={href}
                aria-current={path === href ? "page" : undefined}
                className={path === href ? "active" : ""}
              >
                <Icon size={18} aria-hidden />
                {t(label)}
              </Link>
            ))}
          </nav>
          <div className="header-actions">
            <select
              className="language-select"
              aria-label={t("language")}
              value={locale}
              onChange={(event) => setLocale(event.target.value === "pt-BR" ? "pt-BR" : "en")}
            >
              <option value="pt-BR" lang="pt-BR">
                PT-BR
              </option>
              <option value="en" lang="en">
                EN
              </option>
            </select>
            <button
              className="icon-button"
              aria-label={dark ? t("lightTheme") : t("darkTheme")}
              onClick={toggleTheme}
            >
              {dark ? <Sun size={19} /> : <Moon size={19} />}
            </button>
            {session && (
              <Link href="/admin/importacao" className="admin-link">
                <ShieldCheck size={17} /> Admin
              </Link>
            )}
          </div>
        </div>
      </header>
      <main id="conteudo" className="content" tabIndex={-1}>
        {children}
      </main>
      <footer className="footer">
        <div>
          <strong>Licita_AI</strong> · {t("portalFooter")}
        </div>
        {demoMode && <span>{t("demoEnvironment")}</span>}
        {session ? (
          <button
            className="text-link"
            onClick={() => {
              signOut();
              router.replace("/");
            }}
          >
            <LogOut size={16} /> {t("logout")}
          </button>
        ) : (
          <Link className="text-link" href="/admin/login">
            {t("administration")} <ArrowUpRight size={15} />
          </Link>
        )}
      </footer>
    </div>
  );
}

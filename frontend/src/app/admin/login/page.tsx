"use client";
import { useLanguage } from "@/lib/i18n";
import type { MessageKey } from "@/lib/translations";
import { useEffect, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  ArrowRight,
  Eye,
  EyeOff,
  LockKeyhole,
  ShieldCheck,
  Landmark,
} from "lucide-react";
import { useSession } from "@/lib/session";
import { ApiError, demoMode } from "@/lib/api";
import { Button, StatePanel } from "@/components/ui";

export default function Login() {
  const router = useRouter();
  const { t } = useLanguage();
  const { session, loading, signIn } = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [visible, setVisible] = useState(false);
  const [pending, setPending] = useState(false);
  const [errors, setErrors] = useState<{
    email?: MessageKey;
    password?: MessageKey;
    form?: MessageKey;
  }>({});
  useEffect(() => {
    if (session) router.replace("/admin/importacao");
  }, [session, router]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const next: typeof errors = {};
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) next.email = "invalidEmail";
    if (!password) next.password = "requiredPassword";
    setErrors(next);
    if (Object.keys(next).length) return;
    setPending(true);
    try {
      await signIn(email.trim(), password);
      router.replace("/admin/importacao");
    } catch (error) {
      setErrors({
        form:
          error instanceof ApiError && error.status === 401
            ? "invalidCredentials"
            : error instanceof ApiError
              ? error.messageKey
              : "loginFailed",
      });
    } finally {
      setPending(false);
    }
  }
  if (loading || session) return <StatePanel state="loading" title="checkingSession" />;
  return (
    <div className="login-wrap">
      <Link href="/" className="text-link back-link">
        <ArrowLeft size={17} /> {t("backDashboard")}
      </Link>
      <div className="login-grid panel">
        <aside className="login-aside">
          <div className="aside-emblem">
            <Landmark size={34} strokeWidth={1.6} />
          </div>
          <div>
            <p className="eyebrow">Licita_AI</p>
            <h2>{t("loginAsideTitle")}</h2>
            <p>{t("loginAsideDescription")}</p>
          </div>
          <div className="aside-note">
            <ShieldCheck size={21} /> {t("adminOnly")}
          </div>
        </aside>
        <section className="login-form">
          <div className="login-symbol">
            <LockKeyhole size={22} />
          </div>
          <h1>{t("loginTitle")}</h1>
          <p className="description">{t("loginDescription")}</p>
          <form onSubmit={submit} noValidate aria-busy={pending}>
            <label htmlFor="email">{t("email")}</label>
            <input
              id="email"
              name="email"
              type="email"
              autoComplete="username"
              placeholder={t("emailPlaceholder")}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              aria-invalid={!!errors.email}
              aria-describedby={errors.email ? "email-error" : undefined}
            />
            {errors.email && (
              <p id="email-error" className="field-error" role="alert">
                {t(errors.email)}
              </p>
            )}
            <label htmlFor="password">{t("password")}</label>
            <div className="password-wrap">
              <input
                id="password"
                name="password"
                type={visible ? "text" : "password"}
                autoComplete="current-password"
                placeholder={t("passwordPlaceholder")}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                aria-invalid={!!errors.password}
                aria-describedby={errors.password ? "password-error" : undefined}
              />
              <button
                type="button"
                className="password-toggle"
                aria-label={visible ? t("hidePassword") : t("showPassword")}
                onClick={() => setVisible(!visible)}
              >
                {visible ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>
            {errors.password && (
              <p id="password-error" className="field-error" role="alert">
                {t(errors.password)}
              </p>
            )}
            {errors.form && (
              <p className="form-error" role="alert">
                {t(errors.form)}
              </p>
            )}
            <Button disabled={pending} className="login-submit">
              {pending ? t("signingIn") : t("signIn")} <ArrowRight size={18} />
            </Button>
          </form>
          {demoMode && (
            <div className="demo-box">
              <strong>{t("demoAccess")}</strong>
              <span>admin@demo.local · LicitaDemo123</span>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}

import type { Metadata } from "next";
import { cookies, headers } from "next/headers";
import { SessionProvider } from "@/lib/session";
import { LanguageProvider } from "@/lib/i18n";
import { localeCookie, messages, resolveLocale } from "@/lib/translations";
import { Shell } from "@/components/shell";
import "./globals.css";

async function requestLocale() {
  const [cookieStore, requestHeaders] = await Promise.all([cookies(), headers()]);
  return resolveLocale(cookieStore.get(localeCookie)?.value, requestHeaders.get("accept-language"));
}
export async function generateMetadata(): Promise<Metadata> {
  const text = messages[await requestLocale()];
  return { title: `Licita_AI | ${text.portalTitle}`, description: text.portalDescription };
}
export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const locale = await requestLocale();
  return (
    <html lang={locale}>
      <body>
        <LanguageProvider initialLocale={locale}>
          <SessionProvider>
            <Shell>{children}</Shell>
          </SessionProvider>
        </LanguageProvider>
      </body>
    </html>
  );
}

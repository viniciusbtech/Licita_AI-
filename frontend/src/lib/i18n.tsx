"use client";
import { createContext, useContext, useState, type ReactNode } from "react";
import { localeCookie, messages, type Locale, type MessageKey } from "./translations";

type LanguageContext = {
  locale: Locale;
  t: (key: MessageKey) => string;
  setLocale: (locale: Locale) => void;
};
const Context = createContext<LanguageContext | null>(null);

export function LanguageProvider({
  initialLocale,
  children,
}: {
  initialLocale: Locale;
  children: ReactNode;
}) {
  const [locale, updateLocale] = useState(initialLocale);
  function setLocale(next: Locale) {
    document.cookie = `${localeCookie}=${next}; Path=/; Max-Age=31536000; SameSite=Lax${location.protocol === "https:" ? "; Secure" : ""}`;
    document.documentElement.lang = next;
    document.title = `Licita_AI | ${messages[next].portalTitle}`;
    document
      .querySelector('meta[name="description"]')
      ?.setAttribute("content", messages[next].portalDescription);
    updateLocale(next);
  }
  return (
    <Context.Provider value={{ locale, setLocale, t: (key) => messages[locale][key] }}>
      {children}
    </Context.Provider>
  );
}

export function useLanguage() {
  const value = useContext(Context);
  if (!value) throw new Error("LanguageProvider missing.");
  return value;
}

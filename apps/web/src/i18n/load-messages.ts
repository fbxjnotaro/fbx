import type { AppLocale } from "./routing";

type MessageTree = Record<string, unknown>;

function isPlainObject(value: unknown): value is MessageTree {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function deepMerge(base: MessageTree, override: MessageTree): MessageTree {
  const result: MessageTree = { ...base };
  for (const [key, value] of Object.entries(override)) {
    const existing = result[key];
    if (isPlainObject(existing) && isPlainObject(value)) {
      result[key] = deepMerge(existing, value);
    } else {
      result[key] = value;
    }
  }
  return result;
}

export async function loadMessages(locale: AppLocale): Promise<MessageTree> {
  const en = (await import("../../messages/en.json")).default as MessageTree;
  if (locale === "en") {
    return en;
  }
  try {
    const localized = (await import(`../../messages/${locale}.json`))
      .default as MessageTree;
    return deepMerge(en, localized);
  } catch {
    return en;
  }
}

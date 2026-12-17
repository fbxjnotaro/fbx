import { Link } from "@/i18n/navigation";
import { getTranslations } from "next-intl/server";
import type { LegalBlock } from "@/content/legal-types";

export function LegalBody({ blocks }: { blocks: LegalBlock[] }) {
  return (
    <div className="space-y-4 text-white/85">
      {blocks.map((block, index) => {
        switch (block.type) {
          case "heading":
            if (block.level === 2) {
              return (
                <h2
                  key={index}
                  className="mt-8 text-xl font-semibold text-white first:mt-0"
                >
                  {block.text}
                </h2>
              );
            }
            return (
              <h3 key={index} className="mt-6 text-lg font-medium text-white">
                {block.text}
              </h3>
            );
          case "paragraph":
            return (
              <p key={index} className="leading-relaxed">
                {block.text}
              </p>
            );
          case "list":
            return (
              <ul
                key={index}
                className="list-disc space-y-2 pl-6 leading-relaxed"
              >
                {block.items.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            );
          case "externalLinks":
            return (
              <ul
                key={index}
                className="list-disc space-y-2 pl-6 leading-relaxed"
              >
                {block.items.map((item) => (
                  <li key={item.href}>
                    <a
                      href={item.href}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-fbx-primary hover:underline"
                    >
                      {item.label}
                    </a>
                  </li>
                ))}
              </ul>
            );
          default:
            return null;
        }
      })}
    </div>
  );
}

export async function LegalCrossLinks() {
  const t = await getTranslations("legal");

  return (
    <p className="mt-10 border-t border-white/10 pt-6 text-sm text-white/60">
      {t("seeAlso")}{" "}
      <Link href="/privacy" className="text-fbx-primary hover:underline">
        {t("privacyPolicy")}
      </Link>
      ,{" "}
      <Link href="/cookies" className="text-fbx-primary hover:underline">
        {t("cookiePolicy")}
      </Link>
      ,{" "}
      <Link href="/terms" className="text-fbx-primary hover:underline">
        {t("termsAndConditions")}
      </Link>
      .
    </p>
  );
}

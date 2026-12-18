import { useTranslations } from "next-intl";

const MODEL_KEYS = ["listing", "credits", "business", "partner"] as const;

const FEATURE_KEYS: Record<(typeof MODEL_KEYS)[number], readonly string[]> = {
  listing: [],
  credits: [],
  business: ["crm", "checkout", "commission", "seats"],
  partner: ["business", "erp", "offline", "seats"],
};

export function ModelLadder() {
  const t = useTranslations("home.model");

  return (
    <section
      id="model"
      className="mt-20 scroll-mt-8 rounded-3xl bg-fbx-sand px-6 py-12 text-fbx-ink md:px-12 md:py-16"
    >
      <h2 className="text-2xl font-bold md:text-3xl">{t("heading")}</h2>
      <p className="mt-3 max-w-2xl text-fbx-muted">{t("intro")}</p>
      <ol className="mt-12 grid grid-cols-[repeat(auto-fit,minmax(13rem,1fr))] gap-y-10">
        {MODEL_KEYS.map((key) => (
          <li key={key} className="relative border-t border-fbx-line pt-6 pr-6">
            <span
              className="absolute -top-[5px] left-0 size-2.5 rounded-full bg-fbx-primary ring-[3px] ring-white"
              aria-hidden
            />
            <p className="text-xs font-semibold uppercase tracking-wider text-fbx-muted">
              {t(`${key}.tag`)}
            </p>
            <h3 className="mt-2 text-lg font-bold">{t(`${key}.title`)}</h3>
            <p className="mt-2 text-sm leading-relaxed text-fbx-muted">
              {t(`${key}.body`)}
            </p>
            {FEATURE_KEYS[key].length > 0 && (
              <ul className="mt-4 space-y-2 text-sm">
                {FEATURE_KEYS[key].map((feature) => (
                  <li key={feature} className="flex gap-2">
                    <span
                      className="mt-[0.45rem] size-1.5 shrink-0 rounded-full bg-fbx-primary"
                      aria-hidden
                    />
                    {t(`${key}.features.${feature}`)}
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
      </ol>
      <p className="mt-10 text-sm text-fbx-muted">{t("note")}</p>
    </section>
  );
}

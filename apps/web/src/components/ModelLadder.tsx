import { getTranslations } from "next-intl/server";

const OFFER_ITEMS = [
  { id: "listing", features: [] as const },
  { id: "credits", features: [] as const },
  {
    id: "business",
    features: ["crm", "checkout", "commission", "seats"] as const,
  },
  {
    id: "partner",
    features: ["business", "erp", "offline", "seats"] as const,
  },
] as const;

export async function ModelLadder() {
  const t = await getTranslations("offer");

  return (
    <section
      id="model"
      className="mt-20 scroll-mt-8 rounded-3xl bg-fbx-sand px-6 py-12 text-fbx-ink md:px-12 md:py-16"
    >
      <h2 className="text-2xl font-bold md:text-3xl">{t("heading")}</h2>
      <p className="mt-3 max-w-2xl text-fbx-muted">{t("intro")}</p>
      <ol className="mt-12 grid grid-cols-[repeat(auto-fit,minmax(11rem,1fr))] gap-6">
        {OFFER_ITEMS.map((item) => (
          <li key={item.id} className="relative pt-2">
            <span
              className="mb-4 block size-2.5 rounded-full bg-fbx-primary ring-[3px] ring-white"
              aria-hidden
            />
            <p className="text-xs font-semibold uppercase tracking-wider text-fbx-muted">
              {t(`items.${item.id}.tag`)}
            </p>
            <h3 className="mt-2 text-lg font-bold">
              {t(`items.${item.id}.title`)}
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-fbx-muted">
              {t(`items.${item.id}.body`)}
            </p>
            {item.features.length > 0 && (
              <ul className="mt-4 space-y-2 text-sm">
                {item.features.map((feature) => (
                  <li key={feature} className="flex gap-2">
                    <span
                      className="mt-[0.45rem] size-1.5 shrink-0 rounded-full bg-fbx-primary"
                      aria-hidden
                    />
                    {t(`items.${item.id}.features.${feature}`)}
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

import { getTranslations, setRequestLocale } from "next-intl/server";
import plusStyles from "@/components/plus/plus.module.css";
import { SellerEmbed } from "@/components/sell/SellerEmbed";

type Props = { params: Promise<{ locale: string }> };

export default async function SellerPayoutsRoute({ params }: Props) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations("sell.payouts");
  return (
    <>
      <section className={plusStyles.panel} aria-labelledby="payout-rule">
        <h2 id="payout-rule" className={plusStyles.panelTitle}>
          {t("title")}
        </h2>
        <p>{t("rule")}</p>
        <p>{t("noEarly")}</p>
      </section>
      <section className={plusStyles.panel}>
        <SellerEmbed component="payouts" />
      </section>
    </>
  );
}

import plusStyles from "@/components/plus/plus.module.css";
import { SellerEmbed } from "@/components/sell/SellerEmbed";

export default function SellerPaymentsRoute() {
  return (
    <section className={plusStyles.panel}>
      <SellerEmbed component="payments" />
    </section>
  );
}

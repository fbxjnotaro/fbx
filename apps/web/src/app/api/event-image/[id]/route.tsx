import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { ImageResponse } from "next/og";
import { resolveLocale } from "@/i18n/routing";
import { loadEventPage } from "@/lib/event-page/load";
import { formatDateRange } from "@/lib/map-home/format";

/** The renderer fetches a picture for every emoji from another server. */
function withoutEmoji(text: string): string {
  return text
    .replace(/[\p{Extended_Pictographic}\p{Regional_Indicator}\u200d\ufe0f]/gu, "")
    .replace(/\s+/g, " ")
    .trim();
}

function shorten(text: string, length: number): string {
  return text.length > length ? `${text.slice(0, length - 1).trimEnd()}…` : text;
}

/** A link preview is landscape; an Instagram post is 4:5 and names the site, as links there are dead. */
const SIZES = {
  link: { width: 1200, height: 630, padding: "64px 72px", scale: 1 },
  instagram: { width: 1080, height: 1350, padding: "96px 80px", scale: 1.15 },
};

/** The picture of a shared event: only title, date and place, never a photo of the organizer. */
export async function GET(request: Request, { params }: { params: Promise<{ id: string }> }) {
  const query = new URL(request.url).searchParams;
  const post = query.get("format") === "instagram";
  const size = post ? SIZES.instagram : SIZES.link;
  const page = await loadEventPage((await params).id);
  if (!page) {
    return new Response(null, { status: 404 });
  }
  const { event } = page;
  const locale = resolveLocale(query.get("lang") ?? page.sourceLocale);
  const title = shorten(withoutEmoji(event.title), 90);
  const venue = shorten(withoutEmoji(event.venue), 90);
  const logo = await readFile(join(process.cwd(), "public/logo-lockup-on-dark.svg"), "base64");
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: size.padding,
          background: "linear-gradient(160deg, #202a26, #34353e)",
          borderBottom: "20px solid #ff603e",
          color: "white",
        }}
      >
        {/* eslint-disable-next-line @next/next/no-img-element, jsx-a11y/alt-text */}
        <img src={`data:image/svg+xml;base64,${logo}`} width={Math.round(273 * size.scale)} height={Math.round(70 * size.scale)} />
        <div style={{ display: "flex", fontSize: (title.length > 45 ? 64 : 84) * size.scale, lineHeight: 1.1 }}>
          {title}
        </div>
        <div style={{ display: "flex", flexDirection: "column", fontSize: 34 * size.scale }}>
          <div style={{ display: "flex", color: "#ff8a6f" }}>
            {formatDateRange(event, locale)}
          </div>
          {venue && <div style={{ display: "flex", marginTop: 12, opacity: 0.85 }}>{venue}</div>}
          {post && <div style={{ display: "flex", marginTop: 48, fontWeight: 700 }}>functionalbox.com</div>}
        </div>
      </div>
    ),
    // Short, so that a corrected date reaches the next preview.
    { width: size.width, height: size.height, headers: { "Cache-Control": "public, max-age=600" } },
  );
}

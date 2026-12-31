"use client";

import dynamic from "next/dynamic";
import Image from "next/image";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState, type CSSProperties, type FormEvent } from "react";
import { Icon } from "@/components/Icon";
import { useSessionUser } from "@/components/RequireAuth";
import { useTouchLayout } from "@/hooks/use-touch-layout";
import { Link } from "@/i18n/navigation";
import { filterEvents, hasActiveFilters, NO_FILTERS } from "@/lib/map-home/filters";
import { outsideAreaProposal } from "@/lib/map-home/location";
import { sortEvents } from "@/lib/map-home/sort";
import {
  BENEFITS,
  EVENT_KINDS,
  FEW_EVENTS,
  widerRadius,
  type Filters,
  type LatLng,
  type LocationMode,
  type SortMode,
} from "@/lib/map-home/types";
import { useDiscoveryEvents } from "@/lib/map-home/use-discovery-events";
import { homeArea, useProfile } from "@/lib/map-home/use-profile";
import { useSearchArea } from "@/lib/map-home/use-search-area";
import { usePlusOffers } from "@/lib/plus/use-plus-offers";
import { zoneQuery } from "@/lib/plus/use-plus-zone";
import { AddressInvite } from "./AddressInvite";
import { AppNavigation } from "./AppNavigation";
import { DiscoveryFilters } from "./DiscoveryFilters";
import { DiscoverySettings } from "./DiscoverySettings";
import { EventList } from "./EventList";
import { EventModal } from "./EventModal";
import { GroupDialog } from "./GroupDialog";
import { LocationPicker } from "./LocationPicker";
import { PlusInvite } from "./PlusInvite";
import styles from "./map-home.module.css";

const EventMap = dynamic(() => import("./EventMap"), {
  ssr: false,
  loading: () => <div className={styles.mapCanvas} />,
});

type OpenDialog = "location" | "settings" | "plus" | null;

/** Height of the list on a phone while the map is in front, without and with a notice in it. */
const PEEK_PX = 208;
const PEEK_NOTICE_PX = 300;

const PLUS_BENEFITS = BENEFITS.filter((benefit) => benefit !== "freeEntry");

const PLACE_FALLBACK_KEYS: Record<LocationMode, string> = {
  default: "location.mapArea",
  precise: "location.myLocation",
  manual: "location.mapArea",
  address: "location.yourAddress",
};

export function MapHomeShell() {
  const t = useTranslations("mapHome");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const touch = useTouchLayout();
  const signedIn = useSessionUser() !== null;
  const profile = useProfile(signedIn);
  const home = homeArea(profile.state);
  const search = useSearchArea(locale, profile.state.status === "loading" ? undefined : home);
  const { area, radiusKm, precise } = search;
  const plus = usePlusOffers(signedIn && area !== null, true, area?.center ?? null);
  const seesOffers = plus.data?.mine?.sees_offers === true;
  // Core answers true for everyone while fbx Plus is switched off, so nothing looks locked then.
  const lockedOut = plus.data?.mine?.sees_offers === false;
  const offersHere = seesOffers || plus.updating ? null : plus.data?.offers.zone;
  const pricesHref = area ? `/pricing?${zoneQuery(area.center)}` : "/pricing";

  const [showAllEvents, setShowAllEvents] = useState(false);
  const interestTags =
    profile.state.status === "ready"
      ? profile.state.profile.interests
      : profile.state.status === "loading"
        ? null
        : [];
  const interests = !interestTags?.length ? "none" : showAllEvents ? "paused" : "filtering";
  const discovery = useDiscoveryEvents(
    area,
    radiusKm,
    interestTags && (interests === "filtering" ? interestTags : []),
  );

  const [filters, setFilters] = useState<Filters>(NO_FILTERS);
  const [sort, setSort] = useState<SortMode>("recommended");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [mobileView, setMobileView] = useState<"map" | "list">("map");
  /** Events at one spot, which no zoom can separate. */
  const [groupIds, setGroupIds] = useState<readonly string[] | null>(null);
  const [dialog, setDialog] = useState<OpenDialog>(null);
  const [inviteDismissed, setInviteDismissed] = useState(false);
  const [viewCenter, setViewCenter] = useState<LatLng | null>(null);
  const [fitRequest, setFitRequest] = useState(0);
  const [placeSearch, setPlaceSearch] = useState<"idle" | "searching">("idle");
  const placeAbortRef = useRef<AbortController | null>(null);

  const preciseRefused = precise === "denied" || precise === "unavailable";
  const inviteOpen =
    preciseRefused &&
    profile.state.status === "ready" &&
    home === null &&
    (area === null || area.mode === "default") &&
    !inviteDismissed &&
    dialog === null;

  const inArea = discovery.data?.events ?? [];
  const visible = sortEvents(filterEvents(inArea, filters), sort, interestTags ?? []);
  const selected = visible.find((event) => event.id === selectedId) ?? null;
  const group = groupIds ? visible.filter((event) => groupIds.includes(event.id)) : [];
  const few =
    discovery.status === "ready" &&
    inArea.length > 0 &&
    inArea.length < FEW_EVENTS &&
    interests !== "filtering" &&
    !hasActiveFilters(filters) &&
    widerRadius(radiusKm) !== null;
  const peek = few ? PEEK_NOTICE_PX : PEEK_PX;
  const kindChips = EVENT_KINDS.filter(
    (kind) =>
      kind !== "community" ||
      filters.kind === "community" ||
      inArea.some((event) => event.kind === "community"),
  );
  const outside =
    area && viewCenter ? outsideAreaProposal(area.center, radiusKm, viewCenter) : null;
  const showLocationNotice = area?.mode === "default" && preciseRefused;

  useEffect(() => {
    setViewCenter(null);
  }, [area?.center.lat, area?.center.lng, radiusKm, fitRequest]);

  useEffect(() => {
    if (selectedId !== null && selected === null) {
      setSelectedId(null);
    }
  }, [selectedId, selected]);

  useEffect(() => {
    return () => {
      placeAbortRef.current?.abort();
    };
  }, []);

  const placeLabel =
    area === null
      ? t("location.finding")
      : (area.label ?? t(PLACE_FALLBACK_KEYS[area.mode]));
  const precisionLabel = t(`location.mode.${area?.mode ?? "default"}`);

  async function locateMe() {
    const status = await search.requestPrecise();
    if (status === "denied" || status === "unavailable") {
      setDialog("location");
    }
    return status;
  }

  async function onSearchSubmit(event: FormEvent) {
    event.preventDefault();
    const query = filters.query.trim();
    if (!query || placeSearch === "searching") {
      return;
    }
    placeAbortRef.current?.abort();
    const controller = new AbortController();
    placeAbortRef.current = controller;
    setPlaceSearch("searching");
    const status = await search.searchPlace(query, controller.signal);
    if (controller.signal.aborted) {
      return;
    }
    setPlaceSearch("idle");
    if (status === "found") {
      setFilters({ ...filters, query: "" });
    }
  }

  return (
    <div className={styles.screen} style={{ "--peek": `${peek}px` } as CSSProperties}>
      <AppNavigation onOpenSettings={() => setDialog("settings")} />

      <section className={styles.toolbar}>
        <div>
          <h1 className={styles.title}>{t("title")}</h1>
          <button
            type="button"
            className={styles.locationButton}
            title={t("location.button")}
            aria-haspopup="dialog"
            onClick={() => setDialog("location")}
          >
            ◎ <strong>{placeLabel}</strong> ·{" "}
            <span className={styles.radiusCue}>{t("location.km", { km: radiusKm })}</span> ·{" "}
            {precisionLabel} ⌄
          </button>
        </div>
        <form className={styles.search} onSubmit={(event) => void onSearchSubmit(event)}>
          <span aria-hidden="true" className={styles.searchGlyph}>
            ⌕
          </span>
          <Image
            src="/favicon-on-light.svg"
            alt=""
            width={26}
            height={26}
            className={styles.searchLogo}
            unoptimized
          />
          <input
            type="search"
            aria-label={t("search.label")}
            placeholder={touch ? placeLabel : t("search.placeholder")}
            value={filters.query}
            onChange={(event) => setFilters({ ...filters, query: event.target.value })}
          />
          <button
            type="button"
            className={styles.radiusButton}
            aria-label={`${t("location.button")}: ${t("location.km", { km: radiusKm })}`}
            aria-haspopup="dialog"
            onClick={() => setDialog("location")}
          >
            <Icon name="filters" size={18} />
            {t("location.km", { km: radiusKm })}
          </button>
        </form>
      </section>

      <DiscoveryFilters
        filters={filters}
        kinds={kindChips}
        benefits={seesOffers ? BENEFITS : ["freeEntry"]}
        locked={lockedOut ? PLUS_BENEFITS : []}
        onChange={setFilters}
        onLocked={() => setDialog("plus")}
      />

      <main className={styles.split}>
        <section
          className={styles.mapPane}
          aria-label={t("map.label")}
        >
          <EventMap
            area={area}
            radiusKm={radiusKm}
            events={visible}
            selectedId={selectedId}
            onSelect={setSelectedId}
            onSelectGroup={setGroupIds}
            onViewChange={setViewCenter}
            onLocateMe={() => void locateMe()}
            locating={precise === "requesting"}
            fitRequest={fitRequest}
            coveredPx={touch ? peek : 0}
          />
          <div className={styles.mapLabel}>
            {placeLabel}
            <small>{t("map.withinRadius", { km: radiusKm })}</small>
          </div>
          {outside && viewCenter && (
            <div className={styles.outsidePrompt} role="status">
              <p>{t("map.outside.title")}</p>
              <div className={styles.promptActions}>
                {outside.expandToKm !== null && (
                  <button
                    type="button"
                    className={`${styles.chip} ${styles.primary}`}
                    onClick={() => search.setRadius(outside.expandToKm!)}
                  >
                    {t("map.outside.expand", { km: outside.expandToKm })}
                  </button>
                )}
                <button
                  type="button"
                  className={`${styles.chip} ${outside.expandToKm === null ? styles.primary : ""}`}
                  onClick={() => search.exploreAt(viewCenter)}
                >
                  {t("map.outside.searchHere")}
                </button>
                <button
                  type="button"
                  className={styles.chip}
                  onClick={() => setFitRequest((value) => value + 1)}
                >
                  {t("map.outside.back")}
                </button>
              </div>
            </div>
          )}
        </section>

        <EventList
          locating={area === null}
          status={discovery.status}
          events={visible}
          totalInArea={inArea.length}
          isDemo={discovery.data?.origin === "demo"}
          selectedId={selectedId}
          onSelect={setSelectedId}
          sort={sort}
          onSortChange={setSort}
          radiusKm={radiusKm}
          showLocationNotice={showLocationNotice}
          precise={precise}
          interests={interests}
          plusNotice={
            offersHere && (
              <p className={styles.notice}>
                {t("plusNotice", { count: offersHere.count })}{" "}
                <Link href={pricesHref} className={styles.plusLink}>
                  {tPlus("sentence")}
                </Link>
              </p>
            )
          }
          expanded={mobileView === "list"}
          onExpandedChange={(open) => setMobileView(open ? "list" : "map")}
          few={few}
          onRetry={discovery.retry}
          onClearFilters={() => setFilters(NO_FILTERS)}
          onWiden={search.setRadius}
          onChooseArea={() => setDialog("location")}
          onShowAllEvents={() => setShowAllEvents(true)}
          onUseInterests={() => setShowAllEvents(false)}
        />
      </main>

      <GroupDialog
        events={selected ? [] : group}
        onSelect={setSelectedId}
        onClose={() => setGroupIds(null)}
      />
      <EventModal event={selected} pricesHref={pricesHref} onClose={() => setSelectedId(null)} />
      <LocationPicker
        open={dialog === "location"}
        onClose={() => setDialog(null)}
        radiusKm={radiusKm}
        onRadiusChange={search.setRadius}
        precise={precise}
        onLocateMe={locateMe}
        onSearchPlace={search.searchPlace}
        eventCount={discovery.status === "ready" ? inArea.length : null}
      />
      <DiscoverySettings
        open={dialog === "settings"}
        onClose={() => setDialog(null)}
        interestTags={profile.state.status === "ready" ? interestTags : null}
        seesOffers={seesOffers}
        saveFailed={profile.interestsFailed}
        onChange={(next) => {
          setShowAllEvents(false);
          void profile.saveInterests(next);
        }}
      />
      {plus.data && lockedOut && (
        <PlusInvite
          open={dialog === "plus"}
          plus={plus.data}
          pricesHref={pricesHref}
          onClose={() => setDialog(null)}
        />
      )}
      <AddressInvite
        open={inviteOpen}
        onClose={() => setInviteDismissed(true)}
        onSave={profile.saveAddress}
      />
    </div>
  );
}

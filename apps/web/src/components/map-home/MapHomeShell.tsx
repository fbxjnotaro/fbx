"use client";

import dynamic from "next/dynamic";
import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { useSessionUser } from "@/components/RequireAuth";
import { Link } from "@/i18n/navigation";
import { filterEvents, NO_FILTERS } from "@/lib/map-home/filters";
import { outsideAreaProposal } from "@/lib/map-home/location";
import { sortEvents } from "@/lib/map-home/sort";
import {
  BENEFITS,
  EVENT_KINDS,
  MAX_RADIUS_KM,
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
import { EventDetailsSheet } from "./EventDetailsSheet";
import { EventList } from "./EventList";
import { LocationPicker } from "./LocationPicker";
import { PlusInvite } from "./PlusInvite";
import styles from "./map-home.module.css";

const EventMap = dynamic(() => import("./EventMap"), {
  ssr: false,
  loading: () => <div className={styles.mapCanvas} />,
});

type OpenDialog = "location" | "settings" | "plus" | null;

const PLUS_BENEFITS = BENEFITS.filter((benefit) => benefit !== "freeEntry");

const PLACE_FALLBACK_KEYS: Record<LocationMode, string> = {
  approximate: "location.yourArea",
  precise: "location.myLocation",
  manual: "location.mapArea",
  address: "location.yourAddress",
};

export function MapHomeShell() {
  const t = useTranslations("mapHome");
  const tPlus = useTranslations("plus");
  const locale = useLocale();
  const signedIn = useSessionUser() !== null;
  const profile = useProfile(signedIn);
  const home = homeArea(profile.state);
  const search = useSearchArea(locale, home);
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
  const [dialog, setDialog] = useState<OpenDialog>(null);
  const [inviteDismissed, setInviteDismissed] = useState(false);
  const [viewCenter, setViewCenter] = useState<LatLng | null>(null);
  const [fitRequest, setFitRequest] = useState(0);
  const [placeSearch, setPlaceSearch] = useState<"idle" | "searching">("idle");
  const sheetRef = useRef<HTMLElement>(null);
  const placeAbortRef = useRef<AbortController | null>(null);

  const preciseRefused = precise === "denied" || precise === "unavailable";
  const inviteOpen =
    preciseRefused &&
    profile.state.status === "ready" &&
    home === null &&
    (area === null || area.mode === "approximate") &&
    !inviteDismissed &&
    dialog === null;

  const inArea = discovery.data?.events ?? [];
  const visible = sortEvents(filterEvents(inArea, filters), sort, interestTags ?? []);
  const selected = visible.find((event) => event.id === selectedId) ?? null;
  const kindChips = EVENT_KINDS.filter(
    (kind) =>
      kind !== "community" ||
      filters.kind === "community" ||
      inArea.some((event) => event.kind === "community"),
  );
  const outside =
    area && viewCenter ? outsideAreaProposal(area.center, radiusKm, viewCenter) : null;
  const showLocationNotice = area?.mode === "approximate" && !area.isFallback && preciseRefused;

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
      : area.isFallback
        ? t("location.fallbackArea")
        : (area.label ?? t(PLACE_FALLBACK_KEYS[area.mode]));
  const precisionLabel = area?.isFallback
    ? t("location.fallbackPrecision")
    : area?.mode === "approximate" && preciseRefused
      ? t("location.deniedApproximate")
      : t(`location.mode.${area?.mode ?? "approximate"}`);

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
    <div className={styles.screen}>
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
          <span aria-hidden="true">⌕</span>
          <input
            type="search"
            aria-label={t("search.label")}
            placeholder={t("search.placeholder")}
            value={filters.query}
            onChange={(event) => setFilters({ ...filters, query: event.target.value })}
          />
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
          className={`${styles.mapPane} ${mobileView === "list" ? styles.mapHidden : ""}`}
          aria-label={t("map.label")}
        >
          <EventMap
            area={area}
            radiusKm={radiusKm}
            events={visible}
            selectedId={selectedId}
            onSelect={setSelectedId}
            onViewChange={setViewCenter}
            onLocateMe={() => void locateMe()}
            locating={precise === "requesting"}
            fitRequest={fitRequest}
            sheetRef={sheetRef}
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
          onToggleExpanded={() => setMobileView(mobileView === "map" ? "list" : "map")}
          onRetry={discovery.retry}
          onClearFilters={() => setFilters(NO_FILTERS)}
          onWiden={() => search.setRadius(MAX_RADIUS_KM)}
          onChooseArea={() => setDialog("location")}
          onShowAllEvents={() => setShowAllEvents(true)}
          onUseInterests={() => setShowAllEvents(false)}
        />

        {selected && (
          <EventDetailsSheet
            key={selected.id}
            event={selected}
            pricesHref={pricesHref}
            onClose={() => setSelectedId(null)}
            sheetRef={sheetRef}
          />
        )}
      </main>

      <nav className={styles.mobileNav} aria-label={t("mobileNav.label")}>
        <button type="button" aria-pressed={mobileView === "map"} onClick={() => setMobileView("map")}>
          <span aria-hidden="true">◉</span>
          {t("mobileNav.map")}
        </button>
        <button type="button" aria-pressed={mobileView === "list"} onClick={() => setMobileView("list")}>
          <span aria-hidden="true">☷</span>
          {t("mobileNav.list")}
        </button>
        <Link href="/dashboard">
          <span aria-hidden="true">▤</span>
          {t("mobileNav.dashboard")}
        </Link>
        <button type="button" onClick={() => setDialog("settings")}>
          <span aria-hidden="true">◯</span>
          {t("mobileNav.profile")}
        </button>
      </nav>

      <LocationPicker
        open={dialog === "location"}
        onClose={() => setDialog(null)}
        radiusKm={radiusKm}
        onRadiusChange={search.setRadius}
        precise={precise}
        onLocateMe={locateMe}
        onSearchPlace={search.searchPlace}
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

"use client";

import { useRef, type MouseEvent, type PointerEvent } from "react";

const START_PX = 8;
const DECIDE_PX = 48;

/**
 * Lets a finger pull a bottom sheet up and down. Closed, the whole sheet is the handle; open, only
 * what is outside `scrollerClass` is, because the rest scrolls.
 */
export function useSheetDrag({
  expanded,
  scrollerClass,
  onExpandedChange,
}: {
  expanded: boolean;
  scrollerClass: string;
  onExpandedChange: (expanded: boolean) => void;
}) {
  const drag = useRef<{ startY: number; startHeight: number; moved: boolean } | null>(null);
  const swallowClick = useRef(false);

  function end(event: PointerEvent<HTMLElement>, settle: boolean) {
    const current = drag.current;
    drag.current = null;
    if (!current?.moved) {
      return;
    }
    const sheet = event.currentTarget;
    sheet.style.height = "";
    sheet.style.transition = "";
    const up = current.startY - event.clientY;
    if (settle && Math.abs(up) > DECIDE_PX) {
      onExpandedChange(up > 0);
    }
  }

  return {
    onPointerDown(event: PointerEvent<HTMLElement>) {
      swallowClick.current = false;
      const inScroller = (event.target as Element).closest(`.${CSS.escape(scrollerClass)}`);
      if (!event.isPrimary || event.pointerType === "mouse" || (expanded && inScroller)) {
        return;
      }
      if (!window.matchMedia("(max-width: 720px)").matches) {
        return;
      }
      drag.current = {
        startY: event.clientY,
        startHeight: event.currentTarget.getBoundingClientRect().height,
        moved: false,
      };
    },
    onPointerMove(event: PointerEvent<HTMLElement>) {
      const current = drag.current;
      if (!current) {
        return;
      }
      const up = current.startY - event.clientY;
      if (!current.moved) {
        if (Math.abs(up) < START_PX) {
          return;
        }
        current.moved = true;
        swallowClick.current = true;
        event.currentTarget.setPointerCapture(event.pointerId);
      }
      event.currentTarget.style.transition = "none";
      event.currentTarget.style.height = `${Math.max(72, current.startHeight + up)}px`;
    },
    onPointerUp: (event: PointerEvent<HTMLElement>) => end(event, true),
    onPointerCancel: (event: PointerEvent<HTMLElement>) => end(event, false),
    /** The end of a drag is not a tap on what lies under the finger. */
    onClickCapture(event: MouseEvent<HTMLElement>) {
      if (swallowClick.current) {
        swallowClick.current = false;
        event.preventDefault();
        event.stopPropagation();
      }
    },
  };
}

"use client";

/** Tune doodle visibility here (inline style avoids stale CSS cache). */
const DOODLE_OPACITY = 0.65;

export function AnimatedBackground() {
  return (
    <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div
        className="fbx-doodle absolute inset-[-10%] scale-105"
        style={{ opacity: DOODLE_OPACITY }}
        aria-hidden
      />
      <div className="fbx-mesh absolute inset-[-20%] opacity-90" aria-hidden />
      <div className="fbx-overlay absolute inset-0" aria-hidden />
    </div>
  );
}

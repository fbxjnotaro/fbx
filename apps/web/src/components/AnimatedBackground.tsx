/** Tune doodle visibility here (inline style avoids stale CSS cache). */
const DOODLE_OPACITY = 0.3;

export function AnimatedBackground() {
  return (
    <div
      className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
      aria-hidden
    >
      <div className="fbx-base absolute inset-0" />
      <div className="fbx-glow absolute inset-[-10%]" />
      <div
        className="fbx-doodle absolute inset-[-10%] scale-105"
        style={{ opacity: DOODLE_OPACITY }}
      />
      <div className="fbx-reach absolute inset-0">
        <span />
        <span />
        <span />
      </div>
      <div className="fbx-overlay absolute inset-0" />
    </div>
  );
}

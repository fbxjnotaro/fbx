export function AboutIllustrationJoin({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 320 240"
      className={className}
      aria-hidden
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect x="40" y="60" width="240" height="140" rx="16" fill="#3f547d" opacity="0.35" />
      <circle cx="100" cy="120" r="36" fill="#ff5e3a" opacity="0.9" />
      <path
        d="M88 120 L96 128 L112 108"
        stroke="white"
        strokeWidth="4"
        fill="none"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <rect x="150" y="95" width="110" height="12" rx="6" fill="white" opacity="0.85" />
      <rect x="150" y="118" width="80" height="10" rx="5" fill="white" opacity="0.5" />
      <rect x="150" y="155" width="90" height="28" rx="14" fill="#b44d92" opacity="0.9" />
      <rect x="165" y="166" width="60" height="6" rx="3" fill="white" opacity="0.7" />
    </svg>
  );
}

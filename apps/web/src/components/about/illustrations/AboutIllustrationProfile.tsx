export function AboutIllustrationProfile({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 320 240"
      className={className}
      aria-hidden
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="160" cy="88" r="40" fill="#b44d92" opacity="0.85" />
      <path
        d="M100 200 Q160 150 220 200"
        fill="#ff5e3a"
        opacity="0.75"
      />
      <rect x="60" y="168" width="70" height="24" rx="12" fill="#3f547d" opacity="0.6" />
      <rect x="145" y="168" width="70" height="24" rx="12" fill="#ff5e3a" opacity="0.5" />
      <rect x="230" y="168" width="50" height="24" rx="12" fill="#b44d92" opacity="0.5" />
      <circle cx="95" cy="180" r="6" fill="white" opacity="0.8" />
      <circle cx="180" cy="180" r="6" fill="white" opacity="0.8" />
      <path
        d="M248 180 L262 180 M255 173 L255 187"
        stroke="white"
        strokeWidth="2"
        opacity="0.8"
      />
    </svg>
  );
}

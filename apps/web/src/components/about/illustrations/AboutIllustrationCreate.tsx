export function AboutIllustrationCreate({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 320 240"
      className={className}
      aria-hidden
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect x="50" y="50" width="220" height="150" rx="14" fill="#3f547d" opacity="0.3" />
      <rect x="70" y="70" width="60" height="50" rx="8" fill="#ff5e3a" opacity="0.85" />
      <rect x="145" y="70" width="60" height="50" rx="8" fill="#b44d92" opacity="0.75" />
      <rect x="220" y="70" width="35" height="50" rx="8" fill="white" opacity="0.25" />
      <rect x="70" y="135" width="185" height="45" rx="10" fill="#ff5e3a" opacity="0.5" />
      <circle cx="95" cy="95" r="12" fill="white" opacity="0.4" />
      <rect x="155" y="88" width="40" height="6" rx="3" fill="white" opacity="0.6" />
      <rect x="155" y="100" width="28" height="5" rx="2" fill="white" opacity="0.4" />
      <path
        d="M228 88 L242 102 M242 88 L228 102"
        stroke="white"
        strokeWidth="3"
        opacity="0.7"
        strokeLinecap="round"
      />
    </svg>
  );
}

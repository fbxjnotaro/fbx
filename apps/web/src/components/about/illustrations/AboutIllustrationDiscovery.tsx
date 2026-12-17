export function AboutIllustrationDiscovery({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 320 240"
      className={className}
      aria-hidden
      xmlns="http://www.w3.org/2000/svg"
    >
      <circle cx="160" cy="120" r="70" fill="#3f547d" opacity="0.25" />
      <circle cx="160" cy="120" r="45" fill="#b44d92" opacity="0.35" />
      <circle cx="160" cy="120" r="8" fill="#ff5e3a" />
      <circle cx="120" cy="95" r="10" fill="#ff5e3a" opacity="0.9" />
      <circle cx="200" cy="100" r="8" fill="#ff5e3a" opacity="0.7" />
      <circle cx="175" cy="155" r="9" fill="#b44d92" opacity="0.85" />
      <circle cx="130" cy="145" r="7" fill="white" opacity="0.6" />
      <path
        d="M160 50 L160 75 M160 165 L160 190 M70 120 L95 120 M225 120 L250 120"
        stroke="white"
        strokeWidth="2"
        opacity="0.4"
        strokeLinecap="round"
      />
      <rect x="55" y="35" width="80" height="36" rx="8" fill="#ff5e3a" opacity="0.8" />
      <rect x="65" y="45" width="50" height="6" rx="3" fill="white" opacity="0.7" />
      <rect x="65" y="56" width="35" height="5" rx="2" fill="white" opacity="0.5" />
    </svg>
  );
}

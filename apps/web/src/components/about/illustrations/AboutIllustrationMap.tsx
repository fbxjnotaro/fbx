export function AboutIllustrationMap({ className }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 320 240"
      className={className}
      aria-hidden
      xmlns="http://www.w3.org/2000/svg"
    >
      <rect x="40" y="40" width="240" height="160" rx="12" fill="#3f547d" opacity="0.3" />
      <rect x="50" y="50" width="220" height="140" rx="8" fill="#1a2332" opacity="0.5" />
      
      <path
        d="M60 100 Q100 80 140 95 T220 90"
        stroke="#b44d92"
        strokeWidth="3"
        fill="none"
        opacity="0.4"
      />
      <path
        d="M70 140 Q110 120 150 135 T240 130"
        stroke="#b44d92"
        strokeWidth="2"
        fill="none"
        opacity="0.3"
      />
      
      <g transform="translate(130, 100)">
        <ellipse cx="0" cy="12" rx="8" ry="3" fill="#000000" opacity="0.3" />
        <path
          d="M0 0 Q-8 6 -8 12 Q-8 18 0 24 Q8 18 8 12 Q8 6 0 0Z"
          fill="#ff5e3a"
        />
        <circle cx="0" cy="10" r="4" fill="white" opacity="0.9" />
      </g>
      
      <g transform="translate(180, 130)">
        <ellipse cx="0" cy="10" rx="6" ry="2" fill="#000000" opacity="0.3" />
        <path
          d="M0 0 Q-6 5 -6 10 Q-6 15 0 20 Q6 15 6 10 Q6 5 0 0Z"
          fill="#b44d92"
          opacity="0.9"
        />
        <circle cx="0" cy="8" r="3" fill="white" opacity="0.8" />
      </g>
      
      <g transform="translate(100, 150)">
        <ellipse cx="0" cy="10" rx="6" ry="2" fill="#000000" opacity="0.3" />
        <path
          d="M0 0 Q-6 5 -6 10 Q-6 15 0 20 Q6 15 6 10 Q6 5 0 0Z"
          fill="#ff5e3a"
          opacity="0.7"
        />
        <circle cx="0" cy="8" r="3" fill="white" opacity="0.8" />
      </g>
      
      <g transform="translate(210, 90)">
        <ellipse cx="0" cy="8" rx="5" ry="2" fill="#000000" opacity="0.3" />
        <path
          d="M0 0 Q-5 4 -5 8 Q-5 12 0 16 Q5 12 5 8 Q5 4 0 0Z"
          fill="white"
          opacity="0.6"
        />
        <circle cx="0" cy="6" r="2" fill="#ff5e3a" opacity="0.9" />
      </g>
      
      <circle cx="130" cy="100" r="30" fill="none" stroke="#ff5e3a" strokeWidth="2" opacity="0.3" strokeDasharray="4 4" />
    </svg>
  );
}

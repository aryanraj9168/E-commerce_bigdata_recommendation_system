export function BrandMark({ size = 34 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      role="img"
      aria-label="BigData Commerce logo"
      className="flex-shrink-0"
    >
      <defs>
        <linearGradient id="metronic-logo-grad" x1="0" y1="0" x2="40" y2="40" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#3E97FF" />
          <stop offset="100%" stopColor="#7239EA" />
        </linearGradient>
      </defs>
      <circle cx="20" cy="20" r="18" fill="url(#metronic-logo-grad)" />
      {/* Bold white "D" monogram matching the top-left emblem in the reference image */}
      <path
        d="M14 12H20.5C24.9183 12 28 15.134 28 20C28 24.866 24.9183 28 20.5 28H14V12ZM18 15.6V24.4H20.3C22.8 24.4 24.2 22.7 24.2 20C24.2 17.3 22.8 15.6 20.3 15.6H18Z"
        fill="#FFFFFF"
      />
    </svg>
  )
}

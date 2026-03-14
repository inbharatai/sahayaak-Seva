'use client';

export function DeviceMockup() {
  return (
    <svg
      viewBox="0 0 420 840"
      className="h-full w-full"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <linearGradient id="deviceGradient" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#1f2937" />
          <stop offset="100%" stopColor="#111827" />
        </linearGradient>
        <filter id="deviceShadow" x="-50%" y="-50%" width="200%" height="200%">
          <feDropShadow dx="0" dy="8" stdDeviation="16" floodColor="#000" floodOpacity="0.3" />
        </filter>
      </defs>

      <g filter="url(#deviceShadow)">
        <rect x="30" y="20" width="360" height="800" rx="48" fill="url(#deviceGradient)" />
        <rect x="40" y="32" width="340" height="776" rx="40" fill="#0f172a" />

        <g>
          <rect x="50" y="50" width="320" height="640" rx="24" fill="#ffffff" />

          <rect x="60" y="70" width="300" height="80" rx="16" fill="#fff7ed" />
          <circle cx="90" cy="110" r="14" fill="#ff9933" opacity="0.3" />
          <text x="110" y="115" fontSize="18" fontWeight="600" fill="#1f2937" fontFamily="system-ui, sans-serif">
            Sahaayak Seva
          </text>

          <g>
            <rect x="60" y="180" width="150" height="100" rx="12" fill="#ffedd5" />
            <text x="75" y="215" fontSize="20" fontWeight="700" fill="#7c2d12" fontFamily="system-ui, sans-serif">
              Priority
            </text>
            <text x="75" y="245" fontSize="13" fontWeight="500" fill="#92400e" fontFamily="system-ui, sans-serif">
              Growth review due
            </text>

            <rect x="220" y="180" width="150" height="100" rx="12" fill="#dcfce7" />
            <text x="235" y="215" fontSize="20" fontWeight="700" fill="#166534" fontFamily="system-ui, sans-serif">
              Scheme
            </text>
            <text x="235" y="245" fontSize="13" fontWeight="500" fill="#3f6319" fontFamily="system-ui, sans-serif">
              PMMVY eligibility
            </text>
          </g>

          <rect x="60" y="310" width="300" height="60" rx="12" fill="#f3f4f6" />
          <text x="75" y="335" fontSize="12" fontWeight="600" fill="#6b7280" fontFamily="system-ui, sans-serif">
            AI Assistant
          </text>
          <text x="75" y="358" fontSize="11" fontWeight="500" fill="#9ca3af" fontFamily="system-ui, sans-serif">
            Schedule visit Wednesday. Export form.
          </text>

          <g>
            <rect x="60" y="400" width="140" height="80" rx="10" fill="#f0fdf4" />
            <circle cx="80" cy="420" r="6" fill="#16a34a" />
            <text x="95" y="425" fontSize="11" fontWeight="600" fill="#166534" fontFamily="system-ui, sans-serif">
              Location set
            </text>
            <circle cx="80" cy="455" r="6" fill="#16a34a" />
            <text x="95" y="460" fontSize="11" fontWeight="600" fill="#166534" fontFamily="system-ui, sans-serif">
              Offline ready
            </text>

            <rect x="220" y="400" width="140" height="80" rx="10" fill="#eff6ff" />
            <circle cx="240" cy="420" r="6" fill="#2563eb" />
            <text x="255" y="425" fontSize="11" fontWeight="600" fill="#1d4ed8" fontFamily="system-ui, sans-serif">
              Sync pending
            </text>
            <circle cx="240" cy="455" r="6" fill="#2563eb" />
            <text x="255" y="460" fontSize="11" fontWeight="600" fill="#1d4ed8" fontFamily="system-ui, sans-serif">
              2 exports ready
            </text>
          </g>

          <g>
            <rect x="60" y="520" width="72" height="72" rx="12" fill="#fee2e2" />
            <text x="67" y="551" fontSize="24" fontWeight="700" fill="#dc2626" fontFamily="system-ui, sans-serif">
              📋
            </text>

            <rect x="144" y="520" width="72" height="72" rx="12" fill="#dbeafe" />
            <text x="151" y="551" fontSize="24" fontWeight="700" fill="#2563eb" fontFamily="system-ui, sans-serif">
              🔔
            </text>

            <rect x="228" y="520" width="72" height="72" rx="12" fill="#fef3c7" />
            <text x="235" y="551" fontSize="24" fontWeight="700" fill="#d97706" fontFamily="system-ui, sans-serif">
              📸
            </text>

            <rect x="312" y="520" width="48" height="72" rx="8" fill="#f3f4f6" />
            <text x="320" y="551" fontSize="20" fontWeight="700" fill="#6b7280" fontFamily="system-ui, sans-serif">
              ⋮
            </text>
          </g>

          <rect x="60" y="620" width="300" height="50" rx="12" fill="#000" />
          <text x="90" y="652" fontSize="16" fontWeight="700" fill="#fff" fontFamily="system-ui, sans-serif">
            Share to WhatsApp
          </text>
        </g>

        <rect x="40" y="32" width="340" height="776" rx="40" fill="none" stroke="#1f2937" strokeWidth="1" opacity="0.5" />
      </g>

      <circle cx="210" cy="70" r="12" fill="#0f172a" />
    </svg>
  );
}

export function FieldWorkIllustration() {
  return (
    <svg
      viewBox="0 0 480 360"
      className="h-auto w-full"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <linearGradient id="skyGradient" x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#0ea5e9" />
          <stop offset="100%" stopColor="#e0f2fe" />
        </linearGradient>
        <linearGradient id="plantGradient" x1="0%" y1="100%" x2="0%" y2="0%">
          <stop offset="0%" stopColor="#15803d" />
          <stop offset="100%" stopColor="#86efac" />
        </linearGradient>
      </defs>

      <rect width="480" height="360" fill="url(#skyGradient)" />

      <ellipse cx="240" cy="320" rx="200" ry="50" fill="#86efac" opacity="0.4" />

      <g>
        <circle cx="120" cy="240" r="45" fill="#fbbf24" opacity="0.2" />
        <circle cx="125" cy="235" r="40" fill="#fcd34d" opacity="0.3" />
        <circle cx="130" cy="230" r="35" fill="#fef3c7" opacity="0.4" />
      </g>

      <g>
        <rect x="80" y="160" width="120" height="140" rx="8" fill="#f5f3ff" stroke="#d8b4fe" strokeWidth="2" />
        <rect x="85" y="170" width="110" height="70" fill="#fff" />
        <rect x="85" y="250" width="50" height="45" fill="#dbeafe" />
        <rect x="145" y="250" width="50" height="45" fill="#e9d5ff" />
      </g>

      <g>
        <circle cx="280" cy="220" r="50" fill="#fecaca" />
        <circle cx="285" cy="215" r="42" fill="#fca5a5" />
        <g>
          <circle cx="265" cy="210" r="5" fill="#1f2937" />
          <circle cx="295" cy="210" r="5" fill="#1f2937" />
          <path d="M 270 225 Q 280 230 290 225" stroke="#1f2937" strokeWidth="2" fill="none" />
        </g>
      </g>

      <g>
        <rect x="300" y="140" width="100" height="160" rx="6" fill="#f0fdf4" stroke="#86efac" strokeWidth="2" />
        <circle cx="320" cy="160" r="12" fill="#22c55e" />
        <circle cx="350" cy="150" r="14" fill="#22c55e" />
        <circle cx="370" cy="165" r="10" fill="#22c55e" />
        <rect x="305" y="200" width="90" height="40" fill="#e0f2fe" />
        <text x="350" y="225" fontSize="12" fontWeight="600" fill="#0369a1" fontFamily="system-ui, sans-serif" textAnchor="middle">
          ✓ Growth good
        </text>
      </g>

      <g opacity="0.6">
        <circle cx="440" cy="60" r="20" fill="#ff9933" />
        <circle cx="420" cy="100" r="15" fill="#138808" opacity="0.6" />
        <circle cx="460" cy="110" r="16" fill="#1d4ed8" opacity="0.5" />
      </g>
    </svg>
  );
}

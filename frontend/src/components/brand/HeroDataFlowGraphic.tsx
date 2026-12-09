'use client'
import { useState } from 'react'
import { Pause, Play } from 'lucide-react'

const EVENT_STREAMS = [
  { label: 'View', weight: 'w=1.0', y: 42, color: '#009EF7' },
  { label: 'Click', weight: 'w=2.0', y: 90, color: '#50CD89' },
  { label: 'Cart Add', weight: 'w=4.0', y: 138, color: '#009EF7' },
  { label: 'Purchase', weight: 'w=5.0', y: 186, color: '#7239EA' },
  { label: 'Review', weight: 'w=4.5', y: 234, color: '#FFC700' },
]

export function HeroDataFlowGraphic() {
  const [paused, setPaused] = useState(false)

  return (
    <div className="glass-elevated rounded-2xl p-4 sm:p-5 relative overflow-hidden">
      <div className="flex items-center justify-between gap-2 mb-3">
        <div>
          <p className="text-xs font-mono uppercase tracking-wider text-[#009EF7] font-semibold">
            Distributed Architecture Blueprint
          </p>
          <p className="text-xs text-[#92929F]">
            Weighted Event Streams → Kafka & HDFS → Spark MLlib → Serving Cache
          </p>
        </div>
        <button
          type="button"
          onClick={() => setPaused((p) => !p)}
          aria-label={paused ? 'Play data flow diagram animation' : 'Pause data flow diagram animation'}
          className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-[#1B1B29] hover:bg-[#26273B] border border-[#2B2B40] text-xs text-white font-medium transition-colors"
        >
          {paused ? <Play size={11} aria-hidden="true" /> : <Pause size={11} aria-hidden="true" />}
          {paused ? 'Play' : 'Pause'}
        </button>
      </div>

      <svg
        viewBox="0 0 640 280"
        className="w-full h-auto block"
        role="img"
        aria-label="Vector flow diagram illustrating e-commerce interaction events flowing into Kafka and Hadoop HDFS, processed by Apache Spark MLlib for ALS recommendations, K-Means segmentation, and purchase prediction, and served via PostgreSQL, Redis, and FastAPI."
      >
        <defs>
          <linearGradient id="hub-glow" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#009EF7" stopOpacity="0.16" />
            <stop offset="50%" stopColor="#7239EA" stopOpacity="0.10" />
            <stop offset="100%" stopColor="#50CD89" stopOpacity="0.14" />
          </linearGradient>
          <linearGradient id="stroke-flow" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#009EF7" />
            <stop offset="55%" stopColor="#7239EA" />
            <stop offset="100%" stopColor="#50CD89" />
          </linearGradient>
        </defs>

        {/* Warm parchment canvas */}
        <rect x="0" y="0" width="640" height="280" rx="14" fill="#1B1B29" stroke="rgba(255, 255, 255, 0.06)" />

        {/* Stream lines from events -> Kafka/HDFS Hub */}
        {EVENT_STREAMS.map((ev) => (
          <g key={ev.label}>
            <path
              d={`M 136 ${ev.y} C 185 ${ev.y}, 190 140, 232 140`}
              fill="none"
              stroke={ev.color}
              strokeOpacity="0.55"
              strokeWidth="1.6"
              strokeDasharray="6 6"
              className={!paused ? 'animate-flow-dash' : ''}
            />
            <rect
              x="14"
              y={ev.y - 15}
              width="122"
              height="30"
              rx="8"
              fill="#1E1E2D"
              stroke={ev.color}
              strokeOpacity="0.45"
              strokeWidth="1.15"
            />
            <circle cx="28" cy={ev.y} r="3.5" fill={ev.color} />
            <text x="38" y={ev.y + 4} fill="#FFFFFF" fontSize="11" fontWeight="600">
              {ev.label}
            </text>
            <text x="128" y={ev.y + 4} textAnchor="end" fill="#7E8299" fontSize="10" fontFamily="monospace">
              {ev.weight}
            </text>
          </g>
        ))}

        {/* Ingestion & Storage Hub: Kafka + HDFS */}
        <g>
          <rect
            x="232"
            y="58"
            width="120"
            height="164"
            rx="14"
            fill="#1E1E2D"
            stroke="rgba(56, 189, 248, 0.45)"
            strokeWidth="1.4"
          />
          <text x="292" y="84" textAnchor="middle" fill="#009EF7" fontSize="10" fontWeight="700" letterSpacing="1">
            INGEST & LAKE
          </text>

          <rect x="246" y="98" width="92" height="44" rx="8" fill="#1B1B29" stroke="rgba(96, 165, 250,0.35)" />
          <text x="292" y="117" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="600">
            Apache Kafka
          </text>
          <text x="292" y="132" textAnchor="middle" fill="#7E8299" fontSize="9.5">
            4 Topics · Stream
          </text>

          <rect x="246" y="156" width="92" height="48" rx="8" fill="#1B1B29" stroke="rgba(56, 189, 248,0.35)" />
          <text x="292" y="176" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="600">
            Hadoop HDFS
          </text>
          <text x="292" y="191" textAnchor="middle" fill="#7E8299" fontSize="9.5">
            Parquet · 128 MB
          </text>
        </g>

        {/* Link Hub -> Spark Compute */}
        <path
          d="M 352 140 L 392 140"
          fill="none"
          stroke="url(#stroke-flow)"
          strokeWidth="2.2"
          strokeDasharray="6 6"
          className={!paused ? 'animate-flow-dash' : ''}
        />

        {/* Spark Compute & MLlib */}
        <g>
          <rect
            x="392"
            y="42"
            width="126"
            height="196"
            rx="14"
            fill="url(#hub-glow)"
            stroke="rgba(123, 75, 122, 0.45)"
            strokeWidth="1.4"
          />
          <text x="455" y="64" textAnchor="middle" fill="#7239EA" fontSize="10" fontWeight="700" letterSpacing="1">
            SPARK 3.5 + MLLIB
          </text>

          {[
            { name: 'ETL & Cleaning', sub: 'Dedup · IQR · RFM', y: 76, color: '#009EF7' },
            { name: 'Implicit ALS', sub: 'Top-K Recs', y: 118, color: '#7239EA' },
            { name: 'K-Means', sub: 'Behavioral Clusters', y: 160, color: '#50CD89' },
            { name: 'Spark SQL + LR', sub: 'Analytics & Intent', y: 202, color: '#009EF7' },
          ].map((box) => (
            <g key={box.name}>
              <rect
                x="404"
                y={box.y - 4}
                width="102"
                height="34"
                rx="7"
                fill="#1E1E2D"
                stroke={box.color}
                strokeOpacity="0.4"
              />
              <text x="455" y={box.y + 11} textAnchor="middle" fill="#FFFFFF" fontSize="10.5" fontWeight="600">
                {box.name}
              </text>
              <text x="455" y={box.y + 23} textAnchor="middle" fill="#7E8299" fontSize="9">
                {box.sub}
              </text>
            </g>
          ))}
        </g>

        {/* Spark -> Serving Layers */}
        {[72, 140, 208].map((targetY) => (
          <path
            key={targetY}
            d={`M 518 140 C 534 140, 534 ${targetY}, 548 ${targetY}`}
            fill="none"
            stroke="#50CD89"
            strokeOpacity="0.6"
            strokeWidth="1.7"
            strokeDasharray="6 6"
            className={!paused ? 'animate-flow-dash' : ''}
          />
        ))}

        {/* Serving Destinations */}
        {[
          { label: 'PostgreSQL', sub: 'Serving DB', y: 72, color: '#50CD89' },
          { label: 'Redis Cache', sub: 'Pub/Sub + Sub-ms', y: 140, color: '#009EF7' },
          { label: 'FastAPI', sub: 'REST + SSE/WS', y: 208, color: '#009EF7' },
        ].map((dest) => (
          <g key={dest.label}>
            <rect
              x="548"
              y={dest.y - 22}
              width="78"
              height="44"
              rx="9"
              fill="#1E1E2D"
              stroke={dest.color}
              strokeOpacity="0.45"
              strokeWidth="1.25"
            />
            <text x="587" y={dest.y - 2} textAnchor="middle" fill="#FFFFFF" fontSize="10.5" fontWeight="600">
              {dest.label}
            </text>
            <text x="587" y={dest.y + 12} textAnchor="middle" fill="#7E8299" fontSize="9">
              {dest.sub}
            </text>
          </g>
        ))}
      </svg>
    </div>
  )
}

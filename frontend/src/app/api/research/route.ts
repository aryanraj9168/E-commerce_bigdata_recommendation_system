import { NextRequest, NextResponse } from 'next/server'
import fs from 'fs'
import path from 'path'
import readline from 'readline'
import zlib from 'zlib'
import { Readable } from 'stream'
import type { ReadableStream as WebReadableStream } from 'stream/web'
import { metric } from '@vercel/functions'
import BUNDLED_SUMMARIES from '@/data/researchSummaries.json'

/**
 * Server-side CSV Research Adapter (Next.js App Router / Vercel Function).
 * - Summary CSVs: served instantly from local disk or bundled researchSummaries.json.
 * - Large paginated CSVs: streamed from local csv files/, local data/datasets/*.csv.gz,
 *   or directly from GitHub Raw (.csv.gz gunzipped on the fly with early stream abort)
 *   so every dataset works live on Vercel without exceeding serverless memory/bundle limits.
 */

const LOCAL_CSV_DIR = path.resolve(process.cwd(), '..', '..', 'csv files')
const LOCAL_DATASETS_DIR = path.resolve(process.cwd(), '..', 'data', 'datasets')
const GITHUB_RAW_BASE =
  process.env.RESEARCH_DATASETS_BASE_URL ||
  'https://raw.githubusercontent.com/aryanraj9168/E-commerce_bigdata_recommendation_system/main/data/datasets'

export const dynamic = 'force-dynamic'
export const runtime = 'nodejs'

interface CsvMeta {
  filename: string
  gzFilename?: string
  totalRows: number
  sizeLabel: string
  description: string
  category: 'summary' | 'paginated'
  currencyNote: string
}

const CSV_CATALOG: Record<string, CsvMeta> = {
  'als_evaluation_improved.csv': {
    filename: 'als_evaluation_improved.csv',
    totalRows: 1,
    sizeLabel: '192 B',
    description: 'Implicit ALS (64 factors, 20 iterations) evaluation across 10,000 customers',
    category: 'summary',
    currencyNote: 'Dimensionless ranking metrics',
  },
  'category_analytics.csv': {
    filename: 'category_analytics.csv',
    totalRows: 5,
    sizeLabel: '459 B',
    description: '10,000,000 transactions aggregated across 5 product categories',
    category: 'summary',
    currencyNote: 'No currency specified in source CSV',
  },
  'regional_analytics.csv': {
    filename: 'regional_analytics.csv',
    totalRows: 4,
    sizeLabel: '390 B',
    description: '10,000,000 transactions aggregated across 4 regions (Sylhet, Dhaka, Rajshahi, Chittagong)',
    category: 'summary',
    currencyNote: 'No currency specified in source CSV',
  },
  'customer_segment_report.csv': {
    filename: 'customer_segment_report.csv',
    totalRows: 4,
    sizeLabel: '334 B',
    description: '4-cluster K-Means behavioral profile summarizing 999,949 customers',
    category: 'summary',
    currencyNote: 'No currency specified in source CSV',
  },
  'kmeans_evaluation.csv': {
    filename: 'kmeans_evaluation.csv',
    totalRows: 1,
    sizeLabel: '107 B',
    description: 'K-Means evaluation (K=4, Silhouette 0.3475, Training Cost 4,174,786.54)',
    category: 'summary',
    currencyNote: 'Dimensionless clustering metrics',
  },
  'high_value_customer_evaluation.csv': {
    filename: 'high_value_customer_evaluation.csv',
    totalRows: 1,
    sizeLabel: '254 B',
    description: 'Logistic Regression High-Value Customer Classifier (Spending threshold 7869.0)',
    category: 'summary',
    currencyNote: 'No currency specified for threshold',
  },
  'als_customer_recommendations.csv': {
    filename: 'als_customer_recommendations.csv',
    gzFilename: 'als_customer_recommendations.csv.gz',
    totalRows: 500_000,
    sizeLabel: '16.5 MB',
    description: 'Exported Top-10 ALS product recommendations across 50,000 sampled users',
    category: 'paginated',
    currencyNote: 'Recommendation score (implicit)',
  },
  'customer_analytics.csv': {
    filename: 'customer_analytics.csv',
    gzFilename: 'customer_analytics.csv.gz',
    totalRows: 999_949,
    sizeLabel: '70.2 MB',
    description: 'Per-customer RFM spending and purchase spans across 999,949 customers',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'customer_cluster_assignments.csv': {
    filename: 'customer_cluster_assignments.csv',
    gzFilename: 'customer_cluster_assignments.csv.gz',
    totalRows: 375_606,
    sizeLabel: '152.0 MB',
    description: 'Exported customer cluster assignments with raw/scaled feature vectors (375,606 rows)',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'high_value_customer_predictions.csv': {
    filename: 'high_value_customer_predictions.csv',
    gzFilename: 'high_value_customer_predictions.csv.gz',
    totalRows: 999_949,
    sizeLabel: '95.2 MB',
    description: 'Per-customer high-value classification predictions & probabilities',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'product_performance.csv': {
    filename: 'product_performance.csv',
    gzFilename: 'product_performance.csv.gz',
    totalRows: 249_995,
    sizeLabel: '17.0 MB',
    description: 'Product-level sales, units sold, average price, and customer reach',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'daily_product_demand.csv': {
    filename: 'daily_product_demand.csv',
    gzFilename: 'daily_product_demand_2023_H1.csv.gz',
    totalRows: 9_471_164,
    sizeLabel: '398.7 MB',
    description: 'Daily product-level demand time-series (9,471,164 rows across 2023 H1 & H2)',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
}

function parseCsvLine(line: string): string[] {
  const result: string[] = []
  let cur = ''
  let inQuotes = false
  for (let i = 0; i < line.length; i++) {
    const ch = line[i]
    if (ch === '"') {
      inQuotes = !inQuotes
    } else if (ch === ',' && !inQuotes) {
      result.push(cur)
      cur = ''
    } else {
      cur += ch
    }
  }
  result.push(cur)
  return result
}

async function readSmallCsv(filepath: string) {
  const text = await fs.promises.readFile(filepath, 'utf-8')
  const lines = text.split(/\r?\n/).filter((l) => l.trim().length > 0)
  if (lines.length === 0) return { headers: [], rows: [] }
  const headers = parseCsvLine(lines[0])
  const rows = lines.slice(1).map((line) => {
    const vals = parseCsvLine(line)
    const obj: Record<string, string> = {}
    headers.forEach((h, i) => {
      obj[h] = vals[i] ?? ''
    })
    return obj
  })
  return { headers, rows }
}

function readPaginatedFromLineStream(
  lineSource: NodeJS.ReadableStream,
  cleanup: () => void,
  page: number,
  pageSize: number,
  search: string
) {
  const startIdx = (page - 1) * pageSize
  const endIdx = startIdx + pageSize
  const searchLower = search.trim().toLowerCase()
  const maxLinesToScan = searchLower ? 25_000 : endIdx + 1

  return new Promise<{
    headers: string[]
    rows: Record<string, string>[]
    scannedLimitReached: boolean
  }>((resolve, reject) => {
    const rl = readline.createInterface({ input: lineSource, crlfDelay: Infinity })

    let headers: string[] = []
    const matchedRows: Record<string, string>[] = []
    let lineNum = 0
    let matchedCount = 0
    let scannedLimitReached = false
    let settled = false

    const finish = () => {
      if (settled) return
      settled = true
      try {
        rl.close()
      } catch {}
      try {
        cleanup()
      } catch {}
      resolve({ headers, rows: matchedRows, scannedLimitReached })
    }

    rl.on('line', (line) => {
      if (settled || !line.trim()) return
      if (lineNum === 0) {
        headers = parseCsvLine(line)
        lineNum++
        return
      }
      lineNum++

      if (searchLower) {
        if (line.toLowerCase().includes(searchLower)) {
          if (matchedCount >= startIdx && matchedCount < endIdx) {
            const vals = parseCsvLine(line)
            const obj: Record<string, string> = {}
            headers.forEach((h, i) => {
              const v = vals[i] ?? ''
              obj[h] = v.length > 90 ? v.slice(0, 87) + '...' : v
            })
            matchedRows.push(obj)
          }
          matchedCount++
        }
        if (matchedRows.length >= pageSize || lineNum > maxLinesToScan) {
          if (lineNum > maxLinesToScan) scannedLimitReached = true
          finish()
        }
      } else {
        const dataIdx = lineNum - 2
        if (dataIdx >= startIdx && dataIdx < endIdx) {
          const vals = parseCsvLine(line)
          const obj: Record<string, string> = {}
          headers.forEach((h, i) => {
            const v = vals[i] ?? ''
            obj[h] = v.length > 90 ? v.slice(0, 87) + '...' : v
          })
          matchedRows.push(obj)
        }
        if (dataIdx >= endIdx) {
          finish()
        }
      }
    })

    rl.on('close', finish)
    rl.on('error', (err) => {
      if (!settled) {
        settled = true
        cleanup()
        reject(err)
      }
    })
    lineSource.on('error', (err) => {
      if (!settled) {
        settled = true
        cleanup()
        reject(err)
      }
    })
  })
}

async function readPaginatedCsv(
  meta: CsvMeta,
  page: number,
  pageSize: number,
  search: string
) {
  // 1. Local uncompressed CSV (fastest in local dev)
  const localRaw = path.join(LOCAL_CSV_DIR, meta.filename)
  if (fs.existsSync(localRaw)) {
    const stream = fs.createReadStream(localRaw, { encoding: 'utf-8' })
    return {
      source: 'local-csv',
      ...(await readPaginatedFromLineStream(stream, () => stream.destroy(), page, pageSize, search)),
    }
  }

  // 2. Local gzipped CSV in data/datasets/
  const gzName = meta.gzFilename || `${meta.filename}.gz`
  const localGz = path.join(LOCAL_DATASETS_DIR, gzName)
  if (fs.existsSync(localGz)) {
    const rawStream = fs.createReadStream(localGz)
    const gunzip = zlib.createGunzip()
    rawStream.on('error', () => {})
    gunzip.on('error', () => {})
    rawStream.pipe(gunzip)
    return {
      source: 'repo-gzip',
      ...(await readPaginatedFromLineStream(
        gunzip,
        () => {
          rawStream.destroy()
          gunzip.destroy()
        },
        page,
        pageSize,
        search
      )),
    }
  }

  // 3. Live on Vercel: stream .csv.gz from GitHub Raw and abort early once page is collected
  const remoteUrl = `${GITHUB_RAW_BASE}/${gzName}`
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 12_000)

  const res = await fetch(remoteUrl, {
    signal: controller.signal,
    cache: 'no-store',
  })
  if (!res.ok || !res.body) {
    clearTimeout(timeout)
    throw new Error(`Unable to stream ${gzName} from dataset store (HTTP ${res.status})`)
  }

  const nodeStream = Readable.fromWeb(res.body as unknown as WebReadableStream)
  const gunzip = zlib.createGunzip()
  nodeStream.on('error', () => {})
  gunzip.on('error', () => {})
  nodeStream.pipe(gunzip)

  const result = await readPaginatedFromLineStream(
    gunzip,
    () => {
      clearTimeout(timeout)
      controller.abort()
      nodeStream.destroy()
      gunzip.destroy()
    },
    page,
    pageSize,
    search
  )

  return {
    source: 'github-raw-stream',
    ...result,
  }
}

export async function GET(req: NextRequest) {
  const startedAt = performance.now()
  const { searchParams } = new URL(req.url)
  const mode = searchParams.get('mode') || 'summaries'

  try {
    if (mode === 'summaries') {
      const summaryFiles = Object.values(CSV_CATALOG).filter((c) => c.category === 'summary')
      const summaries: Record<string, unknown> = { ...BUNDLED_SUMMARIES }
      let sourceLabel = 'bundled-datasets'

      if (fs.existsSync(LOCAL_CSV_DIR)) {
        sourceLabel = 'csv files'
        for (const meta of summaryFiles) {
          const fp = path.join(LOCAL_CSV_DIR, meta.filename)
          if (fs.existsSync(fp)) {
            summaries[meta.filename] = await readSmallCsv(fp)
          }
        }
      }

      metric('research.request', 1, { mode: 'summaries', outcome: 'success' })
      metric('research.duration_ms', performance.now() - startedAt, { mode: 'summaries' })

      return NextResponse.json({
        available: true,
        csvDirName: sourceLabel,
        catalog: CSV_CATALOG,
        summaries,
      })
    }

    if (mode === 'slice') {
      const file = searchParams.get('file') || 'als_customer_recommendations.csv'
      const meta = CSV_CATALOG[file]
      if (!meta) {
        metric('research.request', 1, { mode: 'slice', outcome: 'invalid' })
        return NextResponse.json({ error: 'Unknown CSV file requested' }, { status: 400 })
      }
      const page = Math.max(1, Math.min(10_000, Number(searchParams.get('page') || 1)))
      const pageSize = Math.max(5, Math.min(25, Number(searchParams.get('pageSize') || 15)))
      const search = searchParams.get('search') || ''

      const result = await readPaginatedCsv(meta, page, pageSize, search)

      metric('research.request', 1, { mode: 'slice', outcome: 'success' })
      metric('research.duration_ms', performance.now() - startedAt, { mode: 'slice' })

      return NextResponse.json({
        available: true,
        file: meta.filename,
        meta,
        page,
        pageSize,
        search,
        ...result,
      })
    }

    metric('research.request', 1, { mode: 'unknown', outcome: 'invalid' })
    return NextResponse.json({ error: 'Invalid mode' }, { status: 400 })
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : 'Failed to inspect CSV files'
    metric('research.request', 1, { mode, outcome: 'error' })
    metric('research.duration_ms', performance.now() - startedAt, { mode })
    return NextResponse.json({ available: false, error: message }, { status: 500 })
  }
}

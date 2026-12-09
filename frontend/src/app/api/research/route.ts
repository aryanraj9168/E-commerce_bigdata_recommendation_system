import { NextRequest, NextResponse } from 'next/server'
import fs from 'fs'
import path from 'path'
import readline from 'readline'

/**
 * Server-side CSV Research Adapter (Next.js App Router).
 * Reads small evaluation/summary CSVs directly and stream-paginates large CSVs
 * from d:\big data project\csv files without ever loading millions of rows into memory.
 */

const CSV_DIR = path.resolve(process.cwd(), '..', '..', 'csv files')

export const dynamic = 'force-dynamic'

interface CsvMeta {
  filename: string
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
    totalRows: 500_000,
    sizeLabel: '16.5 MB',
    description: 'Exported Top-10 ALS product recommendations across 50,000 sampled users',
    category: 'paginated',
    currencyNote: 'Recommendation score (implicit)',
  },
  'customer_analytics.csv': {
    filename: 'customer_analytics.csv',
    totalRows: 999_949,
    sizeLabel: '70.2 MB',
    description: 'Per-customer RFM spending and purchase spans across 999,949 customers',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'customer_cluster_assignments.csv': {
    filename: 'customer_cluster_assignments.csv',
    totalRows: 375_606,
    sizeLabel: '152.0 MB',
    description: 'Exported customer cluster assignments with raw/scaled feature vectors (375,606 rows)',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'high_value_customer_predictions.csv': {
    filename: 'high_value_customer_predictions.csv',
    totalRows: 999_949,
    sizeLabel: '95.2 MB',
    description: 'Per-customer high-value classification predictions & probabilities',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'product_performance.csv': {
    filename: 'product_performance.csv',
    totalRows: 249_995,
    sizeLabel: '17.0 MB',
    description: 'Product-level sales, units sold, average price, and customer reach',
    category: 'paginated',
    currencyNote: 'No currency specified in source CSV',
  },
  'daily_product_demand.csv': {
    filename: 'daily_product_demand.csv',
    totalRows: 9_471_164,
    sizeLabel: '398.7 MB',
    description: 'Daily product-level demand time-series (9,471,164 rows)',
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

async function readPaginatedCsv(
  filepath: string,
  page: number,
  pageSize: number,
  search: string
) {
  const startIdx = (page - 1) * pageSize
  const endIdx = startIdx + pageSize
  const searchLower = search.trim().toLowerCase()
  const maxLinesToScan = searchLower ? 50_000 : endIdx + 1

  return new Promise<{
    headers: string[]
    rows: Record<string, string>[]
    scannedLimitReached: boolean
  }>((resolve, reject) => {
    const stream = fs.createReadStream(filepath, { encoding: 'utf-8' })
    const rl = readline.createInterface({ input: stream, crlfDelay: Infinity })

    let headers: string[] = []
    const matchedRows: Record<string, string>[] = []
    let lineNum = 0
    let matchedCount = 0
    let scannedLimitReached = false

    rl.on('line', (line) => {
      if (!line.trim()) return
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
              // Omit giant vector string columns from raw preview if overly long
              const v = vals[i] ?? ''
              obj[h] = v.length > 90 ? v.slice(0, 87) + '...' : v
            })
            matchedRows.push(obj)
          }
          matchedCount++
        }
        if (matchedRows.length >= pageSize || lineNum > maxLinesToScan) {
          if (lineNum > maxLinesToScan) scannedLimitReached = true
          rl.close()
          stream.destroy()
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
          rl.close()
          stream.destroy()
        }
      }
    })

    rl.on('close', () => resolve({ headers, rows: matchedRows, scannedLimitReached }))
    rl.on('error', (err) => reject(err))
  })
}

export async function GET(req: NextRequest) {
  try {
    const { searchParams } = new URL(req.url)
    const mode = searchParams.get('mode') || 'summaries'

    if (!fs.existsSync(CSV_DIR)) {
      return NextResponse.json(
        { available: false, error: 'CSV directory not found on server', catalog: CSV_CATALOG },
        { status: 200 }
      )
    }

    if (mode === 'summaries') {
      const summaryFiles = Object.values(CSV_CATALOG).filter((c) => c.category === 'summary')
      const summaries: Record<string, unknown> = {}
      for (const meta of summaryFiles) {
        const fp = path.join(CSV_DIR, meta.filename)
        if (fs.existsSync(fp)) {
          summaries[meta.filename] = await readSmallCsv(fp)
        }
      }
      return NextResponse.json({
        available: true,
        csvDirName: 'csv files',
        catalog: CSV_CATALOG,
        summaries,
      })
    }

    if (mode === 'slice') {
      const file = searchParams.get('file') || 'als_customer_recommendations.csv'
      const meta = CSV_CATALOG[file]
      if (!meta) {
        return NextResponse.json({ error: 'Unknown CSV file requested' }, { status: 400 })
      }
      const fp = path.join(CSV_DIR, meta.filename)
      if (!fs.existsSync(fp)) {
        return NextResponse.json({ error: 'CSV file missing on disk' }, { status: 404 })
      }
      const page = Math.max(1, Math.min(10_000, Number(searchParams.get('page') || 1)))
      const pageSize = Math.max(5, Math.min(25, Number(searchParams.get('pageSize') || 15)))
      const search = searchParams.get('search') || ''

      const result = await readPaginatedCsv(fp, page, pageSize, search)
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

    return NextResponse.json({ error: 'Invalid mode' }, { status: 400 })
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : 'Failed to inspect CSV files'
    return NextResponse.json({ available: false, error: message }, { status: 500 })
  }
}

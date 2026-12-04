/**
 * Download rows as a CSV file (opens in Excel).
 *   downloadCsv('attendance-2026-12-07.csv', ['Employee', 'Status'], [['Rohan', 'Present']])
 */
export function downloadCsv(filename, header, rows) {
  const cell = (value) => {
    const text = value == null ? '' : String(value)
    // Quote cells with commas/quotes/new lines; neutralise spreadsheet formulas (=, +, -, @)
    const safe = /^[=+\-@]/.test(text) ? `'${text}` : text
    return /[",\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe
  }
  const csv = [header, ...rows].map((row) => row.map(cell).join(',')).join('\r\n')
  // The BOM makes Excel read names with accents correctly
  const blob = new Blob(['﻿', csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

/**
 * Save a Blob (file data held in memory) to the user's Downloads folder.
 *   saveFile(blob, 'attendance_all_2026-12.xlsx')
 *
 * How it works: createObjectURL gives the Blob a temporary URL, a hidden link
 * with the "download" attribute is clicked, then the URL is freed.
 */
export function saveFile(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  // Give the browser a moment to start the download before freeing the memory
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

/**
 * Read the file name from a response header like:
 *   Content-Disposition: attachment; filename="attendance_all_2026-12.xlsx"
 * Returns `fallback` if the header is missing.
 */
export function filenameFromHeader(header, fallback) {
  const match = /filename="?([^";]+)"?/i.exec(header || '')
  return match ? match[1] : fallback
}

import { useState } from 'react'
import { parseApiError } from '../utils/errors'

/**
 * Loading flag + success / error message around a download.
 *   const excel = useExcelDownload()
 *   excel.run(() => exportEmployeeMonthExcel(id, '2026-12'))
 * The download function must return the saved file name.
 */
export default function useExcelDownload() {
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')

  const clear = () => {
    setNotice('')
    setError('')
  }

  const run = async (download) => {
    setBusy(true)
    clear()
    try {
      const filename = await download()
      setNotice(`Downloaded ${filename}. Check your Downloads folder.`)
    } catch (err) {
      setError(parseApiError(err, 'Could not create the Excel file. Please try again.').message)
    } finally {
      setBusy(false)
    }
  }

  return { busy, notice, error, run, clear }
}

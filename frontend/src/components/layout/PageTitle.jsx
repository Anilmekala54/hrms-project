import { createContext, useContext, useEffect, useState } from 'react'
import { COMPANY_NAME } from '../../utils/constants'

const PageTitleContext = createContext({ crumbs: [], setCrumbs: () => {} })

export function PageTitleProvider({ children }) {
  const [crumbs, setCrumbs] = useState([])
  return <PageTitleContext.Provider value={{ crumbs, setCrumbs }}>{children}</PageTitleContext.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export function usePageCrumbs() {
  return useContext(PageTitleContext).crumbs
}

/**
 * Call at the top of a page to set the header text and browser tab title.
 *   usePageTitle('Employees')
 *   usePageTitle([{ label: 'Employees', to: '/employees' }, { label: 'Add employee' }])
 */
// eslint-disable-next-line react-refresh/only-export-components
export function usePageTitle(title) {
  const { setCrumbs } = useContext(PageTitleContext)
  const key = JSON.stringify(title)

  useEffect(() => {
    const crumbs = typeof title === 'string' ? [{ label: title }] : title
    setCrumbs(crumbs)
    document.title = `${crumbs[crumbs.length - 1]?.label ?? 'HRMS'} · ${COMPANY_NAME}`
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, setCrumbs])
}

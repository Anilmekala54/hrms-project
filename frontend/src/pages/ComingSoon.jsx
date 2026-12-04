import { Hourglass } from 'lucide-react'
import EmptyState from '../components/common/EmptyState'
import PageHeader from '../components/common/PageHeader'
import Panel from '../components/common/Panel'
import { usePageTitle } from '../components/layout/PageTitle'

/** Placeholder for modules planned after version 1 (no fake data). */
export default function ComingSoon({ title }) {
  usePageTitle(title)
  return (
    <>
      <PageHeader title={title} />
      <Panel>
        <EmptyState icon={Hourglass} title={`${title} is coming in a later version`}>
          This module is planned but not built yet. Employee management, departments and dashboards are ready to use now.
        </EmptyState>
      </Panel>
    </>
  )
}

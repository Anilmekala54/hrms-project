import { CircleAlert, CircleCheck, Info } from 'lucide-react'

const TONES = {
  error: { box: 'border-error/25 bg-error-tint text-error', Icon: CircleAlert },
  success: { box: 'border-success/25 bg-success-tint text-success', Icon: CircleCheck },
  info: { box: 'border-info/25 bg-info-tint text-info', Icon: Info },
}

export default function Alert({ tone = 'error', title, children, className = '' }) {
  const { box, Icon } = TONES[tone]
  return (
    <div role={tone === 'error' ? 'alert' : 'status'} className={`flex gap-3 rounded-panel border px-4 py-3 ${box} ${className}`}>
      <Icon size={18} className="mt-px shrink-0" aria-hidden="true" />
      <div className="text-[13px]">
        {title && <p className="font-semibold">{title}</p>}
        {children && <div className={title ? 'mt-0.5' : ''}>{children}</div>}
      </div>
    </div>
  )
}

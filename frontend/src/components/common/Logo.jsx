import { useState } from 'react'
import { COMPANY_LOGO, COMPANY_NAME } from '../../utils/constants'

const SIZES = {
  md: { img: 'h-12 max-w-52', badge: 'size-7 text-[13px]', text: 'text-[15px]' }, // sidebar (56px bar)
  lg: { img: 'h-20 max-w-64', badge: 'size-8 text-sm', text: 'text-base' },       // sign-in page
}

/**
 * Company logo. The logo image already contains the company name, so the name
 * is not repeated next to it. If the image fails to load, a letter badge and the
 * name are shown instead.
 */
export default function Logo({ size = 'md' }) {
  const [imageFailed, setImageFailed] = useState(false)
  const s = SIZES[size]

  if (COMPANY_LOGO && !imageFailed) {
    return (
      <img
        src={COMPANY_LOGO}
        alt={COMPANY_NAME}
        className={`w-auto shrink-0 object-contain ${s.img}`}
        onError={() => setImageFailed(true)}
      />
    )
  }

  return (
    <span className="flex min-w-0 items-center gap-2.5">
      <span
        className={`flex shrink-0 items-center justify-center rounded-control bg-primary font-semibold text-white ${s.badge}`}
        aria-hidden="true"
      >
        {COMPANY_NAME.charAt(0).toUpperCase()}
      </span>
      <span className={`truncate font-semibold ${s.text}`}>{COMPANY_NAME}</span>
    </span>
  )
}

// Must match the backend enums in backend/app/models/enums.py
// Trimmed copy of dotsoft-logo.png (transparent border removed so it can be shown larger)
import companyLogo from '../assets/dotsoft-logo-trimmed.png'

// Shown in the sidebar, sign-in page and browser tab.
// Can be overridden at build time with VITE_COMPANY_NAME.
export const COMPANY_NAME = import.meta.env.VITE_COMPANY_NAME || 'dotsoftsolutions'

// Company logo. Imported so Vite bundles it with
// a cache-safe file name. If it ever fails to load, a letter badge + name is shown.
export const COMPANY_LOGO = import.meta.env.VITE_COMPANY_LOGO || companyLogo

export const ROLES = {
  ADMIN: 'admin',
  HR: 'hr',
  EMPLOYEE: 'employee',
}
export const STAFF_ROLES = [ROLES.ADMIN, ROLES.HR]

export const ROLE_LABELS = { admin: 'Admin', hr: 'HR', employee: 'Employee' }

export const EMPLOYMENT_STATUS = [
  { value: 'probation', label: 'Probation', tone: 'warning' },
  { value: 'active', label: 'Active', tone: 'success' },
  { value: 'notice', label: 'Notice', tone: 'error' },
  { value: 'inactive', label: 'Inactive', tone: 'neutral' },
]

export const EMPLOYMENT_TYPES = [
  { value: 'full_time', label: 'Full-time' },
  { value: 'part_time', label: 'Part-time' },
  { value: 'contract', label: 'Contract' },
  { value: 'intern', label: 'Intern' },
]

export const GENDERS = [
  { value: 'male', label: 'Male' },
  { value: 'female', label: 'Female' },
  { value: 'other', label: 'Other' },
  { value: 'prefer_not_to_say', label: 'Prefer not to say' },
]

const toMap = (list) => Object.fromEntries(list.map((item) => [item.value, item]))
export const STATUS_BY_VALUE = toMap(EMPLOYMENT_STATUS)
export const TYPE_BY_VALUE = toMap(EMPLOYMENT_TYPES)
export const GENDER_BY_VALUE = toMap(GENDERS)

export const HOLIDAY_TYPES = [
  { value: 'public', label: 'Public', tone: 'neutral', hint: 'Office closed. Not counted as leave; nobody is marked absent.' },
  { value: 'optional', label: 'Optional', tone: 'warning', hint: 'A normal working day. Employees who want it off apply for leave.' },
]

export const isStaff = (user) => STAFF_ROLES.includes(user?.role)

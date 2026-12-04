/*
  Browser-side checks that mirror backend/app/schemas/employee.py.
  They give instant feedback; the backend still checks everything again.
*/

/** Starting values for the Add employee form. */
export const EMPTY_EMPLOYEE = {
  first_name: '', last_name: '', email: '', phone: '', date_of_birth: '', gender: '', address: '',
  employee_code: '', department_id: '', designation_id: '', manager_id: '', joining_date: '',
  employment_status: 'probation', employment_type: 'full_time', role: 'employee',
  login_email: '', temporary_password: '',
}

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
const EMPLOYEE_CODE = /^EMP-\d{4,6}$/i
const PHONE = /^\+?[0-9 ()-]+$/
const NAME = /^[\p{L} .'-]+$/u
const MIN_AGE = 14

export const FIELD_LABELS = {
  first_name: 'First name',
  last_name: 'Last name',
  email: 'Work email',
  phone: 'Phone',
  date_of_birth: 'Date of birth',
  gender: 'Gender',
  address: 'Address',
  employee_code: 'Employee ID',
  department_id: 'Department',
  designation_id: 'Designation',
  manager_id: 'Reporting manager',
  joining_date: 'Joining date',
  employment_status: 'Employment status',
  employment_type: 'Employment type',
  role: 'Role',
  login_email: 'Login email',
  temporary_password: 'Temporary password',
}

const parseDate = (iso) => {
  const [y, m, d] = iso.split('-').map(Number)
  return new Date(y, m - 1, d)
}
const addYears = (date, years) => new Date(date.getFullYear() + years, date.getMonth(), date.getDate())

/** Returns { fieldName: message } — empty object when valid. */
export function validateEmployee(values, { isCreate }) {
  const errors = {}
  const text = (key) => (values[key] ?? '').trim()

  for (const key of ['first_name', 'last_name']) {
    if (!text(key)) errors[key] = `Enter a ${FIELD_LABELS[key].toLowerCase()}.`
    else if (!NAME.test(text(key))) errors[key] = 'Use letters, spaces, apostrophes, dots or hyphens only.'
  }

  if (!text('email')) errors.email = 'Enter a work email.'
  else if (!EMAIL.test(text('email'))) errors.email = 'Enter a valid email, like name@company.com.'

  const phoneError = checkPhone(values.phone)
  if (phoneError) errors.phone = phoneError

  const today = new Date()
  today.setHours(0, 0, 0, 0)
  if (values.date_of_birth) {
    const dob = parseDate(values.date_of_birth)
    if (dob > addYears(today, -MIN_AGE)) errors.date_of_birth = `Employee must be at least ${MIN_AGE} years old.`
    else if (dob < addYears(today, -100)) errors.date_of_birth = 'Enter a valid date of birth.'
  }

  if (!text('employee_code')) errors.employee_code = 'Enter an employee ID.'
  else if (!EMPLOYEE_CODE.test(text('employee_code'))) errors.employee_code = 'Use the format EMP-0000.'

  if (!values.department_id) errors.department_id = 'Choose a department.'
  if (!values.designation_id) errors.designation_id = 'Choose a designation.'

  if (!values.joining_date) {
    errors.joining_date = 'Choose a joining date.'
  } else {
    const joined = parseDate(values.joining_date)
    if (joined > addYears(today, 1)) errors.joining_date = 'Joining date cannot be more than a year in the future.'
    else if (joined < new Date(1950, 0, 1)) errors.joining_date = 'Enter a valid joining date.'
    else if (values.date_of_birth && !errors.date_of_birth && joined < addYears(parseDate(values.date_of_birth), MIN_AGE)) {
      errors.joining_date = `Joining date must be after the employee turned ${MIN_AGE}.`
    }
  }

  if (isCreate) {
    if (text('login_email') && !EMAIL.test(text('login_email'))) {
      errors.login_email = 'Enter a valid email, like name@company.com.'
    }
    const passwordError = checkPassword(values.temporary_password)
    if (passwordError) errors.temporary_password = passwordError
  }

  return errors
}

/** Same rules as the backend (app/schemas/common.py). Returns an error message or ''. */
export function checkPassword(password = '') {
  if (password.length < 8) return 'Use at least 8 characters.'
  if (new TextEncoder().encode(password).length > 72) return 'Password is too long.'
  if (!/\p{L}/u.test(password) || !/\d/.test(password)) return 'Include at least one letter and one number.'
  return ''
}

/** Phone rule shared by the employee form and My Profile. Returns an error message or ''. */
export function checkPhone(phone = '') {
  const value = phone.trim()
  if (!value) return ''
  const digits = value.replace(/\D/g, '').length
  return PHONE.test(value) && digits >= 7 && digits <= 15 ? '' : 'Enter a valid phone number, like +91 98765 43210.'
}

/** Form values (all strings) -> API payload (numbers / nulls where needed). */
export function toEmployeePayload(values, { isCreate }) {
  const optional = (value) => (value?.trim() ? value.trim() : null)
  const payload = {
    first_name: values.first_name.trim(),
    last_name: values.last_name.trim(),
    email: values.email.trim(),
    phone: optional(values.phone),
    date_of_birth: values.date_of_birth || null,
    gender: values.gender || null,
    address: optional(values.address),
    employee_code: values.employee_code.trim().toUpperCase(),
    department_id: Number(values.department_id),
    designation_id: Number(values.designation_id),
    manager_id: values.manager_id ? Number(values.manager_id) : null,
    joining_date: values.joining_date,
    employment_status: values.employment_status,
    employment_type: values.employment_type,
    role: values.role,
  }
  if (isCreate) {
    payload.login_email = optional(values.login_email)
    payload.temporary_password = values.temporary_password
  }
  return payload
}

/** API employee -> form values, for editing. */
export function toFormValues(employee) {
  return {
    first_name: employee.first_name,
    last_name: employee.last_name,
    email: employee.email,
    phone: employee.phone ?? '',
    date_of_birth: employee.date_of_birth ?? '',
    gender: employee.gender ?? '',
    address: employee.address ?? '',
    employee_code: employee.employee_code,
    department_id: String(employee.department.id),
    designation_id: String(employee.designation_id),
    manager_id: employee.manager ? String(employee.manager.id) : '',
    joining_date: employee.joining_date,
    employment_status: employee.employment_status,
    employment_type: employee.employment_type,
    role: employee.account.role,
  }
}

/** A random 12-character password with letters and numbers. */
export function generatePassword() {
  const letters = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz'
  const digits = '23456789'
  const all = letters + digits
  const random = (max) => crypto.getRandomValues(new Uint32Array(1))[0] % max
  const chars = [letters[random(letters.length)], digits[random(digits.length)]]
  while (chars.length < 12) chars.push(all[random(all.length)])
  for (let i = chars.length - 1; i > 0; i--) {
    const j = random(i + 1)
    ;[chars[i], chars[j]] = [chars[j], chars[i]]
  }
  return chars.join('')
}

import api from './api'

export async function login(email, password) {
  const { data } = await api.post('/auth/login', { email, password })
  return data // { access_token, token_type, expires_in, user }
}

/** Returns a fresh token: the old one stops working after a password change. */
export async function changePassword(currentPassword, newPassword, confirmPassword) {
  const { data } = await api.post('/auth/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
    ...(confirmPassword !== undefined && { confirm_new_password: confirmPassword }),
  })
  return data
}

export async function getCurrentUser() {
  const { data } = await api.get('/auth/me')
  return data
}

/* ---- Account recovery (no sign-in needed) ---- */

/** Always answers the same generic message, whether or not the account exists. */
export async function forgotPassword(email) {
  const { data } = await api.post('/auth/forgot-password', { email })
  return data // { message }
}

export async function resetPassword(token, newPassword, confirmPassword) {
  const { data } = await api.post('/auth/reset-password', {
    token,
    new_password: newPassword,
    confirm_new_password: confirmPassword,
  })
  return data // { message }
}

/* ---- Change sign-in email (Admin) ---- */

/** Sends a confirmation link to the new address. Nothing changes until it is opened. */
export async function requestEmailChange(newEmail, currentPassword) {
  const { data } = await api.post('/auth/change-email/request', {
    new_email: newEmail,
    current_password: currentPassword,
  })
  return data // { message, new_email, expires_in_minutes }
}

export async function confirmEmailChange(token) {
  const { data } = await api.post('/auth/change-email/verify', { token })
  return data // { message, email }
}

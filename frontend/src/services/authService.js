import api from './api'

export async function login(email, password) {
  const { data } = await api.post('/auth/login', { email, password })
  return data // { access_token, token_type, expires_in, user }
}

/** Returns a fresh token: the old one stops working after a password change. */
export async function changePassword(currentPassword, newPassword) {
  const { data } = await api.post('/auth/change-password', {
    current_password: currentPassword,
    new_password: newPassword,
  })
  return data // { access_token, token_type, expires_in, user }
}

export async function getCurrentUser() {
  const { data } = await api.get('/auth/me')
  return data
}

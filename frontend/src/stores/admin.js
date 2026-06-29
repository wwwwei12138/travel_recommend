import { defineStore } from 'pinia'

export const useAdminStore = defineStore('admin', {
  state: () => ({
    token: localStorage.getItem('admin_token') || '',
    userInfo: JSON.parse(localStorage.getItem('admin_user') || 'null'),
    isLoggedIn: !!localStorage.getItem('admin_token'),
  }),
  actions: {
    login(userData, token) {
      this.token = token; this.userInfo = userData; this.isLoggedIn = true
      localStorage.setItem('admin_token', token)
      localStorage.setItem('admin_user', JSON.stringify(userData))
    },
    logout() {
      this.token = ''; this.userInfo = null; this.isLoggedIn = false
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_user')
    }
  }
})

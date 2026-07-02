import { defineStore } from 'pinia'
import { authApi } from '@/api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('auth_token') || null,
    user: null,
    isAuthenticated: false,
    role: localStorage.getItem('auth_role') || null   // 'user' | 'admin'
  }),

  getters: {
    username: (state) => state.user?.username || '',
    nickname: (state) => state.user?.nickname || '',
    isAdmin: (state) => state.role === 'admin'
  },

  actions: {
    async login(username, password) {
      try {
        const response = await authApi.login({ username, password })
        if (response.success) {
          this.token = response.access_token
          this.user = response.user
          this.role = response.user?.role || 'user'
          this.isAuthenticated = true
          localStorage.setItem('auth_token', this.token)
          localStorage.setItem('auth_role', this.role)
          return { success: true, role: this.role }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return {
          success: false,
          error: error?.response?.data?.error || error.message || '登录失败'
        }
      }
    },

    async adminLogin(username, password) {
      try {
        const response = await authApi.adminLogin({ username, password })
        if (response.success) {
          // 管理员 token 独立存储
          this.token = response.access_token
          this.user = response.user
          this.role = 'admin'
          this.isAuthenticated = true
          localStorage.setItem('auth_token', this.token)
          localStorage.setItem('auth_role', 'admin')
          return { success: true, role: 'admin' }
        }
        return { success: false, error: response.error }
      } catch (error) {
        return {
          success: false,
          error: error?.response?.data?.error || error.message || '登录失败'
        }
      }
    },

    async logout() {
      const currentToken = this.token || localStorage.getItem('auth_token')
      if (currentToken) {
        try { await authApi.logout() } catch { /* ignore */ }
      }
      this.token = null
      this.user = null
      this.role = null
      this.isAuthenticated = false
      localStorage.removeItem('auth_token')
      localStorage.removeItem('auth_role')
    },

    setUser(userData) {
      this.user = userData
      if (userData?.role) {
        this.role = userData.role
        localStorage.setItem('auth_role', this.role)
      }
    },

    async checkAuth() {
      if (!this.token) {
        this.isAuthenticated = false
        return Promise.reject(new Error('未登录'))
      }
      try {
        const response = await authApi.getProfile()
        if (response.success) {
          this.user = response.user
          this.role = response.user?.role || 'user'
          this.isAuthenticated = true
          localStorage.setItem('auth_role', this.role)
          return true
        }
        this.logout()
        return Promise.reject(new Error('认证失败'))
      } catch (error) {
        this.logout()
        return Promise.reject(error)
      }
    }
  }
})

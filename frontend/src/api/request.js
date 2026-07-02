import axios from 'axios'
import { ElMessage } from 'element-plus'

let authExpiredMessageVisible = false
let authRedirectInProgress = false

const isLogoutRequest = (config) => {
  const url = config?.url || ''
  return url === '/auth/logout' || url.endsWith('/auth/logout')
}

const isAuthEntryRequest = (config) => {
  const url = config?.url || ''
  return [
    '/auth/login',
    '/auth/admin/login',
  ].some(path => url === path || url.endsWith(path))
}

const notifyAuthExpiredOnce = () => {
  if (authExpiredMessageVisible) return
  authExpiredMessageVisible = true
  ElMessage.error('登录已过期，请重新登录')
  window.setTimeout(() => {
    authExpiredMessageVisible = false
  }, 1500)
}

const redirectToLoginOnce = () => {
  if (authRedirectInProgress) return
  authRedirectInProgress = true

  const isAdmin = window.location.pathname.startsWith('/admin')
  const target = isAdmin ? '/admin/login' : '/login'

  import('@/router')
    .then(m => m.default?.replace?.(target) || m.default?.push?.(target))
    .catch(() => { window.location.href = target })
    .finally(() => {
      window.setTimeout(() => {
        authRedirectInProgress = false
      }, 300)
    })
}

// 创建axios实例
const request = axios.create({
  baseURL: '/api',
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
request.interceptors.request.use(
  config => {
    // 添加Token
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
request.interceptors.response.use(
  response => {
    if (response.config?.responseType === 'blob') {
      return response
    }
    // 直接返回data字段
    return response.data
  },
  error => {
    const { response } = error
    
    if (response) {
      switch (response.status) {
        case 401:
          if (isLogoutRequest(error.config)) {
            return Promise.reject(error)
          }
          if (isAuthEntryRequest(error.config)) {
            return Promise.reject(error)
          }
          // Token过期或无效 — 根据当前路径区分跳转
          localStorage.removeItem('auth_token')
          localStorage.removeItem('auth_role')
          notifyAuthExpiredOnce()
          redirectToLoginOnce()
          break
        case 403:
          ElMessage.error(response.data?.error || '没有权限访问')
          break
        case 404:
          ElMessage.error('请求的资源不存在')
          break
        case 500:
          ElMessage.error('服务器错误，请稍后重试')
          break
        default:
          ElMessage.error(response.data?.error || '请求失败')
      }
    } else {
      ElMessage.error('网络错误，请检查网络连接')
    }
    
    return Promise.reject(error)
  }
)

export default request

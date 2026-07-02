import request from './request'

/**
 * 认证 API
 * 包含：注册 / 登录 / 个人信息 / 密码 / 登出
 */
export const authApi = {
  /** 用户注册 */
  register(data) {
    return request.post('/auth/register', data)
  },

  /** 用户登录 */
  login(data) {
    return request.post('/auth/login', data)
  },

  /** 管理员登录 */
  adminLogin(data) {
    return request.post('/auth/admin/login', data)
  },

  /** 获取当前用户信息 */
  getProfile() {
    return request.get('/auth/profile')
  },

  /** 更新个人信息 */
  updateProfile(data) {
    return request.put('/auth/profile', data)
  },

  /** 修改密码 */
  changePassword(data) {
    return request.post('/auth/change-password', data)
  },

  /** 提交密码重置申请 */
  requestPasswordReset(data) {
    return request.post('/auth/password-reset-request', data)
  },

  /** 登出 */
  logout() {
    return request.post('/auth/logout')
  },
}

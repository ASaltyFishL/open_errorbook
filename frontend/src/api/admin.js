import request from './request'

/**
 * 管理员 API
 * 包含：系统统计 / 用户管理 / 用户详情
 */
export const adminApi = {
  /* ---------- 系统概览 ---------- */

  /** 系统统计 */
  getSystemStats() {
    return request.get('/admin/system-stats')
  },

  /* ---------- 用户 CRUD ---------- */

  /** 用户列表 */
  listUsers(params) {
    return request.get('/admin/users', { params })
  },

  /** 创建用户 */
  createUser(data) {
    return request.post('/admin/users', data)
  },

  /** 更新用户 */
  updateUser(id, data) {
    return request.put(`/admin/users/${id}`, data)
  },

  /** 删除用户 */
  deleteUser(id) {
    return request.delete(`/admin/users/${id}`)
  },

  /** 修改角色 */
  setUserRole(id, role) {
    return request.patch(`/admin/users/${id}/role`, { role })
  },

  /** 启用/禁用账号 */
  setUserStatus(id, isActive) {
    return request.patch(`/admin/users/${id}/status`, { is_active: isActive })
  },

  /* ---------- 密码重置审批 ---------- */

  /** 查看密码重置申请 */
  listPasswordResetRequests(params) {
    return request.get('/admin/password-reset-requests', { params })
  },

  /** 审批密码重置申请 */
  reviewPasswordResetRequest(id, data) {
    return request.post(`/admin/password-reset-requests/${id}/review`, data)
  },

  /* ---------- 用户详情 ---------- */

  /** 用户详情 + 统计 */
  getUserDetails(id) {
    return request.get(`/admin/users/${id}/details`)
  },

  /** 用户错题列表 */
  getUserMistakes(id, params) {
    return request.get(`/admin/users/${id}/mistakes`, { params })
  },

  /** 用户错题详情 */
  getUserMistakeDetail(userId, mistakeId) {
    return request.get(`/admin/users/${userId}/mistakes/${mistakeId}`)
  },

  /** 创建用户错题 */
  createUserMistake(userId, data) {
    return request.post(`/admin/users/${userId}/mistakes`, data)
  },

  /** 更新用户错题 */
  updateUserMistake(userId, mistakeId, data) {
    return request.put(`/admin/users/${userId}/mistakes/${mistakeId}`, data)
  },

  /** 删除用户错题 */
  deleteUserMistake(userId, mistakeId) {
    return request.delete(`/admin/users/${userId}/mistakes/${mistakeId}`)
  },

  /** 用户标签列表 */
  getUserTags(userId, params) {
    return request.get(`/admin/users/${userId}/tags`, { params })
  },

  /** 用户标签树 */
  getUserTagTree(userId, params) {
    return request.get(`/admin/users/${userId}/tags/tree`, { params })
  },

  /** 用户可选父标签 */
  getUserParentTags(userId, params) {
    return request.get(`/admin/users/${userId}/tags/parents`, { params })
  },

  /** 创建用户标签 */
  createUserTag(userId, data) {
    return request.post(`/admin/users/${userId}/tags`, data)
  },

  /** 更新用户标签 */
  updateUserTag(userId, tagId, data) {
    return request.put(`/admin/users/${userId}/tags/${tagId}`, data)
  },

  /** 删除用户标签 */
  deleteUserTag(userId, tagId) {
    return request.delete(`/admin/users/${userId}/tags/${tagId}`)
  },

  /** 用户 API 配置 */
  getUserApiConfigs(id) {
    return request.get(`/admin/users/${id}/api-configs`)
  },

  createUserApiConfig(userId, data) {
    return request.post(`/admin/users/${userId}/api-configs`, data)
  },

  updateUserApiConfig(userId, configId, data) {
    return request.put(`/admin/users/${userId}/api-configs/${configId}`, data)
  },

  deleteUserApiConfig(userId, configId) {
    return request.delete(`/admin/users/${userId}/api-configs/${configId}`)
  },

  activateUserApiConfig(userId, configId) {
    return request.post(`/admin/users/${userId}/api-configs/${configId}/activate`)
  },

  deactivateUserApiConfig(userId, configId) {
    return request.post(`/admin/users/${userId}/api-configs/${configId}/deactivate`)
  },

  toggleUserApiService(userId, providerType, enabled) {
    return request.post(`/admin/users/${userId}/api-configs/toggle-service`, {
      provider_type: providerType,
      enabled,
    })
  },

  getApiProviderFields() {
    return request.get('/admin/settings/api/provider-fields')
  },

  getAllUserApiConfigs(params) {
    return request.get('/admin/settings/api-configs', { params })
  },

  /** 用户学习记录 */
  getUserLearning(id, params) {
    return request.get(`/admin/users/${id}/learning`, { params })
  },

  /** 全局错题统计列表 */
  getMistakeOverview(params) {
    return request.get('/admin/mistakes', { params })
  },

  getMistakeDetail(id) {
    return request.get(`/admin/mistakes/${id}`)
  },

  updateMistake(id, data) {
    return request.put(`/admin/mistakes/${id}`, data)
  },

  archiveMistake(id) {
    return request.put(`/admin/mistakes/${id}`, { is_archived: true })
  },

  unarchiveMistake(id) {
    return request.put(`/admin/mistakes/${id}`, { is_archived: false })
  },

  deleteMistake(id) {
    return request.delete(`/admin/mistakes/${id}`)
  },

  /** 全局标签统计列表 */
  getTagOverview(params) {
    return request.get('/admin/tags', { params })
  },

  getTagParents(params) {
    return request.get('/admin/tags/parents', { params })
  },

  createTag(data) {
    return request.post('/admin/tags', data)
  },

  updateTag(id, data) {
    return request.put(`/admin/tags/${id}`, data)
  },

  deleteTag(id) {
    return request.delete(`/admin/tags/${id}`)
  },

  /** 系统设置总览 */
  getSystemSettings() {
    return request.get('/admin/settings/overview')
  },

  getSystemWeightSettings() {
    return request.get('/admin/settings/recommendation/weights')
  },

  saveSystemWeightSettings(weights) {
    return request.post('/admin/settings/recommendation/weights', { weights })
  },

  getSystemConfigs() {
    return request.get('/admin/settings/configs')
  },

  saveSystemConfig(data) {
    return request.post('/admin/settings/configs', data)
  },

  deleteSystemConfig(key) {
    return request.delete(`/admin/settings/configs/${encodeURIComponent(key)}`)
  },
}

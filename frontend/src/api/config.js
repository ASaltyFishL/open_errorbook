import request from './request'

/**
 * 系统配置 API
 * 包含：推荐权重 / API 密钥管理
 */
export const configApi = {
  /* ---------- 推荐算法权重 ---------- */

  /** 获取推荐算法权重 */
  getWeights() {
    return request.get('/configs/recommendation/weights')
  },

  /** 设置推荐算法权重 */
  setWeights(weights) {
    return request.post('/configs/recommendation/weights', { weights })
  },

  /* ---------- API 密钥配置 ---------- */

  /** 获取用户所有 API 配置 + 提供商字段定义 */
  getApiConfigs() {
    return request.get('/configs/api')
  },

  /** 创建 API 配置 */
  createApiConfig(data) {
    return request.post('/configs/api', data)
  },

  /** 更新 API 配置 */
  updateApiConfig(id, data) {
    return request.put(`/configs/api/${id}`, data)
  },

  /** 删除 API 配置 */
  deleteApiConfig(id) {
    return request.delete(`/configs/api/${id}`)
  },

  /** 激活 API 配置 */
  activateApiConfig(id) {
    return request.post(`/configs/api/${id}/activate`)
  },

  /** 停用 API 配置 */
  deactivateApiConfig(id) {
    return request.post(`/configs/api/${id}/deactivate`)
  },

  /** 开启/关闭某类服务 */
  toggleServiceType(providerType, enabled) {
    return request.post('/configs/api/toggle-service', { provider_type: providerType, enabled })
  },
}

import request from './request'

/**
 * 标签 API
 * 包含：标签 CRUD / 标签树 / 导入
 */
export const tagApi = {
  /** 获取标签列表 */
  getTags(params = {}) {
    return request.get('/tags', { params })
  },

  /** 获取标签树（层级结构） */
  getTagTree(params = {}) {
    return request.get('/tags/tree', { params })
  },

  /** 获取可作为父级的标签 */
  getParentTags(params = {}) {
    return request.get('/tags/parents', { params })
  },

  /** 创建标签 */
  createTag(data) {
    return request.post('/tags', data)
  },

  /** 更新标签 */
  updateTag(id, data) {
    return request.put(`/tags/${id}`, data)
  },

  /** 删除标签 */
  deleteTag(id) {
    return request.delete(`/tags/${id}`)
  },

  /** 批量导入标签 */
  importTags(tags) {
    return request.post('/tags/import', { tags })
  },

  /** 导出标签 */
  exportTags(params = {}) {
    return request.get('/tags/export', { params })
  },

  /** 获取单个标签详情 */
  getTag(id) {
    return request.get(`/tags/${id}`)
  },

  /** 获取标签统计 */
  getTagStatistics() {
    return request.get('/tags/statistics')
  },
}

/**
 * 知识图谱 API
 * 包含：图谱数据 / 统计信息
 */
export const graphApi = {
  /** 获取知识图谱数据 */
  getData() {
    return request.get('/knowledge-graph')
  },

  /** 获取知识图谱统计 */
  getStats() {
    return request.get('/knowledge-graph/stats')
  },
}

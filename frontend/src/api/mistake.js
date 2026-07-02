import request from './request'

/**
 * 错题 API
 * 包含：CRUD / 搜索 / 统计 / 分析 / 导出
 */
export const mistakeApi = {
  /** 获取错题列表 */
  getMistakes(params = {}) {
    return request.get('/mistakes', { params })
  },

  /** 获取错题详情 */
  getMistake(id) {
    return request.get(`/mistakes/${id}`)
  },

  /** 创建错题 */
  createMistake(data) {
    return request.post('/mistakes', data)
  },

  /** 更新错题 */
  updateMistake(id, data) {
    return request.put(`/mistakes/${id}`, data)
  },

  /** 删除错题 */
  deleteMistake(id) {
    return request.delete(`/mistakes/${id}`)
  },

  /** 搜索错题 */
  searchMistakes(keyword, params = {}) {
    return request.get('/mistakes/search', {
      params: { keyword, ...params }
    })
  },

  /** 获取仪表盘统计 */
  getDashboardStatistics() {
    return request.get('/mistakes/statistics')
  },

  /** 获取数据分析统计 */
  getAnalysisStatistics(params = {}) {
    return request.get('/mistakes/analysis', { params })
  },

  /** 导出错题 */
  exportMistakes(params = {}) {
    return request.get('/mistakes/export', {
      params,
      responseType: params.format === 'xlsx' ? 'blob' : 'json'
    })
  },

  /** 导入错题 */
  importMistakes(items) {
    return request.post('/mistakes/import', { items })
  },

  /** 导入 Excel */
  importMistakesExcel(file) {
    const formData = new FormData()
    formData.append('file', file)
    return request.post('/mistakes/import', formData, {
      headers: {
        'Content-Type': 'multipart/form-data'
      }
    })
  },

  /** 归档错题 */
  archiveMistake(id) {
    return request.post(`/mistakes/${id}/archive`)
  },

  /** 取消归档 */
  unarchiveMistake(id) {
    return request.post(`/mistakes/${id}/unarchive`)
  },
}

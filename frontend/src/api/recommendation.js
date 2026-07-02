import request from './request'

/**
 * 推荐 API
 * 包含：推荐列表 / 智能推荐 / 学习洞察
 */
export const recommendApi = {
  /** 获取推荐题目 */
  getList(params) {
    return request.get('/recommendations', { params })
  },

  /** 获取智能推荐（含推理洞察） */
  getSmart(params) {
    return request.get('/recommendations/smart', { params })
  },

  /** 获取学习推理洞察 */
  getInsights() {
    return request.get('/recommendations/insights')
  },

  /** 获取每日推荐 */
  getDaily(params) {
    return request.get('/recommendations/daily', { params })
  },

  /** 获取薄弱项推荐 */
  getWeakness(params) {
    return request.get('/recommendations/weakness', { params })
  },
}

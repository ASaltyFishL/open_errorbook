import request from './request'

/**
 * 学习进度 API
 * 包含：活动记录 / 统计 / 复习计划 / 掌握度
 */
export const learningApi = {
  /** 记录学习活动 */
  record(data) {
    return request.post('/learning/record', data)
  },

  /** 获取学习统计 */
  getStatistics(params) {
    return request.get('/learning/statistics', { params })
  },

  /** 获取复习计划 */
  getSchedule(params) {
    return request.get('/learning/schedule', { params })
  },

  /** 获取学习进度（按标签） */
  getProgress(params) {
    return request.get('/learning/progress', { params })
  },

  /** 获取学习记录列表 */
  getRecords(params) {
    return request.get('/learning/records', { params })
  },

  /** 获取最近学习活动 */
  getActivities(params) {
    return request.get('/learning/activities', { params })
  },

  // =====================================================
  // 练习场次（PracticeSession）
  // =====================================================

  /** 创建练习场次 */
  createSession(data) {
    return request.post('/learning/sessions', data)
  },

  /** 获取练习场次列表 */
  getSessions(params) {
    return request.get('/learning/sessions', { params })
  },

  /** 获取练习场次详情 */
  getSessionDetail(sessionId) {
    return request.get(`/learning/sessions/${sessionId}`)
  },

  /** 完成练习场次 */
  completeSession(sessionId, data) {
    return request.post(`/learning/sessions/${sessionId}/complete`, data)
  },

  /** 放弃练习场次 */
  abandonSession(sessionId) {
    return request.post(`/learning/sessions/${sessionId}/abandon`)
  },
}

import request from './request'

/** OCR / AI 外部服务超时 60s */
const LONG_TIMEOUT = 60_000

/**
 * OCR API
 * 包含：服务检测 / 上传 / 识别 / AI 优化 / 视觉识别
 */
export const ocrApi = {
  /** 检查 OCR 服务商可用性 */
  checkProviders() {
    return request.get('/ocr/check-providers')
  },

  /** 上传图片 */
  uploadImage(formData) {
    return request.post('/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      timeout: 30_000,
    })
  },

  /** 全图 OCR 识别 */
  ocrFullImage(data) {
    return request.post('/ocr/full', data, { timeout: LONG_TIMEOUT })
  },

  /** OCR 识别并 AI 优化 */
  ocrWithAi(data) {
    return request.post('/ocr/with-ai', data, { timeout: LONG_TIMEOUT })
  },

  /** AI 视觉识别（直接识别图片内容） */
  aiVision(data) {
    return request.post('/ai/vision', data, { timeout: LONG_TIMEOUT })
  },

  /** 裁剪区域 OCR */
  ocrCrop(data) {
    return request.post('/ocr/crop', data, { timeout: LONG_TIMEOUT })
  },

  /** AI 文本优化 */
  aiOptimize(data) {
    return request.post('/ai/optimize', data, { timeout: LONG_TIMEOUT })
  },
}
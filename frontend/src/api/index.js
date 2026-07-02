/**
 * API 统一出口
 *
 * 使用方式：
 *   import { mistakeApi, tagApi, ocrApi } from '@/api'
 *
 * 每个模块也可以单独引入：
 *   import { mistakeApi } from '@/api/mistake'
 */

export { authApi } from './auth'
export { mistakeApi } from './mistake'
export { tagApi, graphApi } from './tag'
export { ocrApi } from './ocr'
export { learningApi } from './learning'
export { recommendApi } from './recommendation'
export { configApi } from './config'
export { adminApi } from './admin'

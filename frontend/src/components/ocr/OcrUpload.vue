<template>
  <div class="ocr-upload-container">
    <!-- 上传区 -->
    <el-upload
      v-if="!imageSrc"
      class="ocr-uploader"
      drag
      :auto-upload="false"
      :show-file-list="false"
      accept="image/*"
      :on-change="handleFileChange"
      :before-upload="() => false"
    >
      <div class="upload-placeholder">
        <el-icon class="upload-icon"><Picture /></el-icon>
        <div class="upload-text">点击上传图片或将图片拖拽至此区域</div>
        <div class="upload-hint">支持 JPG、PNG、JPEG 格式，大小不超过 5MB</div>
      </div>
    </el-upload>

    <!-- 裁剪 + 操作 -->
    <div v-else class="preview-stage">

      <!-- vue-advanced-cropper -->
      <div class="cropper-wrap" :style="cropperWrapStyle">
        <Cropper
          ref="cropperRef"
          class="the-cropper"
          :src="imageSrc"
          :stencil-props="{ aspectRatio: null, movable: true, resizable: true }"
          :auto-zoom="true"
          :resize-image="{ adjustStencil: false }"
          image-restriction="fit-area"
          @ready="onCropperReady"
        />
      </div>
      <div class="crop-hint">
        拖动裁剪框选择要识别的区域，支持移动、缩放和调整大小
      </div>

      <!-- 裁剪预览 -->
      <div v-if="cropPreviewUrl" class="crop-preview-section">
        <span class="crop-preview-label">裁剪预览</span>
        <img :src="cropPreviewUrl" class="crop-preview-img" />
      </div>

      <!-- OCR 处理中 -->
      <div v-if="ocrLoading" class="ocr-processing">
        <p class="status-text">{{ ocrStatusText }}</p>
        <p v-if="elapsedSeconds > 3" class="elapsed-hint">已等待 {{ elapsedSeconds }} 秒，AI 正在深度分析...</p>
      </div>

      <!-- 识别结果 -->
      <div v-if="ocrResult && !ocrLoading" class="ocr-result-container">
        <h3>识别结果</h3>
        <div class="result-actions">
          <el-button size="small" @click="applyToForm">{{ applyButtonText }}</el-button>
          <el-button size="small" @click="resetResult">重新识别</el-button>
        </div>
        <el-card class="result-card">
          <div class="result-content">
            <h4>识别结果:</h4>
            <pre class="result-pre">{{ displayText }}</pre>
            <div v-if="ocrResult.ai_optimized_text && displayText !== ocrResult.ai_optimized_text" class="ai-optimized-section">
              <h4>AI优化结果:</h4>
              <p>{{ ocrResult.ai_optimized_text }}</p>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 操作栏 -->
      <div class="image-actions">
        <el-button size="small" @click="resetUpload">重新上传</el-button>
        <el-button size="small" @click="updatePreview">刷新预览</el-button>

        <el-radio-group v-model="recognitionMode" size="mini" class="mode-selector">
          <el-radio-button label="ocr_only">仅OCR</el-radio-button>
          <el-radio-button label="ocr_ai">OCR+AI</el-radio-button>
          <el-radio-button label="ai_only">仅AI</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 服务商选择 + 开始识别 -->
      <div class="provider-actions">
        <!-- OCR 服务商选择（仅OCR / OCR+AI 模式显示） -->
        <div v-if="recognitionMode !== 'ai_only'" class="provider-select-row">
          <span class="provider-label">OCR 服务：</span>
          <el-select
            v-model="selectedOcrProvider"
            size="small"
            placeholder="选择 OCR 服务商"
            style="width: 200px"
          >
            <el-option
              v-for="p in availableOcrProviders"
              :key="p.provider"
              :label="p.config_name + ' (' + p.provider_label + ')'"
              :value="p.provider"
            >
              <span>{{ p.config_name }}</span>
              <el-tag v-if="p.is_active" size="small" type="success" style="margin-left:6px" effect="plain">当前</el-tag>
            </el-option>
          </el-select>
        </div>

        <!-- AI 服务商选择（OCR+AI / 仅AI 模式显示） -->
        <div v-if="recognitionMode !== 'ocr_only'" class="provider-select-row">
          <span class="provider-label">AI 服务：</span>
          <el-select
            v-model="selectedAiProvider"
            size="small"
            placeholder="选择 AI 服务商"
            style="width: 200px"
          >
            <el-option
              v-for="p in availableAiProviders"
              :key="p.provider"
              :label="p.config_name + ' (' + p.provider_label + ')'"
              :value="p.provider"
            >
              <span>{{ p.config_name }}</span>
              <el-tag v-if="p.is_active" size="small" type="success" style="margin-left:6px" effect="plain">当前</el-tag>
            </el-option>
          </el-select>
        </div>

        <el-button
          type="primary"
          @click="startOcr()"
          :disabled="!cropperReady || !canStartOcr"
        >
          开始识别
        </el-button>
        <span v-if="!canStartOcr" class="provider-hint">
          请先在「系统设置 → API 密钥管理」中配置对应服务
        </span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { Picture } from '@element-plus/icons-vue'
import { Cropper } from 'vue-advanced-cropper'
import 'vue-advanced-cropper/dist/style.css'
import { ocrApi } from '@/api'
import { ElMessage, ElNotification } from 'element-plus'

const props = defineProps({
  applyButtonText: {
    type: String,
    default: '应用到表单'
  }
})

const emit = defineEmits(['apply-ocr-result', 'upload-image-url'])

// ── refs ──
const cropperRef = ref(null)

// ── 状态 ──
const imageSrc = ref('')
const imageNaturalWidth = ref(0)
const imageNaturalHeight = ref(0)
const cropperReady = ref(false)
const cropPreviewUrl = ref('')
const ocrLoading = ref(false)
const ocrStatusText = ref('准备识别...')
const ocrResult = ref(null)
const recognitionMode = ref('ocr_ai')
const elapsedSeconds = ref(0)

// 服务商列表（从用户配置动态加载）
const ocrProviderList = ref([])
const aiProviderList = ref([])
const selectedOcrProvider = ref('')
const selectedAiProvider = ref('')

// 计算可用的服务商列表
const availableOcrProviders = computed(() => ocrProviderList.value)
const availableAiProviders = computed(() => aiProviderList.value)

// 是否可以开始识别
const canStartOcr = computed(() => {
  if (recognitionMode.value === 'ai_only') {
    return availableAiProviders.value.length > 0 && selectedAiProvider.value
  }
  if (recognitionMode.value === 'ocr_only') {
    return availableOcrProviders.value.length > 0 && selectedOcrProvider.value
  }
  // ocr_ai
  return availableOcrProviders.value.length > 0 && selectedOcrProvider.value
})

// ── 动态容器尺寸 ──
const CROPPER_MAX_W = 650  // dialog 内可用宽度 (800 - padding)
const CROPPER_MAX_H = 500
const cropperWrapStyle = computed(() => {
  const iw = imageNaturalWidth.value
  const ih = imageNaturalHeight.value
  if (!iw || !ih) return { width: '100%', height: '400px' }

  const ratio = iw / ih
  let w, h
  // 先按最大高度算
  h = CROPPER_MAX_H
  w = Math.round(h * ratio)
  // 如果宽超了，按最大宽度算
  if (w > CROPPER_MAX_W) {
    w = CROPPER_MAX_W
    h = Math.round(w / ratio)
  }
  return {
    width: w + 'px',
    height: h + 'px',
    margin: '0 auto',  // 容器居中
  }
})

// ── 进度模拟引擎 ──
let elapsedTimer = null
let startTime = null

const startProgressSimulation = (useAi = false) => {
  startTime = Date.now()
  elapsedSeconds.value = 0

  ocrStatusText.value = useAi ? '正在使用 AI 分析图片...' : '正在识别中...'

  // 已等待秒数
  elapsedTimer = setInterval(() => {
    elapsedSeconds.value = Math.round((Date.now() - startTime) / 1000)
  }, 1000)
}

const stopProgressSimulation = () => {
  if (elapsedTimer) { clearInterval(elapsedTimer); elapsedTimer = null }
  ocrStatusText.value = '识别完成'
}

onBeforeUnmount(() => {
  stopProgressSimulation()
})

const displayText = computed(() => {
  if (!ocrResult.value) return ''
  const r = ocrResult.value
  if (r.question_text || r.answer_text) {
    let parts = []
    if (r.question_text) parts.push('【题目】' + r.question_text)
    if (r.answer_text) parts.push('【答案】' + r.answer_text)
    if (r.wrong_answer) parts.push('【错误答案】' + r.wrong_answer)
    if (r.analysis_text || r.overall_analysis) parts.push('【解析】' + (r.analysis_text || r.overall_analysis))
    return parts.join('\n')
  }
  return r.full_text || r.text || r.question_content || r.ai_optimized_text || ''
})

// ── 文件选择 ──
const handleFileChange = (file) => {
  const rawFile = file.raw || file
  const isValid = ['image/jpeg', 'image/png', 'image/jpg'].includes(rawFile.type)
  if (!isValid) { ElMessage.error('只能上传 JPG/PNG 格式!'); return }
  if (rawFile.size / 1024 / 1024 > 5) { ElMessage.error('图片不能超过 5MB!'); return }

  // 通过 Canvas 重绘图片，消除 EXIF 旋转元数据
  // 解决 vue-advanced-cropper 对带 EXIF Orientation 图片计算布局错误的问题
  const objectUrl = URL.createObjectURL(rawFile)
  const img = new Image()
  img.onload = () => {
    const canvas = document.createElement('canvas')
    canvas.width = img.naturalWidth
    canvas.height = img.naturalHeight
    const ctx = canvas.getContext('2d')
    ctx.drawImage(img, 0, 0)
    URL.revokeObjectURL(objectUrl)

    // 记录图片实际尺寸，用于动态计算容器大小
    imageNaturalWidth.value = canvas.width
    imageNaturalHeight.value = canvas.height

    imageSrc.value = canvas.toDataURL('image/jpeg', 0.92)
    ocrResult.value = null
    cropperReady.value = false
    cropPreviewUrl.value = ''
  }
  img.src = objectUrl
}

// ── Cropper 就绪 ──
const onCropperReady = () => {
  cropperReady.value = true
  // 延迟生成首次预览
  setTimeout(() => updatePreview(), 300)
}

// ── 生成裁剪预览 ──
const updatePreview = () => {
  if (!cropperRef.value) return
  const { canvas } = cropperRef.value.getResult()
  if (canvas) {
    cropPreviewUrl.value = canvas.toDataURL('image/jpeg', 0.8)
  }
}

// ── 获取裁剪后的 base64 ──
const getCroppedBase64 = () => {
  if (!cropperRef.value) return imageSrc.value
  const { canvas } = cropperRef.value.getResult()
  if (!canvas) return imageSrc.value
  return canvas.toDataURL('image/jpeg', 0.92)
}

// ── 上传到云端 ──
const uploadFinalImage = () => {
  const dataUrl = getCroppedBase64()
  fetch(dataUrl)
    .then(r => r.blob())
    .then(blob => {
      const fd = new FormData()
      fd.append('image', blob, 'cropped.jpg')
      return ocrApi.uploadImage(fd)
    })
    .then(res => {
      if (res?.success && res.image_url) {
        emit('upload-image-url', res.image_url)
      }
    })
    .catch(() => {})
}

// ── OCR 识别 ──
const checkProviders = async () => {
  try {
    const res = await ocrApi.checkProviders()
    if (res.success) {
      // 加载用户配置的服务商列表
      ocrProviderList.value = res.ocr_providers || []
      aiProviderList.value = res.ai_providers || []

      // 默认选中已激活的，否则选第一个
      const activeOcr = ocrProviderList.value.find(p => p.is_active)
      selectedOcrProvider.value = activeOcr?.provider || ocrProviderList.value[0]?.provider || ''

      const activeAi = aiProviderList.value.find(p => p.is_active)
      selectedAiProvider.value = activeAi?.provider || aiProviderList.value[0]?.provider || ''
    }
  } catch (e) { console.error('检查OCR服务商失败:', e) }
}

const startOcr = async () => {
  if (!imageSrc.value) { ElMessage.warning('请先上传图片'); return }

  const provider = recognitionMode.value === 'ai_only'
    ? (selectedAiProvider.value || 'doubao')
    : (selectedOcrProvider.value || 'paddle')
  const aiProvider = selectedAiProvider.value || 'doubao'

  // 先上传裁剪后图片
  uploadFinalImage()

  ocrLoading.value = true
  const useAi = recognitionMode.value !== 'ocr_only'
  startProgressSimulation(useAi)

  try {
    const finalBase64 = getCroppedBase64().split(',')[1]

    let response
    if (recognitionMode.value === 'ai_only') {
      response = await ocrApi.aiVision({ image: finalBase64, hint: '错题图片', provider: aiProvider })
    } else if (recognitionMode.value === 'ocr_ai') {
      response = await ocrApi.ocrWithAi({ image: finalBase64, provider, ai_provider: aiProvider, use_ai: true })
    } else {
      response = await ocrApi.ocrFullImage({ image: finalBase64, provider })
    }

    stopProgressSimulation()

    if (response.success) {
      ocrResult.value = response
      ElNotification({ title: '识别成功', message: '可以应用到表单', type: 'success' })
    } else {
      ElMessage.error(response.error || '识别失败')
    }
  } catch (error) {
    stopProgressSimulation()
    console.error('识别失败:', error)
    ElMessage.error('识别失败: ' + (error.message || ''))
  } finally {
    ocrLoading.value = false
  }
}

// ── 表单交互 ──
const applyToForm = () => {
  if (!ocrResult.value) return
  const r = ocrResult.value

  if (r.question_text || r.answer_text || r.analysis_text) {
    emit('apply-ocr-result', {
      question: r.question_text || '',
      answer: r.answer_text || '',
      wrong_answer: r.wrong_answer || '',
      analysis: r.analysis_text || r.overall_analysis || '',
    })
    ElMessage.success('已应用到表单')
    return
  }

  const text = r.ai_optimized_text || r.full_text || r.text || r.question_content
  if (text) {
    emit('apply-ocr-result', { question: text })
    ElMessage.success('已应用到表单')
  }
}

const resetUpload = () => {
  imageSrc.value = ''
  ocrResult.value = null
  ocrLoading.value = false
  cropperReady.value = false
  cropPreviewUrl.value = ''
}

const resetResult = () => {
  ocrResult.value = null
  ocrLoading.value = false
}

onMounted(() => { checkProviders() })
</script>

<style scoped>
.ocr-upload-container {
  margin-bottom: 20px;
}
.ocr-uploader {
  width: 100%;
}

/* ── 上传占位 ── */
.upload-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  border: 2px dashed #d9d9d9;
  border-radius: 6px;
  text-align: center;
  cursor: pointer;
  transition: border-color 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
.upload-placeholder:hover { border-color: #409eff; }
.upload-icon { font-size: 48px; color: #8c939d; margin-bottom: 16px; }
.upload-text { color: #606266; font-size: 14px; margin-bottom: 8px; }
.upload-hint { color: #909399; font-size: 12px; }

/* ── 预览阶段 ── */
.preview-stage { text-align: center; }

/* ── Cropper ── */
.cropper-wrap {
  border-radius: 8px;
  overflow: hidden;
  border: 1px solid #e4e7ed;
  background: #f5f5f5;
}
.the-cropper {
  width: 100%;
  height: 100%;
}
.crop-hint {
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

/* ── 裁剪预览 ── */
.crop-preview-section {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}
.crop-preview-label {
  font-size: 12px;
  color: #909399;
}
.crop-preview-img {
  max-width: 220px;
  max-height: 140px;
  border-radius: 4px;
  border: 1px solid #e4e7ed;
  object-fit: contain;
  background: #fafafa;
}

/* ── 操作栏 ── */
.image-actions {
  display: flex;
  gap: 10px;
  justify-content: center;
  flex-wrap: wrap;
  align-items: center;
  margin-top: 15px;
}
.mode-selector { margin: 0 10px; }

/* ── 服务商选择 ── */
.provider-actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
  align-items: center;
  margin-top: 12px;
  padding: 12px 16px;
  background: #f5f7fa;
  border-radius: 8px;
}

.provider-select-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.provider-label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

.provider-hint {
  font-size: 12px;
  color: #F56C6C;
}

/* ── OCR 处理中 ── */
.ocr-processing { text-align: center; margin: 20px 0; padding: 20px; }

.status-text {
  margin-top: 14px;
  color: #606266;
  font-size: 14px;
}

.elapsed-hint {
  margin-top: 6px;
  color: #909399;
  font-size: 12px;
}

/* ── 识别结果 ── */
.ocr-result-container { margin-top: 20px; }
.ocr-result-container h3 { margin-bottom: 15px; color: #303133; }
.result-actions { margin-bottom: 15px; display: flex; gap: 10px; }
.result-card { margin-top: 10px; }
.result-content h4 { margin: 10px 0 5px 0; color: #606266; font-size: 14px; }
.result-content p,
.result-content .result-pre {
  background-color: #f5f7fa;
  padding: 10px;
  border-radius: 4px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-wrap: break-word;
  font-family: inherit;
  font-size: 14px;
  margin: 0;
}
.ai-optimized-section {
  margin-top: 15px;
  padding-top: 10px;
  border-top: 1px solid #ebeef5;
}
</style>

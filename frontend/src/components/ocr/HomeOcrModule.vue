<template>
  <div class="home-ocr-module">
    <div class="module-header">
      <h2 class="section-title">
        <el-icon><Camera /></el-icon>
        智能OCR识别
      </h2>
      <p class="module-description">上传错题图片，支持裁剪选区、OCR 和 AI 识别</p>
    </div>

    <div class="module-content">
      <OcrUpload
        apply-button-text="添加为错题"
        @apply-ocr-result="handleOcrResult"
        @upload-image-url="handleImageUploaded"
      />
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Camera } from '@element-plus/icons-vue'
import OcrUpload from '@/components/ocr/OcrUpload.vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const uploadedImageUrl = ref('')

const handleImageUploaded = (url) => {
  uploadedImageUrl.value = url
}

const handleOcrResult = (result) => {
  if (!result) return

  router.push({
    name: 'Mistakes',
    query: {
      question: encodeURIComponent(result.question || ''),
      answer: encodeURIComponent(result.answer || ''),
      analysis: encodeURIComponent(result.analysis || ''),
      image_path: encodeURIComponent(uploadedImageUrl.value || ''),
      fromOcr: 'true'
    }
  })
}
</script>

<style scoped>
.home-ocr-module {
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e7f0 100%);
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 32px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  border: 1px solid #e0e6ed;
}

.module-header {
  margin-bottom: 20px;
}

.section-title {
  font-size: 20px;
  font-weight: 700;
  margin: 0 0 8px 0;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 10px;
}

.module-description {
  color: #909399;
  margin: 0;
  font-size: 14px;
}

.module-content {
  max-width: 700px;
}
</style>
<template>
  <el-dialog
    v-model="dialogVisible"
    :title="mistake ? '编辑错题' : '新增错题'"
    width="800px"
    @close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="90px"
    >
      <!-- 编辑时：显示当前图片，支持替换/删除 -->
      <template v-if="mistake">
        <el-form-item label="题目图片">
          <div class="edit-image-area">
            <!-- 有图时预览 -->
            <div v-if="form.image_path" class="edit-image-preview">
              <el-image
                :src="form.image_path"
                fit="contain"
                class="edit-img-thumb"
                :preview-src-list="[form.image_path]"
                preview-teleported
              >
                <template #error>
                  <div class="edit-img-error"><el-icon><Picture /></el-icon><span>加载失败</span></div>
                </template>
              </el-image>
              <div class="edit-image-btns">
                <el-upload
                  :show-file-list="false"
                  :auto-upload="false"
                  accept="image/*"
                  :on-change="handleReplaceImage"
                >
                  <el-button size="small" type="primary">替换图片</el-button>
                </el-upload>
                <el-button size="small" type="danger" plain @click="form.image_path = ''">删除图片</el-button>
              </div>
            </div>
            <!-- 无图时占位 + 上传 -->
            <div v-else class="edit-image-empty">
              <span class="edit-image-empty-text">暂无相关图片</span>
              <el-upload
                :show-file-list="false"
                :auto-upload="false"
                accept="image/*"
                :on-change="handleReplaceImage"
              >
                <el-button size="small" type="primary">上传图片</el-button>
              </el-upload>
            </div>
            <div v-if="imageUploading" style="margin-top:6px;color:#409eff;font-size:12px">图片上传中...</div>
          </div>
        </el-form-item>
      </template>

      <!-- 仅新增时显示OCR上传和AI识别 -->
      <template v-if="!mistake">
        <el-form-item label="图片识别">
          <OcrUpload @apply-ocr-result="handleOcrResult" @upload-image-url="handleImageUploaded" />
          <div v-if="form.image_path" style="margin-top:6px;color:#67c23a;font-size:12px">
            ✔ 图片已上传到云端
            <el-image :src="form.image_path" style="width:60px;height:40px;vertical-align:middle;margin-left:8px;border-radius:4px" fit="cover" />
          </div>
        </el-form-item>
      </template>

      <el-form-item label="题目" prop="question">
        <el-input
          v-model="form.question"
          type="textarea"
          :rows="4"
          placeholder="请输入题目内容"
        />
      </el-form-item>

      <el-form-item label="答案" prop="answer">
        <el-input
          v-model="form.answer"
          type="textarea"
          :rows="3"
          placeholder="请输入答案"
        />
      </el-form-item>

      <el-form-item label="解析">
        <el-input
          v-model="form.analysis"
          type="textarea"
          :rows="3"
          placeholder="请输入解析（可选）"
        />
      </el-form-item>

      <el-form-item label="难度">
        <el-slider
          v-model="form.difficulty"
          :min="1"
          :max="5"
          show-stops
          :step="1"
        />
        <span style="margin-left: 10px">{{ form.difficulty }}</span>
      </el-form-item>

      <el-form-item label="标签">
        <TagSelector v-model="form.tags" />
      </el-form-item>
    </el-form>

    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button type="primary" :loading="loading" @click="handleSubmit">
        确定
      </el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, watch, computed } from 'vue'
import { useMistakeStore } from '@/store/modules/mistake'
import { ElMessage } from 'element-plus'
import { Picture } from '@element-plus/icons-vue'
import TagSelector from '@/components/tag/TagSelector.vue'
import OcrUpload from '@/components/ocr/OcrUpload.vue'
import { ocrApi } from '@/api'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false
  },
  mistake: {
    type: Object,
    default: null
  },
  initialOcrData: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['update:modelValue', 'success'])

const mistakeStore = useMistakeStore()
const formRef = ref(null)
const loading = ref(false)

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

// 编辑模式：图片替换上传
const imageUploading = ref(false)
const handleReplaceImage = async (file) => {
  const formData = new FormData()
  formData.append('image', file.raw)
  imageUploading.value = true
  try {
    const res = await ocrApi.uploadImage(formData)
    if (res?.success && res.image_url) {
      form.image_path = res.image_url
      ElMessage.success('图片已上传')
    } else {
      ElMessage.error('图片上传失败')
    }
  } catch {
    ElMessage.error('图片上传失败')
  } finally {
    imageUploading.value = false
  }
}

const form = reactive({
  question: '',
  answer: '',
  analysis: '',
  difficulty: 1,
  tags: [],
  image_path: ''
})

const rules = {
  question: [
    { required: true, message: '请输入题目', trigger: 'blur' }
  ],
  answer: [
    { required: true, message: '请输入答案', trigger: 'blur' }
  ]
}

// 图片上传完成回调
const handleImageUploaded = (url) => {
  form.image_path = url
}

// 处理OCR识别结果（接收结构化对象）
const handleOcrResult = (result) => {
  if (!result) return
  // result: { question, answer, wrong_answer?, analysis }
  if (result.question) form.question = result.question
  if (result.answer) form.answer = result.answer
  if (result.analysis) form.analysis = result.analysis
  // 错误答案追加到解析中
  if (result.wrong_answer) {
    const prefix = form.analysis ? form.analysis + '\n' : ''
    form.analysis = prefix + '学生错误答案：' + result.wrong_answer
  }
};

// 监听mistake变化，填充表单
watch(() => props.mistake, (newVal) => {
  if (newVal) {
    form.question = newVal.question || ''
    form.answer = newVal.correct_answer || newVal.answer || ''
    form.analysis = newVal.analysis || ''
    form.difficulty = newVal.difficulty || 1
    form.tags = newVal.tags || []
    form.image_path = newVal.image_path || ''
  } else {
    // 重置表单
    Object.assign(form, {
      question: '',
      answer: '',
      analysis: '',
      difficulty: 1,
      tags: [],
      image_path: ''
    })
  }
}, { immediate: true })

// 监听 initialOcrData —— 从仪表盘 OCR 跳转时自动填入
watch(() => props.initialOcrData, (data) => {
  if (data && !props.mistake) {
    if (data.question) form.question = data.question
    if (data.answer) form.answer = data.answer
    if (data.analysis) form.analysis = data.analysis
    if (data.image_path) form.image_path = data.image_path
  }
}, { immediate: true })

const handleSubmit = async () => {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        let result
        if (props.mistake) {
          // 更新
          result = await mistakeStore.updateMistake(props.mistake.id, form)
        } else {
          // 创建
          result = await mistakeStore.createMistake(form)
        }

        if (result.success) {
          ElMessage.success(props.mistake ? '更新成功' : '创建成功')
          emit('success')
        } else {
          ElMessage.error(result.error || '操作失败')
        }
      } catch (error) {
        ElMessage.error('操作失败，请稍后重试')
      } finally {
        loading.value = false
      }
    }
  })
}

const handleClose = () => {
  dialogVisible.value = false
  if (formRef.value) {
    formRef.value.resetFields()
  }
}
</script>

<style scoped>
.edit-image-area {
  width: 100%;
}

.edit-image-preview {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 10px;
  background: #f5f7fa;
  border-radius: 8px;
}

.edit-img-thumb {
  width: 120px;
  height: 90px;
  border-radius: 6px;
  border: 1px solid #ebeef5;
  cursor: pointer;
  flex-shrink: 0;
}

.edit-img-error {
  width: 120px;
  height: 90px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: #909399;
  font-size: 12px;
}

.edit-image-btns {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.edit-image-empty {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border: 1px dashed #dcdfe6;
  border-radius: 8px;
  background: rgba(245, 247, 250, 0.8);
}

.edit-image-empty-text {
  font-size: 12px;
  color: #909399;
  opacity: 0.6;
  letter-spacing: 1px;
}
</style>


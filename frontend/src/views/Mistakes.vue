<template>
  <div class="mistakes-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <h3>错题管理</h3>
          <div class="header-actions">
            <el-button @click="importDialogVisible = true">
              <el-icon><Upload /></el-icon>
              导入错题
            </el-button>
            <el-button @click="handleExport">
              <el-icon><Download /></el-icon>
              导出错题
            </el-button>
            <el-button type="primary" @click="handleCreate">
              <el-icon><Plus /></el-icon>
              新增错题
            </el-button>
          </div>
        </div>
      </template>

      <!-- 筛选栏 -->
      <div class="filter-bar">
        <div class="filter-row">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索错题..."
            class="filter-input-search"
            clearable
            @keyup.enter="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          
          <!-- 时间范围筛选 -->
          <el-date-picker
            v-model="dateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            class="filter-input-date"
            value-format="YYYY-MM-DD"
            @change="handleFilterChange"
            :shortcuts="dateShortcuts"
          />

          <el-button @click="toggleAdvancedFilter" :type="showAdvancedFilter ? 'primary' : ''">
            <el-icon><Filter /></el-icon>
            高级筛选
          </el-button>
        </div>

        <!-- 高级筛选面板 -->
        <div v-show="showAdvancedFilter" class="advanced-filter">
          <div class="filter-group">
            <span class="filter-label">题型：</span>
            <el-select
              v-model="filters.questionType"
              placeholder="选择题型"
              clearable
              class="filter-select"
              @change="handleFilterChange"
            >
              <el-option label="全部" value="" />
              <el-option
                v-for="qt in questionTypeOptions"
                :key="qt.id"
                :label="qt.name"
                :value="qt.name"
              />
            </el-select>
          </div>

          <div class="filter-group">
            <span class="filter-label">错因：</span>
            <el-select
              v-model="filters.errorReason"
              placeholder="选择错因"
              clearable
              class="filter-select"
              @change="handleFilterChange"
            >
              <el-option label="全部" value="" />
              <el-option
                v-for="er in errorReasonOptions"
                :key="er.id"
                :label="er.name"
                :value="er.name"
              />
            </el-select>
          </div>

          <div class="filter-group">
            <span class="filter-label">难度：</span>
            <el-select
              v-model="filters.difficulty"
              placeholder="选择难度"
              clearable
              class="filter-select-sm"
              @change="handleFilterChange"
            >
              <el-option label="全部" value="" />
              <el-option label="简单" :value="1" />
              <el-option label="较简单" :value="2" />
              <el-option label="中等" :value="3" />
              <el-option label="较难" :value="4" />
              <el-option label="困难" :value="5" />
            </el-select>
          </div>

          <div class="filter-group">
            <span class="filter-label">标签：</span>
            <el-select
              v-model="filters.tagName"
              placeholder="选择标签"
              clearable
              class="filter-select"
              @change="handleFilterChange"
              filterable
            >
              <el-option label="全部" value="" />
              <el-option
                v-for="tag in allTagOptions"
                :key="tag.id"
                :label="tag.name"
                :value="tag.name"
              />
            </el-select>
          </div>

          <div class="filter-group">
            <el-switch
              v-model="mistakeStore.filters.isArchived"
              active-text="显示归档"
              @change="handleFilterChange"
            />
          </div>

          <el-button type="primary" link @click="resetFilters">
            <el-icon><RefreshRight /></el-icon>
            重置筛选
          </el-button>
        </div>
      </div>

      <!-- 错题列表 -->
      <div v-loading="mistakeStore.loading" class="mistake-list">
        <el-empty v-if="mistakeStore.mistakes.length === 0" description="暂无错题" />
        
        <div v-else class="mistake-cards">
          <el-card
            v-for="mistake in mistakeStore.mistakes"
            :key="mistake.id"
            class="mistake-card"
            shadow="hover"
          >
            <div class="mistake-header">
              <span class="mistake-difficulty">难度: {{ mistake.difficulty }}</span>
            </div>
            
            <div class="mistake-content">
              <p class="mistake-question">{{ mistake.question }}</p>
              <p class="mistake-answer">答案: {{ mistake.correct_answer }}</p>
              
              <!-- OCR原图展示 -->
              <div class="mistake-image" v-if="mistake.image_path">
                <el-image
                  :src="getImageUrl(mistake.image_path)"
                  :preview-src-list="[getImageUrl(mistake.image_path)]"
                  fit="cover"
                  class="ocr-thumbnail"
                  :initial-index="0"
                  preview-teleported
                >
                  <template #error>
                    <div class="image-error">
                      <el-icon><Picture /></el-icon>
                      <span>图片加载失败</span>
                    </div>
                  </template>
                </el-image>
                <el-button 
                  type="primary" 
                  size="small" 
                  text 
                  @click="previewImage(mistake.image_path)"
                >
                  <el-icon><ZoomIn /></el-icon>
                  查看原图
                </el-button>
              </div>
              <div class="mistake-image placeholder" v-else>
                <div class="image-placeholder-text">暂无相关图片</div>
              </div>
            </div>

            <div class="mistake-tags" v-if="mistake.tags && mistake.tags.length > 0">
              <el-tag
                v-for="tag in mistake.tags"
                :key="tag"
                size="small"
                style="margin-right: 5px"
              >
                {{ tag }}
              </el-tag>
            </div>

            <div class="mistake-footer">
              <span class="mistake-time">{{ formatDate(mistake.created_at) }}</span>
              <div class="mistake-actions">
                <el-button size="small" @click="handleEdit(mistake)">编辑</el-button>
                <el-button
                  size="small"
                  type="danger"
                  @click="handleDelete(mistake.id)"
                >
                  删除
                </el-button>
              </div>
            </div>
          </el-card>
        </div>
      </div>

      <!-- 分页 -->
      <el-pagination
        v-if="mistakeStore.mistakes.length > 0"
        v-model:current-page="mistakeStore.pagination.page"
        v-model:page-size="mistakeStore.pagination.pageSize"
        :total="mistakeStore.pagination.total"
        layout="total, prev, pager, next"
        @current-change="handlePageChange"
        style="margin-top: 20px; justify-content: center"
      />
    </el-card>

    <!-- 创建/编辑对话框 -->
    <MistakeForm
      v-model="formVisible"
      :mistake="currentMistake"
      :initial-ocr-data="ocrInitData"
      @success="handleFormSuccess"
    />

    <!-- 图片预览 -->
    <el-image-viewer
      v-if="imagePreviewVisible"
      :url-list="[previewImageUrl]"
      @close="imagePreviewVisible = false"
    />

    <!-- 导入对话框 -->
    <el-dialog v-model="importDialogVisible" title="导入错题" width="600px">
      <el-tabs v-model="importTab">
        <el-tab-pane label="从文件导入" name="file">
          <div style="margin-bottom: 12px; color: #909399; font-size: 13px;">
            支持导入 JSON / Excel 文件（与导出格式一致）
          </div>
          <el-upload
            ref="importUploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".json,.xlsx"
            :on-change="handleImportFileChange"
            :on-remove="() => importFileData = null"
          >
            <el-button>选择导入文件</el-button>
          </el-upload>
        </el-tab-pane>
        <el-tab-pane label="手动输入" name="manual">
          <div style="margin-bottom: 12px; color: #909399; font-size: 13px;">
            请输入 JSON 数组，每个对象至少包含 question 和 correct_answer 字段
          </div>
          <el-input
            v-model="importText"
            type="textarea"
            :rows="10"
            placeholder='[{"question": "题目", "correct_answer": "答案", "analysis": "解析"}]'
          />
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="importDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="importLoading" @click="handleImport">确认导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useMistakeStore } from '@/store/modules/mistake'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Search, Picture, ZoomIn, Filter, RefreshRight, Download, Upload } from '@element-plus/icons-vue'
import { mistakeApi, tagApi } from '@/api'
import MistakeForm from '@/components/mistake/MistakeForm.vue'
import { formatDate } from '@/utils/date'

const route = useRoute()
const mistakeStore = useMistakeStore()
const searchKeyword = ref('')
const formVisible = ref(false)
const currentMistake = ref(null)
const imagePreviewVisible = ref(false)
const previewImageUrl = ref('')
const showAdvancedFilter = ref(false)
const dateRange = ref(null)
// OCR 跳转带入的初始数据
const ocrInitData = ref(null)

// 导入相关
const importDialogVisible = ref(false)
const importTab = ref('file')
const importText = ref('')
const importFileData = ref(null)
const importFile = ref(null)
const importLoading = ref(false)
const importUploadRef = ref(null)

// 动态筛选选项（从后端加载）
const questionTypeOptions = ref([])
const errorReasonOptions = ref([])
const allTagOptions = ref([])

// 加载筛选选项（从标签系统获取）
const loadFilterOptions = async () => {
  try {
    // 并行加载各类标签
    const [typeRes, reasonRes, allRes] = await Promise.all([
      tagApi.getTags({ type: 'question_type' }),
      tagApi.getTags({ type: 'error_reason' }),
      tagApi.getTags()
    ])
    if (typeRes?.success) questionTypeOptions.value = typeRes.tags || []
    if (reasonRes?.success) errorReasonOptions.value = reasonRes.tags || []
    if (allRes?.success) allTagOptions.value = allRes.tags || []
  } catch (error) {
    console.error('加载筛选选项失败:', error)
  }
}

// 高级筛选条件
const filters = reactive({
  questionType: '',
  errorReason: '',
  difficulty: '',
  tagName: ''
})

// 日期快捷选项
const dateShortcuts = [
  {
    text: '最近一周',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 7)
      return [start, end]
    },
  },
  {
    text: '最近一个月',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 30)
      return [start, end]
    },
  },
  {
    text: '最近三个月',
    value: () => {
      const end = new Date()
      const start = new Date()
      start.setTime(start.getTime() - 3600 * 1000 * 24 * 90)
      return [start, end]
    },
  },
]

// API基础URL
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5000'

onMounted(() => {
  mistakeStore.fetchMistakes()
  loadFilterOptions()
  
  // 从仪表盘 OCR 跳转过来，自动打开新增表单并填入数据
  if (route.query.fromOcr === 'true') {
    ocrInitData.value = {
      question: route.query.question ? decodeURIComponent(route.query.question) : '',
      answer: route.query.answer ? decodeURIComponent(route.query.answer) : '',
      analysis: route.query.analysis ? decodeURIComponent(route.query.analysis) : '',
      image_path: route.query.image_path ? decodeURIComponent(route.query.image_path) : ''
    }
    currentMistake.value = null
    formVisible.value = true
  }
})

// 获取图片完整URL
const getImageUrl = (imagePath) => {
  if (!imagePath) return ''
  if (imagePath.startsWith('http')) return imagePath
  return `${API_BASE_URL}${imagePath}`
}

// 预览图片
const previewImage = (imagePath) => {
  previewImageUrl.value = getImageUrl(imagePath)
  imagePreviewVisible.value = true
}

const handleExport = async () => {
  try {
    const res = await mistakeApi.exportMistakes({ format: 'xlsx' })
    const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `错题导出_${new Date().toLocaleDateString('zh-CN').replace(/\//g, '-')}.xlsx`
    a.click()
    URL.revokeObjectURL(url)
    ElMessage.success('导出成功')
  } catch {
    ElMessage.error('导出失败')
  }
}

const handleCreate = () => {
  currentMistake.value = null
  formVisible.value = true
}

const handleEdit = (mistake) => {
  currentMistake.value = mistake
  formVisible.value = true
}

const handleDelete = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这条错题吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const result = await mistakeStore.deleteMistake(id)
    if (result.success) {
      ElMessage.success('删除成功')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleSearch = () => {
  mistakeStore.pagination.page = 1
  mistakeStore.fetchMistakes({
    keyword: searchKeyword.value || undefined,
    start_date: dateRange.value ? dateRange.value[0] : undefined,
    end_date: dateRange.value ? dateRange.value[1] : undefined,
    question_type: filters.questionType || undefined,
    error_reason: filters.errorReason || undefined,
    difficulty: filters.difficulty || undefined,
    tag_name: filters.tagName || undefined
  })
}

// 切换高级筛选面板
const toggleAdvancedFilter = () => {
  showAdvancedFilter.value = !showAdvancedFilter.value
}

// 重置筛选条件
const resetFilters = () => {
  searchKeyword.value = ''
  dateRange.value = null
  filters.questionType = ''
  filters.errorReason = ''
  filters.difficulty = ''
  filters.tagName = ''
  mistakeStore.filters.category = ''
  mistakeStore.filters.isArchived = false
  mistakeStore.pagination.page = 1
  mistakeStore.fetchMistakes()
}

const handleFilterChange = () => {
  // 重置到第一页
  mistakeStore.pagination.page = 1
  // 将筛选条件传递给 store
  mistakeStore.fetchMistakes({
    start_date: dateRange.value ? dateRange.value[0] : undefined,
    end_date: dateRange.value ? dateRange.value[1] : undefined,
    question_type: filters.questionType || undefined,
    error_reason: filters.errorReason || undefined,
    difficulty: filters.difficulty || undefined,
    keyword: searchKeyword.value || undefined,
    tag_name: filters.tagName || undefined
  })
}

const handlePageChange = () => {
  // 翻页时保持当前筛选条件
  mistakeStore.fetchMistakes({
    start_date: dateRange.value ? dateRange.value[0] : undefined,
    end_date: dateRange.value ? dateRange.value[1] : undefined,
    question_type: filters.questionType || undefined,
    error_reason: filters.errorReason || undefined,
    difficulty: filters.difficulty || undefined,
    keyword: searchKeyword.value || undefined,
    tag_name: filters.tagName || undefined
  })
}

const handleFormSuccess = () => {
  formVisible.value = false
  currentMistake.value = null
  ocrInitData.value = null
  mistakeStore.fetchMistakes()
}

// 导入文件选择
const handleImportFileChange = (file) => {
  importFile.value = file.raw
  if (file.raw?.name?.toLowerCase().endsWith('.xlsx')) {
    importFileData.value = '__excel__'
    return
  }

  const reader = new FileReader()
  reader.onload = (e) => {
    try {
      importFileData.value = JSON.parse(e.target.result)
    } catch {
      ElMessage.error('文件格式错误，请选择有效的 JSON 文件')
      importFileData.value = null
      importFile.value = null
    }
  }
  reader.readAsText(file.raw)
}

// 导入错题
const handleImport = async () => {
  let items = null
  if (importTab.value === 'file') {
    if (!importFileData.value) {
      ElMessage.warning('请先选择文件')
      return
    }
    if (importFileData.value === '__excel__') {
      try {
        importLoading.value = true
        const res = await mistakeApi.importMistakesExcel(importFile.value)
        if (res?.success) {
          ElMessage.success(res.message || '导入成功')
          importDialogVisible.value = false
          importText.value = ''
          importFileData.value = null
          importFile.value = null
          if (importUploadRef.value) importUploadRef.value.clearFiles()
          mistakeStore.fetchMistakes()
        } else {
          ElMessage.error(res?.error || '导入失败')
        }
      } catch {
        ElMessage.error('导入失败')
      } finally {
        importLoading.value = false
      }
      return
    }
    items = Array.isArray(importFileData.value) ? importFileData.value : importFileData.value.data
  } else {
    if (!importText.value.trim()) {
      ElMessage.warning('请输入导入数据')
      return
    }
    try {
      items = JSON.parse(importText.value.trim())
    } catch {
      ElMessage.error('JSON 格式错误')
      return
    }
  }

  if (!Array.isArray(items) || items.length === 0) {
    ElMessage.warning('导入数据为空或格式不正确')
    return
  }

  try {
    importLoading.value = true
    const res = await mistakeApi.importMistakes(items)
    if (res?.success) {
      ElMessage.success(res.message || '导入成功')
      importDialogVisible.value = false
      importText.value = ''
      importFileData.value = null
      importFile.value = null
      if (importUploadRef.value) importUploadRef.value.clearFiles()
      mistakeStore.fetchMistakes()
    } else {
      ElMessage.error(res?.error || '导入失败')
    }
  } catch {
    ElMessage.error('导入失败')
  } finally {
    importLoading.value = false
  }
}

// formatDate imported from @/utils/date

const QT_LABELS = {
  choice: '选择题',
  fill_blank: '填空题',
  translation: '翻译题',
  writing: '写作题'
}
const qtLabel = (type) => QT_LABELS[type] || ''
</script>

<style scoped>
.mistakes-page {
  padding: 0;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.page-header h3 {
  margin: 0;
}

.filter-bar {
  display: flex;
  flex-direction: column;
  gap: 15px;
  margin-bottom: 20px;
}

.filter-row {
  display: flex;
  gap: 12px;
  align-items: center;
  flex-wrap: wrap;
}

/* 筛选栏弹性宽度 */
.filter-input-search {
  width: 250px;
  min-width: 160px;
  max-width: 100%;
}

.filter-input-date {
  width: 240px;
  min-width: 200px;
  max-width: 100%;
}

.filter-select {
  width: 150px;
  min-width: 110px;
  max-width: 100%;
}

.filter-select-sm {
  width: 120px;
  min-width: 90px;
  max-width: 100%;
}

.advanced-filter {
  display: flex;
  gap: 20px;
  align-items: center;
  flex-wrap: wrap;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  border: 1px solid #ebeef5;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-label {
  font-size: 14px;
  color: #606266;
  white-space: nowrap;
}

.mistake-list {
  min-height: 400px;
}

.mistake-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(350px, 100%), 1fr));
  gap: 20px;
}

.mistake-card {
  transition: transform 0.2s;
}

.mistake-card:hover {
  transform: translateY(-2px);
}

.mistake-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 10px;
  font-size: 14px;
}

.mistake-category {
  color: #409eff;
  font-weight: bold;
}

.mistake-difficulty {
  color: #909399;
}

.mistake-content {
  margin: 15px 0;
}

.mistake-question {
  font-size: 16px;
  margin-bottom: 10px;
  color: #303133;
}

.mistake-answer {
  font-size: 14px;
  color: #606266;
}

/* OCR原图样式 */
.mistake-image {
  margin-top: 12px;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.mistake-image.placeholder {
  justify-content: center;
  min-height: 60px;
  color: #909399;
  border: 1px dashed #dcdfe6;
  background: rgba(245, 247, 250, 0.8);
}

.image-placeholder-text {
  font-size: 12px;
  opacity: 0.55;
  letter-spacing: 1px;
}

.ocr-thumbnail {
  width: 80px;
  height: 60px;
  border-radius: 4px;
  cursor: pointer;
  border: 1px solid #ebeef5;
}

.image-error {
  width: 80px;
  height: 60px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #f5f7fa;
  color: #909399;
  font-size: 12px;
  gap: 4px;
}

.mistake-tags {
  margin: 10px 0;
}

.mistake-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 15px;
  padding-top: 15px;
  border-top: 1px solid #ebeef5;
}

.mistake-time {
  font-size: 12px;
  color: #909399;
}

.mistake-actions {
  display: flex;
  gap: 10px;
}
</style>

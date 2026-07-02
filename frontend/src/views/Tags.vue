<template>
  <div class="tags-page">
    <el-card>
      <template #header>
        <div class="page-header">
          <h3>标签管理</h3>
          <div class="header-actions">
            <el-button @click="handleExport">
              <el-icon><Download /></el-icon>
              导出标签
            </el-button>
            <el-button @click="importDialogVisible = true">
              <el-icon><Upload /></el-icon>
              导入标签
            </el-button>
            <el-button type="primary" @click="handleCreate">
              <el-icon><Plus /></el-icon>
              新增标签
            </el-button>
          </div>
        </div>
      </template>

      <!-- 筛选栏 -->
      <div class="filter-bar">
        <el-radio-group v-model="tagStore.filterType" @change="handleFilterChange">
          <el-radio-button label="">全部</el-radio-button>
          <el-radio-button label="knowledge_point">知识点</el-radio-button>
          <el-radio-button label="question_type">题型</el-radio-button>
          <el-radio-button label="error_reason">错因</el-radio-button>
          <el-radio-button label="custom">自定义</el-radio-button>
        </el-radio-group>
      </div>

      <!-- 标签列表 -->
      <div v-loading="tagStore.loading" class="tag-list">
        <el-empty v-if="tagStore.tags.length === 0" description="暂无标签" />
        
        <div v-else class="tag-tree">
          <!-- 有子标签的父标签分组 -->
          <template v-for="group in groupedTags" :key="group.parent?.id || 'top'">
            <!-- 父标签组头 -->
            <div v-if="group.parent" class="tag-group">
              <div class="tag-group-header" @click="showTagMastery(group.parent)">
                <div class="group-title">
                  <el-icon><FolderOpened /></el-icon>
                  <span>{{ group.parent.name }}</span>
                  <el-tag :type="getTagType(group.parent.type)" size="small">
                    {{ getTagTypeName(group.parent.type) }}
                  </el-tag>
                  <el-tag type="info" size="small" effect="plain">
                    {{ group.children.length }} 个子标签
                  </el-tag>
                </div>
                <div class="group-actions" @click.stop>
                  <el-button size="small" @click="handleEdit(group.parent)">编辑</el-button>
                  <el-button size="small" type="danger" @click="handleDelete(group.parent.id)">删除</el-button>
                </div>
              </div>
              <!-- 子标签卡片 -->
              <div class="tag-cards tag-cards-indent">
                <el-card
                  v-for="tag in group.children"
                  :key="tag.id"
                  class="tag-card"
                  shadow="hover"
                  @click="showTagMastery(tag)"
                >
                  <div class="tag-content">
                    <div class="tag-info">
                      <span class="tag-name">{{ tag.name }}</span>
                      <el-tag :type="getTagType(tag.type)" size="small">
                        {{ getTagTypeName(tag.type) }}
                      </el-tag>
                    </div>
                    <div class="tag-mastery" v-if="getMasteryInfo(tag.id)">
                      <div class="mastery-header">
                        <span class="mastery-label">掌握程度:</span>
                        <el-tag :type="getMasteryType(getMasteryInfo(tag.id).mastery_level)" size="small">
                          {{ getMasteryInfo(tag.id).mastery_level }}
                        </el-tag>
                      </div>
                      <el-progress 
                        :percentage="Math.round((getMasteryInfo(tag.id).mastery_score || 0) * 100)"
                        :color="getMasteryColor(getMasteryInfo(tag.id).mastery_score)"
                        :stroke-width="8"
                      />
                      <div class="mastery-meta">
                        <span>复习次数: {{ getMasteryInfo(tag.id).review_count || 0 }}</span>
                      </div>
                    </div>
                    <div class="tag-mastery no-data" v-else>
                      <el-tag type="info" size="small">暂无学习记录</el-tag>
                    </div>
                  </div>
                  <div class="tag-actions" @click.stop>
                    <el-button size="small" @click="handleEdit(tag)">编辑</el-button>
                    <el-button size="small" type="danger" @click="handleDelete(tag.id)">删除</el-button>
                  </div>
                </el-card>
              </div>
            </div>

            <!-- 无父标签的顶级标签 -->
            <div v-else class="tag-cards">
              <el-card
                v-for="tag in group.children"
                :key="tag.id"
                class="tag-card"
                shadow="hover"
                @click="showTagMastery(tag)"
              >
                <div class="tag-content">
                  <div class="tag-info">
                    <span class="tag-name">{{ tag.name }}</span>
                    <el-tag :type="getTagType(tag.type)" size="small">
                      {{ getTagTypeName(tag.type) }}
                    </el-tag>
                  </div>
                  <div class="tag-mastery" v-if="getMasteryInfo(tag.id)">
                    <div class="mastery-header">
                      <span class="mastery-label">掌握程度:</span>
                      <el-tag :type="getMasteryType(getMasteryInfo(tag.id).mastery_level)" size="small">
                        {{ getMasteryInfo(tag.id).mastery_level }}
                      </el-tag>
                    </div>
                    <el-progress 
                      :percentage="Math.round((getMasteryInfo(tag.id).mastery_score || 0) * 100)"
                      :color="getMasteryColor(getMasteryInfo(tag.id).mastery_score)"
                      :stroke-width="8"
                    />
                    <div class="mastery-meta">
                      <span>复习次数: {{ getMasteryInfo(tag.id).review_count || 0 }}</span>
                    </div>
                  </div>
                  <div class="tag-mastery no-data" v-else>
                    <el-tag type="info" size="small">暂无学习记录</el-tag>
                  </div>
                </div>
                <div class="tag-actions" @click.stop>
                  <el-button size="small" @click="handleEdit(tag)">编辑</el-button>
                  <el-button size="small" type="danger" @click="handleDelete(tag.id)">删除</el-button>
                </div>
              </el-card>
            </div>
          </template>
        </div>
      </div>
    </el-card>

    <!-- 创建/编辑对话框 -->
    <TagForm
      v-model="formVisible"
      :tag="currentTag"
      @success="handleFormSuccess"
    />

    <!-- 掌握度详情弹窗 -->
    <el-dialog v-model="masteryDialogVisible" title="知识点掌握详情" width="400px">
      <div class="mastery-dialog-content" v-if="selectedTag">
        <div class="mastery-tag-name">{{ selectedTag.name }}</div>
        <div class="mastery-detail" v-if="getMasteryInfo(selectedTag.id)">
          <el-descriptions :column="1" border>
            <el-descriptions-item label="掌握程度">
              <el-tag :type="getMasteryType(getMasteryInfo(selectedTag.id).mastery_level)">
                {{ getMasteryInfo(selectedTag.id).mastery_level }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="掌握分数">
              {{ Math.round((getMasteryInfo(selectedTag.id).mastery_score || 0) * 100) }}%
            </el-descriptions-item>
            <el-descriptions-item label="复习次数">
              {{ getMasteryInfo(selectedTag.id).review_count || 0 }} 次
            </el-descriptions-item>
          </el-descriptions>
          <div class="mastery-tips">
            <el-alert 
              :title="getMasteryTip(getMasteryInfo(selectedTag.id).mastery_level)" 
              :type="getMasteryType(getMasteryInfo(selectedTag.id).mastery_level)"
              :closable="false"
            />
          </div>
        </div>
        <el-empty v-else description="暂无学习记录，开始练习吧！" :image-size="80" />
      </div>
      <template #footer>
        <el-button @click="masteryDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="goToPractice">开始练习</el-button>
      </template>
    </el-dialog>

    <!-- 导入标签弹窗 -->
    <el-dialog v-model="importDialogVisible" title="导入标签" width="540px">
      <el-tabs v-model="importTab">
        <el-tab-pane label="手动输入" name="text">
          <div class="import-tips">
            <p>每行一个标签，格式：<code>标签名</code> 或 <code>标签名|类型</code></p>
            <p>类型可选：knowledge_point、question_type、error_reason、custom</p>
          </div>
          <el-input
            v-model="importText"
            type="textarea"
            :rows="8"
            placeholder="动词时态|knowledge_point&#10;名词单复数|knowledge_point&#10;拼写错误|error_reason"
          />
        </el-tab-pane>
        <el-tab-pane label="从文件导入" name="file">
          <div style="margin-bottom: 12px; color: #909399; font-size: 13px;">
            支持导入 JSON 文件（与导出格式一致，每个对象包含 name 和 type 字段）
          </div>
          <el-upload
            ref="importUploadRef"
            :auto-upload="false"
            :limit="1"
            accept=".json"
            :on-change="handleImportFileChange"
            :on-remove="() => importFileData = null"
          >
            <el-button>选择 JSON 文件</el-button>
          </el-upload>
        </el-tab-pane>
      </el-tabs>
      <template #footer>
        <el-button @click="importDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="importLoading" @click="handleImport">导入</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useTagStore } from '@/store/modules/tag'
import { learningApi } from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Upload, Download, FolderOpened } from '@element-plus/icons-vue'
import { tagApi } from '@/api'
import TagForm from '@/components/tag/TagForm.vue'

const router = useRouter()
const tagStore = useTagStore()
const formVisible = ref(false)
const currentTag = ref(null)
const masteryDialogVisible = ref(false)
const selectedTag = ref(null)
const progressMap = ref({}) // 存储每个标签的学习进度
const importDialogVisible = ref(false)
const importTab = ref('text')
const importText = ref('')
const importFileData = ref(null)
const importUploadRef = ref(null)
const importLoading = ref(false)

// 将扁平标签列表分组为树状显示
const groupedTags = computed(() => {
  const tags = tagStore.tags
  const parentMap = new Map() // parent_id -> children
  const topLevelTags = [] // 没有 parent_id 且不是别人的 parent 的标签
  const parentIds = new Set(tags.filter(t => t.has_children || tags.some(c => c.parent_id === t.id)).map(t => t.id))

  for (const tag of tags) {
    if (tag.parent_id) {
      if (!parentMap.has(tag.parent_id)) {
        parentMap.set(tag.parent_id, [])
      }
      parentMap.get(tag.parent_id).push(tag)
    } else if (!parentIds.has(tag.id)) {
      topLevelTags.push(tag)
    }
  }

  const groups = []

  // 父标签分组
  for (const tag of tags) {
    if (parentIds.has(tag.id) && !tag.parent_id) {
      groups.push({
        parent: tag,
        children: parentMap.get(tag.id) || []
      })
    }
  }

  // 独立的顶级标签
  if (topLevelTags.length > 0) {
    groups.push({
      parent: null,
      children: topLevelTags
    })
  }

  return groups
})

onMounted(() => {
  tagStore.fetchTags()
  loadLearningProgress()
})

// 加载学习进度
const loadLearningProgress = async () => {
  try {
    const res = await learningApi.getProgress()
    if (res && res.success && res.progress_list) {
      // 将进度列表转换为以tag_id为key的map
      progressMap.value = res.progress_list.reduce((acc, item) => {
        acc[item.tag_id] = item
        return acc
      }, {})
    }
  } catch (error) {
    console.error('获取学习进度失败:', error)
  }
}

// 获取标签的掌握度信息
const getMasteryInfo = (tagId) => {
  return progressMap.value[tagId]
}

// 获取掌握度类型（用于el-tag）
const getMasteryType = (level) => {
  const map = {
    '陌生': 'danger',
    '熟悉': 'warning',
    '掌握': 'success'
  }
  return map[level] || 'info'
}

// 获取掌握度进度条颜色
const getMasteryColor = (score) => {
  if (score >= 0.8) return '#67C23A'
  if (score >= 0.4) return '#E6A23C'
  return '#F56C6C'
}

// 获取掌握度提示
const getMasteryTip = (level) => {
  const tips = {
    '陌生': '这个知识点还需要多加练习，建议每天复习1-2次',
    '熟悉': '已经有一定掌握，继续保持复习频率',
    '掌握': '很棒！已经掌握这个知识点，可以适当降低复习频率'
  }
  return tips[level] || '开始练习来提升掌握程度'
}

// 显示标签掌握度详情
const showTagMastery = (tag) => {
  selectedTag.value = tag
  masteryDialogVisible.value = true
}

// 跳转到练习页面
const goToPractice = () => {
  masteryDialogVisible.value = false
  router.push('/practice')
}

const handleCreate = () => {
  currentTag.value = null
  formVisible.value = true
}

const handleEdit = (tag) => {
  currentTag.value = tag
  formVisible.value = true
}

const handleDelete = async (id) => {
  try {
    await ElMessageBox.confirm('确定要删除这个标签吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const result = await tagStore.deleteTag(id)
    if (result.success) {
      ElMessage.success('删除成功')
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

const handleFilterChange = () => {
  tagStore.fetchTags()
}

const handleFormSuccess = () => {
  formVisible.value = false
  currentTag.value = null
  tagStore.fetchTags()
}

// 导入标签
// 导入文件选择
const handleImportFileChange = (file) => {
  const reader = new FileReader()
  reader.onload = (e) => {
    try {
      importFileData.value = JSON.parse(e.target.result)
    } catch {
      ElMessage.error('文件格式错误，请选择有效的 JSON 文件')
      importFileData.value = null
    }
  }
  reader.readAsText(file.raw)
}

const handleImport = async () => {
  let tags = null

  if (importTab.value === 'file') {
    if (!importFileData.value) {
      ElMessage.warning('请先选择文件')
      return
    }
    const data = Array.isArray(importFileData.value) ? importFileData.value : importFileData.value.data
    if (!Array.isArray(data) || data.length === 0) {
      ElMessage.warning('文件内容为空或格式不正确')
      return
    }
    tags = data.map(item => ({
      name: (item.name || '').trim(),
      type: item.type || 'custom'
    })).filter(t => t.name)
  } else {
    if (!importText.value.trim()) {
      ElMessage.warning('请输入标签数据')
      return
    }
    const lines = importText.value.trim().split('\n').filter(l => l.trim())
    tags = lines.map(line => {
      const parts = line.trim().split('|')
      return {
        name: parts[0].trim(),
        type: parts[1]?.trim() || 'custom'
      }
    })
  }

  if (!tags || tags.length === 0) {
    ElMessage.warning('没有有效的标签数据')
    return
  }

  try {
    importLoading.value = true
    const res = await tagApi.importTags(tags)
    if (res?.success) {
      ElMessage.success(res.message || '导入成功')
      importDialogVisible.value = false
      importText.value = ''
      importFileData.value = null
      if (importUploadRef.value) importUploadRef.value.clearFiles()
      tagStore.fetchTags()
    } else {
      ElMessage.error(res?.error || '导入失败')
    }
  } catch {
    ElMessage.error('导入失败')
  } finally {
    importLoading.value = false
  }
}

// 导出标签
const handleExport = async () => {
  try {
    const params = tagStore.filterType ? { type: tagStore.filterType } : {}
    const res = await tagApi.exportTags(params)
    if (res?.success) {
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `标签导出_${new Date().toLocaleDateString('zh-CN').replace(/\//g, '-')}.json`
      a.click()
      URL.revokeObjectURL(url)
      ElMessage.success('导出成功')
    } else {
      ElMessage.error(res?.error || '导出失败')
    }
  } catch {
    ElMessage.error('导出失败')
  }
}

const getTagType = (type) => {
  const typeMap = {
    'knowledge_point': 'primary',
    'question_type': 'success',
    'error_reason': 'warning',
    'custom': 'info'
  }
  return typeMap[type] || 'info'
}

const getTagTypeName = (type) => {
  const nameMap = {
    'knowledge_point': '知识点',
    'question_type': '题型',
    'error_reason': '错因',
    'custom': '自定义'
  }
  return nameMap[type] || '自定义'
}
</script>

<style scoped>
.tags-page {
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

.import-tips {
  margin-bottom: 12px;
  font-size: 13px;
  color: #909399;
  line-height: 1.8;
}
.import-tips code {
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 12px;
}

.filter-bar {
  margin-bottom: 20px;
}

.tag-list {
  min-height: 400px;
}

.tag-tree {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.tag-group {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  overflow: visible;
}

.tag-group-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 20px;
  background: #f5f7fa;
  cursor: pointer;
  transition: background 0.2s;
}

.tag-group-header:hover {
  background: #eef1f6;
}

.group-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
}

.group-actions {
  display: flex;
  gap: 8px;
}

.tag-cards-indent {
  padding: 16px 20px;
}

.tag-cards {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.tag-card {
  transition: transform 0.2s;
  cursor: pointer;
}

.tag-card:hover {
  transform: translateY(-2px);
}

.tag-content {
  margin-bottom: 15px;
}

.tag-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.tag-name {
  font-size: 16px;
  font-weight: bold;
  color: #303133;
}

.tag-mastery {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-top: 8px;
}

.tag-mastery.no-data {
  text-align: center;
  padding: 16px;
}

.mastery-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.mastery-label {
  font-size: 13px;
  color: #606266;
}

.mastery-meta {
  display: flex;
  justify-content: flex-end;
  margin-top: 8px;
  font-size: 12px;
  color: #909399;
}

.tag-actions {
  display: flex;
  gap: 10px;
  justify-content: flex-end;
}

/* 掌握度详情弹窗 */
.mastery-dialog-content {
  padding: 8px 0;
}

.mastery-tag-name {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 16px;
  text-align: center;
}

.mastery-detail {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.mastery-tips {
  margin-top: 8px;
}
</style>

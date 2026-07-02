<template>
  <div class="admin-user-detail" v-loading="loading">
    <!-- 用户信息卡片 -->
    <el-card class="info-card" shadow="never" v-if="userInfo">
      <el-row :gutter="20" align="middle">
        <el-col :span="2" :sm="3" :xs="4">
          <el-avatar :size="64" :icon="UserFilled" />
        </el-col>
        <el-col :span="10" :sm="21" :xs="20">
          <h3 style="margin:0 0 4px">{{ userInfo.nickname || userInfo.username }}</h3>
          <p style="margin:0;color:#909399;font-size:13px">
            账号：{{ userInfo.username }} &nbsp;|&nbsp; 邮箱：{{ userInfo.email || '未设置' }}
          </p>
          <p style="margin:4px 0 0;color:#909399;font-size:13px">
            注册时间：{{ formatTime(userInfo.created_at) }}
          </p>
        </el-col>
        <el-col :span="12" :sm="24" :xs="24">
          <el-row :gutter="12">
            <el-col :span="6" :sm="6" :xs="12" v-for="s in statItems" :key="s.key">
              <div class="mini-stat">
                <div class="mini-val">{{ userStats[s.key] ?? '—' }}</div>
                <div class="mini-label">{{ s.label }}</div>
              </div>
            </el-col>
          </el-row>
        </el-col>
      </el-row>
    </el-card>

    <!-- Tab 区 -->
    <el-card shadow="never" style="margin-top:12px">
      <el-tabs v-model="activeTab" @tab-change="onTabChange">
        <!-- 错题列表 -->
        <el-tab-pane label="错题列表" name="mistakes">
          <div class="tab-toolbar">
            <el-input
              v-model="mistakeFilters.keyword"
              placeholder="搜索题目内容"
              clearable
              style="width: 220px"
              @keyup.enter="loadMistakes"
              @clear="loadMistakes"
            />
            <el-select v-model="mistakeFilters.difficulty" clearable placeholder="难度" style="width: 120px" @change="loadMistakes">
              <el-option :value="1" label="简单" />
              <el-option :value="2" label="较简单" />
              <el-option :value="3" label="中等" />
              <el-option :value="4" label="较难" />
              <el-option :value="5" label="困难" />
            </el-select>
            <el-button type="primary" @click="openMistakeDialog()">新增错题</el-button>
          </div>
          <el-table :data="mistakes.list" v-loading="mistakes.loading" stripe size="small">
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="question" label="题目内容" show-overflow-tooltip />
            <el-table-column label="标签" width="160">
              <template #default="{ row }">
                <el-tag v-for="t in (row.tags || [])" :key="t" size="small" style="margin-right:4px">{{ t }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="难度" width="80">
              <template #default="{ row }">
                <el-tag :type="difficultyType(row.difficulty)" size="small">{{ difficultyLabel(row.difficulty) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="创建时间" width="140">
              <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
            </el-table-column>
            <el-table-column label="操作" width="160" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openMistakeDialog(row)">编辑</el-button>
                <el-popconfirm title="确定删除这条错题？" @confirm="handleDeleteMistake(row.id)">
                  <template #reference>
                    <el-button link type="danger">删除</el-button>
                  </template>
                </el-popconfirm>
              </template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="mistakes.page"
            :total="mistakes.total"
            :page-size="10"
            layout="slot, prev, pager, next"
            style="margin-top:8px;justify-content:flex-end"
            @current-change="loadMistakes"
          >
            <span class="pagination-total">共计 {{ mistakes.total }}</span>
          </el-pagination>
        </el-tab-pane>

        <!-- API 配置 -->
        <el-tab-pane label="API 配置" name="apiConfigs">
          <el-table :data="apiConfigs.list" v-loading="apiConfigs.loading" stripe size="small">
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="provider" label="服务商" width="100" />
            <el-table-column prop="config_name" label="配置名称" />
            <el-table-column prop="provider_type" label="类型" width="80" />
            <el-table-column prop="is_active" label="启用状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'" size="small">
                  {{ row.is_active ? '启用' : '禁用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="创建时间" width="140">
              <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- 学习记录 -->
        <el-tab-pane label="学习记录" name="learning">
          <el-table :data="learning.list" v-loading="learning.loading" stripe size="small">
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="question_preview" label="题目预览" show-overflow-tooltip />
            <el-table-column label="结果" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_correct ? 'success' : 'danger'" size="small">
                  {{ row.is_correct ? '正确' : '错误' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="用时(秒)" width="80">
              <template #default="{ row }">{{ row.time_spent ?? '—' }}</template>
            </el-table-column>
            <el-table-column label="练习时间" width="140">
              <template #default="{ row }">{{ formatTime(row.attempt_date) }}</template>
            </el-table-column>
          </el-table>
          <el-pagination
            v-model:current-page="learning.page"
            :total="learning.total"
            :page-size="10"
            layout="slot, prev, pager, next"
            style="margin-top:8px;justify-content:flex-end"
            @current-change="loadLearning"
          >
            <span class="pagination-total">共计 {{ learning.total }}</span>
          </el-pagination>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <el-dialog v-model="mistakeDialogVisible" :title="editingMistake ? '编辑错题' : '新增错题'" width="720px">
      <el-form :model="mistakeForm" label-width="90px">
        <el-form-item label="题目">
          <el-input v-model="mistakeForm.question" type="textarea" :rows="4" />
        </el-form-item>
        <el-form-item label="正确答案">
          <el-input v-model="mistakeForm.correct_answer" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="错误答案">
          <el-input v-model="mistakeForm.user_wrong_answer" />
        </el-form-item>
        <el-form-item label="解析">
          <el-input v-model="mistakeForm.analysis" type="textarea" :rows="3" />
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="难度">
              <el-select v-model="mistakeForm.difficulty" style="width:100%">
                <el-option :value="1" label="简单" />
                <el-option :value="2" label="较简单" />
                <el-option :value="3" label="中等" />
                <el-option :value="4" label="较难" />
                <el-option :value="5" label="困难" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="来源">
              <el-input v-model="mistakeForm.source" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="标签">
          <el-select v-model="mistakeForm.tags" multiple filterable allow-create default-first-option style="width:100%">
            <el-option v-for="tag in tagOptions" :key="tag.id" :label="tag.name" :value="tag.name" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="mistakeDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="mistakeSaving" @click="handleSaveMistake">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="tagDialogVisible" :title="editingTag ? '编辑标签' : '新增标签'" width="520px">
      <el-form :model="tagForm" label-width="90px">
        <el-form-item label="标签名">
          <el-input v-model="tagForm.name" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="tagForm.type" style="width:100%">
            <el-option label="custom" value="custom" />
            <el-option label="question_type" value="question_type" />
            <el-option label="error_reason" value="error_reason" />
          </el-select>
        </el-form-item>
        <el-form-item label="父标签">
          <el-select v-model="tagForm.parent_id" clearable style="width:100%">
            <el-option v-for="parent in parentTagOptions" :key="parent.id" :label="parent.name" :value="parent.id" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="tagDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="tagSaving" @click="handleSaveTag">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api'
import { UserFilled } from '@element-plus/icons-vue'

const route = useRoute()
const userId = route.params.id
const loading = ref(false)
const activeTab = ref(route.query.tab || 'mistakes')
const userInfo = ref(null)
const userStats = ref({})

/* ---- 统计指标 key 必须与后端 stats 字段完全对应 ---- */
const statItems = [
  { key: 'total_mistakes', label: '错题数' },
  { key: 'total_records', label: '练习次数' },
  { key: 'accuracy_rate', label: '正确率(%)' },
  { key: 'total_api_configs', label: 'API 配置数' }
]

const mistakes = ref({ list: [], total: 0, page: 1, loading: false })
const mistakeFilters = ref({ keyword: '', difficulty: undefined })
const apiConfigs = ref({ list: [], loading: false })
const learning = ref({ list: [], total: 0, page: 1, loading: false })
const tagOptions = ref([])

const mistakeDialogVisible = ref(false)
const editingMistake = ref(null)
const mistakeSaving = ref(false)
const mistakeForm = ref({
  question: '',
  correct_answer: '',
  user_wrong_answer: '',
  analysis: '',
  difficulty: 3,
  source: 'admin',
  tags: []
})


const formatTime = (t) => t ? new Date(t).toLocaleString('zh-CN', { hour12: false }) : '—'

/* ---- 难度映射 ---- */
const difficultyLabel = (d) => ['', '简单', '较简单', '中等', '较难', '困难'][d] || '未知'
const difficultyType = (d) => {
  if (d <= 2) return 'success'
  if (d === 3) return 'warning'
  return 'danger'
}

/* ---- 加载用户基本信息 + 统计（对接后端 /details 接口） ---- */
const loadDetails = async () => {
  loading.value = true
  try {
    const res = await adminApi.getUserDetails(userId)
    if (res.success) {
      userInfo.value = res.user || {}
      userStats.value = res.stats || {}
    }
  } finally {
    loading.value = false
  }
}

/* ---- 加载错题列表（对接后端 /mistakes 接口） ---- */
const loadMistakes = async () => {
  mistakes.value.loading = true
  try {
    const res = await adminApi.getUserMistakes(userId, {
      page: mistakes.value.page,
      page_size: 10,
      keyword: mistakeFilters.value.keyword || undefined,
      difficulty: mistakeFilters.value.difficulty || undefined,
    })
    if (res.success) {
      mistakes.value.list = [...(res.mistakes || [])].sort((a, b) => a.id - b.id)
      mistakes.value.total = res.total || 0
    }
  } finally {
    mistakes.value.loading = false
  }
}

const loadTags = async () => {
  const res = await adminApi.getUserTags(userId)
  if (res.success) {
    tagOptions.value = res.tags || []
  }
}

/* ---- 加载 API 配置（对接后端 /api-configs 接口） ---- */
const loadApiConfigs = async () => {
  apiConfigs.value.loading = true
  try {
    const res = await adminApi.getUserApiConfigs(userId)
    if (res.success) {
      apiConfigs.value.list = [...(res.api_configs || [])].sort((a, b) => a.id - b.id)
    }
  } finally {
    apiConfigs.value.loading = false
  }
}

/* ---- 加载学习记录（对接后端 /learning 接口） ---- */
const loadLearning = async () => {
  learning.value.loading = true
  try {
    const res = await adminApi.getUserLearning(userId, {
      page: learning.value.page,
      page_size: 10
    })
    if (res.success) {
      learning.value.list = [...(res.records || [])].sort((a, b) => a.id - b.id)
      learning.value.total = res.total || 0
    }
  } finally {
    learning.value.loading = false
  }
}

const onTabChange = (tab) => {
  if (tab === 'mistakes' && !mistakes.value.list.length) loadMistakes()
  if (tab === 'apiConfigs' && !apiConfigs.value.list.length) loadApiConfigs()
  if (tab === 'learning' && !learning.value.list.length) loadLearning()
}

const resetMistakeForm = () => {
  mistakeForm.value = {
    question: '',
    correct_answer: '',
    user_wrong_answer: '',
    analysis: '',
    difficulty: 3,
    source: 'admin',
    tags: []
  }
}

const openMistakeDialog = async (row = null) => {
  editingMistake.value = row
  if (row) {
    let res
    try {
      res = await adminApi.getUserMistakeDetail(userId, row.id)
    } catch (error) {
      ElMessage.error(error?.response?.data?.error || '获取错题详情失败')
      return
    }
    if (res.success) {
      mistakeForm.value = {
        question: res.mistake.question || '',
        correct_answer: res.mistake.correct_answer || '',
        user_wrong_answer: res.mistake.user_wrong_answer || '',
        analysis: res.mistake.analysis || '',
        difficulty: res.mistake.difficulty || 3,
        source: res.mistake.source || 'admin',
        tags: res.mistake.tags || []
      }
    }
  } else {
    resetMistakeForm()
  }
  if (!tagOptions.value.length) {
    await loadTags()
  }
  mistakeDialogVisible.value = true
}

const handleSaveMistake = async () => {
  if (!mistakeForm.value.question || !mistakeForm.value.correct_answer) {
    ElMessage.warning('题目和正确答案不能为空')
    return
  }
  mistakeSaving.value = true
  try {
    const payload = { ...mistakeForm.value }
    const res = editingMistake.value
      ? await adminApi.updateUserMistake(userId, editingMistake.value.id, payload)
      : await adminApi.createUserMistake(userId, payload)
    if (res.success) {
      ElMessage.success(editingMistake.value ? '错题更新成功' : '错题创建成功')
      mistakeDialogVisible.value = false
      await loadMistakes()
    } else {
      ElMessage.error(res.error || '保存失败')
    }
  } finally {
    mistakeSaving.value = false
  }
}

const handleDeleteMistake = async (mistakeId) => {
  const res = await adminApi.deleteUserMistake(userId, mistakeId)
  if (res.success) {
    ElMessage.success('错题删除成功')
    await loadMistakes()
  } else {
    ElMessage.error(res.error || '删除失败')
  }
}

onMounted(async () => {
  await loadDetails()
  await loadMistakes()
  await loadTags()
  if (activeTab.value === 'learning') {
    await loadLearning()
  }
})
</script>

<style scoped>
.admin-user-detail { padding: 4px 0; }
.info-card { border-radius: 8px; margin-bottom: 0; }
.mini-stat { text-align: center; background: #f4f6fb; border-radius: 8px; padding: 10px 0; }
.mini-val { font-size: 20px; font-weight: 700; color: #409EFF; }
.mini-label { font-size: 12px; color: #909399; margin-top: 2px; }
.tab-toolbar { display: flex; gap: 10px; align-items: center; margin-bottom: 12px; }
.pagination-total { margin-right: auto; color: #606266; font-size: 13px; }
</style>

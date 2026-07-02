<template>
  <div class="admin-page">
    <div class="page-header">
      <div class="page-header-main">
        <h2 class="page-title">系统设置管理</h2>
        <p class="page-desc">统一维护默认权重与用户接口配置</p>
      </div>
      <div class="page-header-note">
        <span class="note-badge">管理员面板</span>
        <p>默认权重影响全站推荐</p>
      </div>
    </div>

    <el-row :gutter="16" class="stat-row">
      <el-col :span="6" v-for="item in statCards" :key="item.key">
        <el-card shadow="never" class="stat-card">
          <div class="stat-card-inner">
            <div class="stat-label">{{ item.label }}</div>
            <div class="stat-value">{{ stats[item.key] ?? 0 }}</div>
            <div class="stat-foot">实时统计</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card shadow="never" class="panel-card api-panel">
      <template #header>
        <div class="card-header-line api-header-line">
          <div>
            <div class="section-title">用户 API 配置管理</div>
          </div>
          <div class="api-header-actions">
            <div class="api-filter-bar">
              <el-input
                v-model="apiKeyword"
                placeholder="搜索账号 / 昵称 / 邮箱"
                clearable
                style="width: 220px"
                @clear="loadApiConfigs"
                @keyup.enter="loadApiConfigs"
              />
              <el-select v-model="apiProviderType" clearable placeholder="服务类型" style="width: 140px" @change="loadApiConfigs">
                <el-option label="OCR" value="ocr" />
                <el-option label="AI" value="ai" />
                <el-option label="OSS" value="oss" />
              </el-select>
              <el-button @click="loadApiConfigs">查询</el-button>
              <el-button type="primary" @click="openApiDialog()">新增配置</el-button>
            </div>
          </div>
        </div>
      </template>

      <el-table :data="apiConfigs" stripe v-loading="apiLoading">
        <el-table-column label="用户" min-width="180">
          <template #default="{ row }">
            <div class="user-cell">
              <div class="user-name">{{ row.nickname || row.username }}</div>
              <div class="user-meta">{{ row.email || row.username }}</div>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="config_name" label="配置名" min-width="140" />
        <el-table-column prop="provider_type" label="类型" width="90" />
        <el-table-column prop="provider_label" label="服务商" width="160" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'info'" size="small">{{ row.is_active ? '启用中' : '未启用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="配置摘要" min-width="260">
          <template #default="{ row }">
            <div class="config-summary">
              <div v-for="(value, key) in row.config_data" :key="key" class="config-summary-item">
                <span class="summary-key">{{ getFieldLabel(row.provider, key) }}</span>
                <span class="summary-value">{{ value }}</span>
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="250" fixed="right">
          <template #default="{ row }">
            <div class="api-actions">
              <el-button size="small" @click="openApiDialog(row)">编辑</el-button>
              <el-button
                v-if="!row.is_active"
                size="small"
                type="success"
                plain
                @click="handleApiActivate(row)"
              >启用</el-button>
              <el-button
                v-else
                size="small"
                type="warning"
                plain
                @click="handleApiDeactivate(row)"
              >停用</el-button>
              <el-popconfirm title="确定删除该 API 配置？" @confirm="handleApiDelete(row)">
                <template #reference>
                  <el-button size="small" type="danger" plain>删除</el-button>
                </template>
              </el-popconfirm>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <div class="settings-grid">
      <el-card shadow="never" class="panel-card weight-card">
        <template #header>
          <div class="card-header-line">
            <div>
              <div class="section-title">推荐权重</div>
            </div>
            <el-button type="primary" size="small" :loading="weightSaving" @click="saveWeights">保存</el-button>
          </div>
        </template>
        <div class="weight-list">
          <div v-for="item in weightItems" :key="item.key" class="weight-item">
            <div class="weight-item-top">
              <div class="weight-label">{{ item.label }}</div>
            </div>
            <el-slider v-model="weights[item.key]" :min="0" :max="1" :step="0.05" show-input />
          </div>
        </div>
      </el-card>
    </div>

    <el-dialog v-model="apiDialogVisible" :title="apiDialogTitle" width="620px">
      <el-form :model="apiForm" label-width="90px">
        <el-form-item label="用户">
          <el-select v-model="apiForm.user_id" filterable placeholder="选择用户" style="width: 100%" :disabled="!!apiForm.id">
            <el-option
              v-for="user in userOptions"
              :key="user.id"
              :label="`${user.nickname || user.username}（${user.username}）`"
              :value="user.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="配置名称">
          <el-input v-model="apiForm.config_name" />
        </el-form-item>
        <el-form-item label="服务商">
          <el-select v-model="apiForm.provider" style="width: 100%" :disabled="!!apiForm.id" @change="handleProviderChange">
            <el-option
              v-for="item in providerEntries"
              :key="item.value"
              :label="item.label"
              :value="item.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          v-for="field in currentProviderFields"
          :key="field.key"
          :label="field.label"
        >
          <el-input v-model="apiForm.config_data[field.key]" :placeholder="field.placeholder || ''" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="apiDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="apiSaving" @click="handleSaveApi">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api'

const loading = ref(false)
const stats = ref({})
const providers = ref([])
const weightSaving = ref(false)
const apiLoading = ref(false)
const apiSaving = ref(false)
const apiDialogVisible = ref(false)
const apiDialogTitle = ref('编辑用户 API 配置')
const weights = reactive({
  knowledge_frequency: 0.25,
  error_severity: 0.2,
  review_interval: 0.25,
  question_repetition: 0.15,
  mastery_level: 0.15,
})
const weightItems = [
  { key: 'knowledge_frequency', label: '知识点频率' },
  { key: 'error_severity', label: '错误严重度' },
  { key: 'review_interval', label: '复习间隔' },
  { key: 'question_repetition', label: '重复出现率' },
  { key: 'mastery_level', label: '掌握程度' },
]
const apiConfigs = ref([])
const apiKeyword = ref('')
const apiProviderType = ref('')
const providerFields = ref({})
const userOptions = ref([])
const apiForm = ref({
  id: null,
  user_id: null,
  config_name: '',
  provider: '',
  config_data: {},
})
const statCards = [
  { key: 'api_total', label: 'API配置总数' },
  { key: 'api_active', label: '启用配置数' },
  { key: 'tag_total', label: '标签总数' },
  { key: 'system_tag_total', label: '系统标签数' },
]

const providerEntries = computed(() => Object.entries(providerFields.value || {}).map(([value, item]) => ({
  value,
  label: item.label,
})))

const currentProviderFields = computed(() => {
  const provider = apiForm.value.provider
  return providerFields.value?.[provider]?.fields || []
})

const loadData = async () => {
  loading.value = true
  try {
    const [overviewRes, weightRes, providerFieldRes, usersRes] = await Promise.all([
      adminApi.getSystemSettings(),
      adminApi.getSystemWeightSettings(),
      adminApi.getApiProviderFields(),
      adminApi.listUsers({ page: 1, page_size: 200 }),
    ])
    if (overviewRes.success) {
      stats.value = overviewRes.stats || {}
      providers.value = overviewRes.providers || []
    }
    if (weightRes.success) {
      Object.assign(weights, weightRes.weights || {})
    }
    if (providerFieldRes.success) {
      providerFields.value = providerFieldRes.provider_fields || {}
    }
    if (usersRes.success) {
      userOptions.value = usersRes.users || []
    }
    await loadApiConfigs()
  } finally {
    loading.value = false
  }
}

const saveWeights = async () => {
  weightSaving.value = true
  try {
    const res = await adminApi.saveSystemWeightSettings({ ...weights })
    if (res.success) ElMessage.success('推荐权重已保存')
  } finally {
    weightSaving.value = false
  }
}

const loadApiConfigs = async () => {
  apiLoading.value = true
  try {
    const res = await adminApi.getAllUserApiConfigs({
      keyword: apiKeyword.value || undefined,
      provider_type: apiProviderType.value || undefined,
    })
    if (res.success) {
      apiConfigs.value = res.items || []
    }
  } finally {
    apiLoading.value = false
  }
}

const getFieldLabel = (provider, key) => {
  const fields = providerFields.value?.[provider]?.fields || []
  const field = fields.find(item => item.key === key)
  return field?.label || key
}

const handleProviderChange = (provider) => {
  const fields = providerFields.value?.[provider]?.fields || []
  const data = {}
  fields.forEach(field => {
    data[field.key] = field.default || ''
  })
  apiForm.value.config_data = data
}

const openApiDialog = (row = null) => {
  apiDialogTitle.value = row ? '编辑用户 API 配置' : '新增用户 API 配置'
  apiForm.value = row
    ? {
        id: row.id,
        user_id: row.user_id,
        config_name: row.config_name,
        provider: row.provider,
        config_data: { ...(row.raw_config_data || row.config_data || {}) },
      }
    : {
        id: null,
        user_id: null,
        config_name: '',
        provider: '',
        config_data: {},
      }
  apiDialogVisible.value = true
}

const handleSaveApi = async () => {
  apiSaving.value = true
  try {
    const payload = {
      config_name: apiForm.value.config_name,
      provider: apiForm.value.provider,
      config_data: apiForm.value.config_data,
    }
    const res = apiForm.value.id
      ? await adminApi.updateUserApiConfig(apiForm.value.user_id, apiForm.value.id, payload)
      : await adminApi.createUserApiConfig(apiForm.value.user_id, payload)
    if (res.success) {
      ElMessage.success(apiForm.value.id ? '用户 API 配置已更新' : '用户 API 配置已创建')
      apiDialogVisible.value = false
      loadApiConfigs()
    }
  } finally {
    apiSaving.value = false
  }
}

const handleApiActivate = async (row) => {
  const res = await adminApi.activateUserApiConfig(row.user_id, row.id)
  if (res.success) {
    ElMessage.success('已启用该配置')
    loadApiConfigs()
  }
}

const handleApiDeactivate = async (row) => {
  const res = await adminApi.deactivateUserApiConfig(row.user_id, row.id)
  if (res.success) {
    ElMessage.success('已停用该配置')
    loadApiConfigs()
  }
}

const handleApiDelete = async (row) => {
  const res = await adminApi.deleteUserApiConfig(row.user_id, row.id)
  if (res.success) {
    ElMessage.success('用户 API 配置已删除')
    loadApiConfigs()
  }
}

onMounted(loadData)
</script>

<style scoped>
.admin-page { padding: 8px 0 20px; }
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}
.page-header-main { max-width: 620px; }
.page-title { margin: 0; font-size: 22px; font-weight: 700; color: #1f2329; }
.page-desc { margin: 8px 0 0; color: #6b7280; line-height: 1.6; }
.page-header-note {
  min-width: 220px;
  padding: 14px 16px;
  border: 1px solid #ebeef5;
  border-radius: 16px;
  background: linear-gradient(135deg, #ffffff 0%, #f7f8fa 100%);
}
.page-header-note p { margin: 10px 0 0; color: #909399; font-size: 13px; }
.note-badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border-radius: 999px;
  background: #f4f4f5;
  color: #606266;
  font-size: 12px;
}
.stat-row { margin-bottom: 18px; }
.stat-card {
  border-radius: 18px;
  border: 1px solid #ebeef5;
  background: linear-gradient(180deg, #ffffff 0%, #f7f8fa 100%);
}
.stat-card-inner { display: flex; flex-direction: column; gap: 8px; }
.stat-label { color: #909399; font-size: 13px; }
.stat-value { font-size: 32px; font-weight: 700; color: #303133; line-height: 1; }
.stat-foot { color: #c0c4cc; font-size: 12px; }
.settings-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 16px;
  align-items: start;
}
.panel-card {
  border-radius: 18px;
  border: 1px solid #ebeef5;
  box-shadow: 0 10px 24px rgba(31, 35, 41, 0.05);
}
.section-title { font-size: 16px; font-weight: 700; color: #303133; }
.section-subtitle { margin-top: 4px; font-size: 12px; color: #909399; }
.section-count {
  padding: 6px 10px;
  border-radius: 999px;
  background: #f4f4f5;
  color: #606266;
  font-size: 12px;
}
.card-header-line { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.providers-card :deep(.el-table th),
.api-panel :deep(.el-table th) {
  background: #f8f9fb;
  color: #606266;
}
.weight-card { width: 100%; }
.weight-list { display: grid; gap: 12px; }
.weight-item {
  padding: 8px 0 4px;
  border: 0;
  border-radius: 0;
  background: transparent;
}
.weight-item-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 6px;
}
.weight-label { color: #606266; font-weight: 600; }
.weight-item :deep(.el-slider) {
  --el-slider-runway-size: 8px;
  --el-slider-button-size: 18px;
}
.weight-item :deep(.el-slider__runway.show-input) {
  margin-right: 150px;
}
.weight-item :deep(.el-input-number) {
  width: 120px;
}
.api-panel { margin-top: 18px; }
.api-header-line { align-items: flex-start; gap: 16px; flex-wrap: wrap; }
.api-header-actions { flex: 1; display: flex; justify-content: flex-end; }
.api-filter-bar { display: flex; gap: 10px; flex-wrap: wrap; justify-content: flex-end; }
.user-cell { display: flex; flex-direction: column; gap: 4px; }
.user-name { color: #303133; font-weight: 600; }
.user-meta { color: #909399; font-size: 12px; }
.config-summary { display: grid; gap: 6px; }
.config-summary-item { display: flex; gap: 8px; align-items: center; }
.summary-key { color: #909399; min-width: 84px; }
.summary-value { color: #303133; word-break: break-all; }
.api-actions { display: flex; gap: 8px; flex-wrap: wrap; }

@media (max-width: 1200px) {
  .settings-grid { grid-template-columns: 1fr; }
}

@media (max-width: 768px) {
  .page-header { flex-direction: column; }
  .page-header-note { width: 100%; }
  .api-header-actions { width: 100%; justify-content: flex-start; }
  .api-filter-bar { justify-content: flex-start; }
}
</style>
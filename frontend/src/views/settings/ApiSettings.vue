<template>
  <div class="api-settings">
    <!-- 页面标题区 -->
    <div class="page-header">
      <div>
        <h2>API 密钥管理</h2>
        <p class="subtitle">配置 OCR 文字识别和 AI 智能分析所需的 API 密钥，无需修改代码</p>
      </div>
      <el-button type="primary" @click="openCreateDialog()">
        <el-icon><Plus /></el-icon>
        添加配置
      </el-button>
    </div>

    <!-- OCR 服务配置 -->
    <el-card shadow="hover" class="section-card">
      <template #header>
        <div class="section-header">
          <div class="section-title">
            <el-icon class="section-icon" color="#409EFF"><Document /></el-icon>
            <span>OCR 文字识别服务</span>
          </div>
          <div class="section-controls">
            <el-tag type="info" size="small">用于识别错题图片中的文字</el-tag>
            <el-switch
              v-if="ocrConfigs.length > 0"
              :model-value="isServiceEnabled('ocr')"
              @change="(val) => handleToggleService('ocr', val)"
              active-text="开启"
              inactive-text="关闭"
              inline-prompt
              style="margin-left: 12px"
            />
          </div>
        </div>
        <!-- 快速切换当前使用的 OCR 配置 -->
        <div v-if="ocrConfigs.length > 1" class="quick-switch">
          <span class="quick-switch-label">当前使用：</span>
          <el-select
            :model-value="getActiveConfigId('ocr')"
            @change="(id) => handleQuickSwitch(id)"
            placeholder="未选择"
            size="small"
            style="width: 220px"
          >
            <el-option
              v-for="c in ocrConfigs"
              :key="c.id"
              :label="c.config_name + ' (' + c.provider_label + ')'"
              :value="c.id"
            />
          </el-select>
        </div>
      </template>

      <div v-if="ocrConfigs.length === 0" class="empty-state">
        <el-empty description="暂未配置 OCR 服务">
          <el-button type="primary" @click="openCreateDialog('ocr')">
            <el-icon><Plus /></el-icon>
            添加 OCR 配置
          </el-button>
        </el-empty>
      </div>

      <div v-else class="config-list">
        <div
          v-for="config in ocrConfigs"
          :key="config.id"
          class="config-card"
          :class="{ active: config.is_active }"
        >
          <div class="config-card-header">
            <div class="config-info">
              <span class="config-name">{{ config.config_name }}</span>
              <el-tag size="small" :type="config.is_active ? 'success' : 'info'">
                {{ config.provider_label }}
              </el-tag>
              <el-tag v-if="config.is_active" size="small" type="success" effect="dark">
                当前使用
              </el-tag>
              <el-tag v-if="config.is_valid === true" size="small" type="success">已验证</el-tag>
              <el-tag v-else-if="config.is_valid === false" size="small" type="danger">验证失败</el-tag>
            </div>
            <div class="config-actions">
              <el-button
                v-if="!config.is_active"
                type="success"
                size="small"
                plain
                @click="handleActivate(config)"
              >
                启用
              </el-button>
              <el-button
                v-if="config.is_active"
                type="warning"
                size="small"
                plain
                @click="handleDeactivate(config)"
              >
                停用
              </el-button>
              <el-button size="small" plain @click="openEditDialog(config)">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-popconfirm
                title="确定删除此配置？"
                confirm-button-text="删除"
                cancel-button-text="取消"
                @confirm="handleDelete(config)"
              >
                <template #reference>
                  <el-button size="small" type="danger" plain>
                    <el-icon><Delete /></el-icon>
                    删除
                  </el-button>
                </template>
              </el-popconfirm>
            </div>
          </div>
          <div class="config-card-body">
            <div
              v-for="(value, key) in config.config_data"
              :key="key"
              class="config-field"
            >
              <span class="field-label">{{ getFieldLabel(config.provider, key) }}：</span>
              <span class="field-value">{{ value }}</span>
            </div>
            <div class="config-meta" v-if="config.created_at">
              <span>创建于 {{ formatDate(config.created_at) }}</span>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- AI 服务配置 -->
    <el-card shadow="hover" class="section-card">
      <template #header>
        <div class="section-header">
          <div class="section-title">
            <el-icon class="section-icon" color="#E6A23C"><MagicStick /></el-icon>
            <span>AI 智能分析服务</span>
          </div>
          <div class="section-controls">
            <el-tag type="info" size="small">用于题目解析、学习建议生成</el-tag>
            <el-switch
              v-if="aiConfigs.length > 0"
              :model-value="isServiceEnabled('ai')"
              @change="(val) => handleToggleService('ai', val)"
              active-text="开启"
              inactive-text="关闭"
              inline-prompt
              style="margin-left: 12px"
            />
          </div>
        </div>
        <!-- 快速切换当前使用的 AI 配置 -->
        <div v-if="aiConfigs.length > 1" class="quick-switch">
          <span class="quick-switch-label">当前使用：</span>
          <el-select
            :model-value="getActiveConfigId('ai')"
            @change="(id) => handleQuickSwitch(id)"
            placeholder="未选择"
            size="small"
            style="width: 220px"
          >
            <el-option
              v-for="c in aiConfigs"
              :key="c.id"
              :label="c.config_name + ' (' + c.provider_label + ')'"
              :value="c.id"
            />
          </el-select>
        </div>
      </template>

      <div v-if="aiConfigs.length === 0" class="empty-state">
        <el-empty description="暂未配置 AI 服务">
          <el-button type="primary" @click="openCreateDialog('ai')">
            <el-icon><Plus /></el-icon>
            添加 AI 配置
          </el-button>
        </el-empty>
      </div>

      <div v-else class="config-list">
        <div
          v-for="config in aiConfigs"
          :key="config.id"
          class="config-card"
          :class="{ active: config.is_active }"
        >
          <div class="config-card-header">
            <div class="config-info">
              <span class="config-name">{{ config.config_name }}</span>
              <el-tag size="small" :type="config.is_active ? 'success' : 'info'">
                {{ config.provider_label }}
              </el-tag>
              <el-tag v-if="config.is_active" size="small" type="success" effect="dark">
                当前使用
              </el-tag>
              <el-tag v-if="config.is_valid === true" size="small" type="success">已验证</el-tag>
              <el-tag v-else-if="config.is_valid === false" size="small" type="danger">验证失败</el-tag>
            </div>
            <div class="config-actions">
              <el-button
                v-if="!config.is_active"
                type="success"
                size="small"
                plain
                @click="handleActivate(config)"
              >
                启用
              </el-button>
              <el-button
                v-if="config.is_active"
                type="warning"
                size="small"
                plain
                @click="handleDeactivate(config)"
              >
                停用
              </el-button>
              <el-button size="small" plain @click="openEditDialog(config)">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-popconfirm
                title="确定删除此配置？"
                confirm-button-text="删除"
                cancel-button-text="取消"
                @confirm="handleDelete(config)"
              >
                <template #reference>
                  <el-button size="small" type="danger" plain>
                    <el-icon><Delete /></el-icon>
                    删除
                  </el-button>
                </template>
              </el-popconfirm>
            </div>
          </div>
          <div class="config-card-body">
            <div
              v-for="(value, key) in config.config_data"
              :key="key"
              class="config-field"
            >
              <span class="field-label">{{ getFieldLabel(config.provider, key) }}：</span>
              <span class="field-value">{{ value }}</span>
            </div>
            <div class="config-meta" v-if="config.created_at">
              <span>创建于 {{ formatDate(config.created_at) }}</span>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- OSS 存储配置 -->
    <el-card shadow="hover" class="section-card">
      <template #header>
        <div class="section-header">
          <div class="section-title">
            <el-icon class="section-icon" color="#67C23A"><Upload /></el-icon>
            <span>OSS 对象存储服务</span>
          </div>
          <div class="section-controls">
            <el-tag type="info" size="small">用于错题图片云端存储</el-tag>
            <el-switch
              v-if="ossConfigs.length > 0"
              :model-value="isServiceEnabled('oss')"
              @change="(val) => handleToggleService('oss', val)"
              active-text="开启"
              inactive-text="关闭"
              inline-prompt
              style="margin-left: 12px"
            />
          </div>
        </div>
        <!-- 快速切换当前使用的 OSS 配置 -->
        <div v-if="ossConfigs.length > 1" class="quick-switch">
          <span class="quick-switch-label">当前使用：</span>
          <el-select
            :model-value="getActiveConfigId('oss')"
            @change="(id) => handleQuickSwitch(id)"
            placeholder="未选择"
            size="small"
            style="width: 220px"
          >
            <el-option
              v-for="c in ossConfigs"
              :key="c.id"
              :label="c.config_name + ' (' + c.provider_label + ')'"
              :value="c.id"
            />
          </el-select>
        </div>
      </template>

      <div v-if="ossConfigs.length === 0" class="empty-state">
        <el-empty description="暂未配置 OSS 服务">
          <el-button type="primary" @click="openCreateDialog('oss')">
            <el-icon><Plus /></el-icon>
            添加 OSS 配置
          </el-button>
        </el-empty>
      </div>
      <div v-else class="config-list">
        <div
          v-for="config in ossConfigs"
          :key="config.id"
          class="config-card"
          :class="{ active: config.is_active }"
        >
          <div class="config-card-header">
            <div class="config-info">
              <el-tag :type="config.is_active ? 'success' : 'info'" size="small" effect="dark">
                {{ config.is_active ? '已激活' : '未激活' }}
              </el-tag>
              <span class="config-name">{{ config.config_name }}</span>
              <el-tag size="small" type="success">{{ getProviderLabel(config.provider) }}</el-tag>
            </div>
            <div class="config-actions">
              <el-button
                v-if="!config.is_active" size="small" type="success"
                plain
                @click="handleActivate(config)"
              >
                启用
              </el-button>
              <el-button
                v-if="config.is_active" size="small" type="warning"
                plain
                @click="handleDeactivate(config)"
              >
                停用
              </el-button>
              <el-button size="small" plain @click="openEditDialog(config)">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-popconfirm
                title="确定删除此配置？" confirm-button-text="删除"
                cancel-button-text="取消" @confirm="handleDelete(config)"
              >
                <template #reference>
                  <el-button size="small" type="danger" plain>
                    <el-icon><Delete /></el-icon>
                    删除
                  </el-button>
                </template>
              </el-popconfirm>
            </div>
          </div>
          <div class="config-card-body">
            <div
              v-for="(value, key) in config.config_data"
              :key="key"
              class="config-field"
            >
              <span class="field-label">{{ getFieldLabel(config.provider, key) }}：</span>
              <span class="field-value">{{ value }}</span>
            </div>
            <div class="config-meta" v-if="config.created_at">
              <span>创建于 {{ formatDate(config.created_at) }}</span>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 使用说明 -->
    <el-card shadow="hover" class="section-card tips-card">
      <template #header>
        <div class="section-header">
          <div class="section-title">
            <el-icon class="section-icon" color="#909399"><InfoFilled /></el-icon>
            <span>使用说明</span>
          </div>
        </div>
      </template>
      <div class="tips-content">
        <el-row :gutter="24">
          <el-col :span="8" :md="8" :sm="24" :xs="24">
            <div class="tip-item">
              <div class="tip-step">1</div>
              <h4>获取 API 密钥</h4>
              <p>前往对应平台注册账号并获取 API 密钥：</p>
              <ul>
                <li><a href="https://console.bce.baidu.com/" target="_blank">百度智能云</a> - OCR 文字识别</li>
                <li><a href="https://www.aliyun.com/" target="_blank">阿里云</a> - OCR 文字识别</li>
                <li><a href="https://console.volcengine.com/" target="_blank">火山引擎</a> - 豆包 AI</li>
              </ul>
            </div>
          </el-col>
          <el-col :span="8" :md="8" :sm="24" :xs="24">
            <div class="tip-item">
              <div class="tip-step">2</div>
              <h4>添加配置</h4>
              <p>点击“添加配置”按钮，输入自定义名称并填写对应的 API 密钥信息。</p>
              <p>同一类型可创建多个配置，随时切换使用。</p>
            </div>
          </el-col>
          <el-col :span="8" :md="8" :sm="24" :xs="24">
            <div class="tip-item">
              <div class="tip-step">3</div>
              <h4>启用使用</h4>
              <p>每种服务类型（OCR / AI）一次只能启用一个配置。</p>
              <p>点击"启用"按钮即可切换当前使用的配置。</p>
            </div>
          </el-col>
        </el-row>
      </div>
    </el-card>

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑 API 配置' : '添加 API 配置'"
      width="560px"
      :close-on-click-modal="false"
    >
      <el-form
        ref="formRef"
        :model="dialogForm"
        :rules="formRules"
        label-width="120px"
      >
        <el-form-item label="配置名称" prop="config_name">
          <el-input
            v-model="dialogForm.config_name"
            placeholder="自定义一个名称，如：我的百度OCR"
            maxlength="50"
            show-word-limit
          />
        </el-form-item>

        <el-form-item label="服务提供商" prop="provider" v-if="!isEdit">
          <el-select
            v-model="dialogForm.provider"
            placeholder="请选择服务提供商"
            style="width: 100%"
            @change="handleProviderChange"
          >
            <el-option-group
              v-for="(group, groupKey) in providerGroups"
              :key="groupKey"
              :label="group.label"
            >
              <el-option
                v-for="item in group.providers"
                :key="item.key"
                :label="item.label"
                :value="item.key"
              >
                <span>{{ item.label }}</span>
              </el-option>
            </el-option-group>
          </el-select>
        </el-form-item>

        <el-form-item v-if="isEdit" label="服务提供商">
          <el-tag>{{ getProviderLabel(dialogForm.provider) }}</el-tag>
        </el-form-item>

        <!-- 动态密钥字段 -->
        <template v-if="currentFields.length > 0">
          <el-divider content-position="left">
            <el-icon><Key /></el-icon>
            API 密钥信息
          </el-divider>

          <el-form-item
            v-for="field in currentFields"
            :key="field.key"
            :label="field.label"
            :prop="'config_data.' + field.key"
            :rules="field.required ? [{ required: true, message: `${field.label}不能为空`, trigger: 'blur' }] : []"
          >
            <el-input
              v-model="dialogForm.config_data[field.key]"
              :placeholder="field.placeholder || `请输入${field.label}`"
              :type="field.key.includes('secret') || field.key.includes('key') ? 'password' : 'text'"
              :show-password="field.key.includes('secret') || field.key.includes('key')"
            />
          </el-form-item>
        </template>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit" :loading="submitting">
          {{ isEdit ? '保存修改' : '创建配置' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Plus, Document, MagicStick, InfoFilled,
  Edit, Delete, Key, Upload
} from '@element-plus/icons-vue'
import { configApi } from '@/api'

// =====================================================
// 状态
// =====================================================
const allConfigs = ref([])
const providerFields = ref({})
const loading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitting = ref(false)
const formRef = ref(null)

const dialogForm = reactive({
  id: null,
  config_name: '',
  provider: '',
  config_data: {}
})

const formRules = {
  config_name: [{ required: true, message: '请输入配置名称', trigger: 'blur' }],
  provider: [{ required: true, message: '请选择服务提供商', trigger: 'change' }]
}

// =====================================================
// 计算属性
// =====================================================
const ocrConfigs = computed(() => allConfigs.value.filter(c => c.provider_type === 'ocr'))
const aiConfigs = computed(() => allConfigs.value.filter(c => c.provider_type === 'ai'))
const ossConfigs = computed(() => allConfigs.value.filter(c => c.provider_type === 'oss'))

const providerGroups = computed(() => {
  const groups = {
    ocr: { label: 'OCR 文字识别', providers: [] },
    ai: { label: 'AI 智能分析', providers: [] },
    oss: { label: 'OSS 对象存储', providers: [] }
  }
  for (const [key, info] of Object.entries(providerFields.value)) {
    groups[info.provider_type]?.providers.push({
      key,
      label: info.label
    })
  }
  return groups
})

const currentFields = computed(() => {
  const provider = dialogForm.provider
  if (!provider || !providerFields.value[provider]) return []
  return providerFields.value[provider].fields || []
})

// =====================================================
// 方法
// =====================================================
const loadConfigs = async () => {
  loading.value = true
  try {
    const res = await configApi.getApiConfigs()
    if (res.success) {
      allConfigs.value = res.configs || []
      providerFields.value = res.provider_fields || {}
    }
  } catch (error) {
    console.error('加载配置失败:', error)
    ElMessage.error('加载配置失败')
  } finally {
    loading.value = false
  }
}

const openCreateDialog = (defaultType) => {
  isEdit.value = false
  dialogForm.id = null
  dialogForm.config_name = ''
  dialogForm.provider = ''
  dialogForm.config_data = {}

  // 如果指定了默认类型，自动选择第一个对应提供商
  if (defaultType) {
    for (const [key, info] of Object.entries(providerFields.value)) {
      if (info.provider_type === defaultType) {
        dialogForm.provider = key
        initConfigData(key)
        break
      }
    }
  }

  dialogVisible.value = true
}

const openEditDialog = (config) => {
  isEdit.value = true
  dialogForm.id = config.id
  dialogForm.config_name = config.config_name
  dialogForm.provider = config.provider
  // 编辑时清空密钥让用户重新输入（因为返回的是掩码数据）
  dialogForm.config_data = {}
  const fields = providerFields.value[config.provider]?.fields || []
  for (const field of fields) {
    // model 等非敏感字段可以回填
    if (field.key === 'model') {
      dialogForm.config_data[field.key] = config.config_data[field.key] || field.default || ''
    } else {
      dialogForm.config_data[field.key] = ''
    }
  }
  dialogVisible.value = true
}

const handleProviderChange = (provider) => {
  initConfigData(provider)
}

const initConfigData = (provider) => {
  dialogForm.config_data = {}
  const fields = providerFields.value[provider]?.fields || []
  for (const field of fields) {
    dialogForm.config_data[field.key] = field.default || ''
  }
}

const handleSubmit = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid) => {
    if (!valid) return

    submitting.value = true
    try {
      if (isEdit.value) {
        const res = await configApi.updateApiConfig(dialogForm.id, {
          config_name: dialogForm.config_name,
          config_data: dialogForm.config_data
        })
        if (res.success) {
          ElMessage.success('配置更新成功')
          dialogVisible.value = false
          await loadConfigs()
        } else {
          ElMessage.error(res.error || '更新失败')
        }
      } else {
        const res = await configApi.createApiConfig({
          config_name: dialogForm.config_name,
          provider: dialogForm.provider,
          config_data: dialogForm.config_data
        })
        if (res.success) {
          ElMessage.success('配置创建成功')
          dialogVisible.value = false
          await loadConfigs()
        } else {
          ElMessage.error(res.error || '创建失败')
        }
      }
    } catch (error) {
      console.error('提交失败:', error)
      ElMessage.error('操作失败')
    } finally {
      submitting.value = false
    }
  })
}

const handleDelete = async (config) => {
  try {
    const res = await configApi.deleteApiConfig(config.id)
    if (res.success) {
      ElMessage.success('配置已删除')
      await loadConfigs()
    } else {
      ElMessage.error(res.error || '删除失败')
    }
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

const handleActivate = async (config) => {
  try {
    const res = await configApi.activateApiConfig(config.id)
    if (res.success) {
      ElMessage.success(`已切换为 "${config.config_name}"`)
      await loadConfigs()
    } else {
      ElMessage.error(res.error || '切换失败')
    }
  } catch (error) {
    ElMessage.error('切换失败')
  }
}

const handleDeactivate = async (config) => {
  try {
    const res = await configApi.deactivateApiConfig(config.id)
    if (res.success) {
      ElMessage.success(`已停用 "${config.config_name}"`)
      await loadConfigs()
    } else {
      ElMessage.error(res.error || '停用失败')
    }
  } catch (error) {
    ElMessage.error('停用失败')
  }
}

const handleToggleService = async (providerType, enabled) => {
  try {
    const res = await configApi.toggleServiceType(providerType, enabled)
    if (res.success) {
      ElMessage.success(res.message)
      await loadConfigs()
    } else {
      ElMessage.error(res.error || '操作失败')
    }
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleQuickSwitch = async (configId) => {
  try {
    const res = await configApi.activateApiConfig(configId)
    if (res.success) {
      ElMessage.success('已切换')
      await loadConfigs()
    } else {
      ElMessage.error(res.error || '切换失败')
    }
  } catch (error) {
    ElMessage.error('切换失败')
  }
}

const isServiceEnabled = (providerType) => {
  const configs = allConfigs.value.filter(c => c.provider_type === providerType)
  return configs.some(c => c.is_active)
}

const getActiveConfigId = (providerType) => {
  const active = allConfigs.value.find(c => c.provider_type === providerType && c.is_active)
  return active ? active.id : null
}

const getFieldLabel = (provider, fieldKey) => {
  const fields = providerFields.value[provider]?.fields || []
  const field = fields.find(f => f.key === fieldKey)
  return field?.label || fieldKey
}

const getProviderLabel = (provider) => {
  return providerFields.value[provider]?.label || provider
}

const formatDate = (isoString) => {
  if (!isoString) return ''
  const d = new Date(isoString)
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

// =====================================================
// 生命周期
// =====================================================
onMounted(() => {
  loadConfigs()
})
</script>

<style scoped>
.api-settings {
  padding: 24px;
  max-width: 960px;
  margin: 0 auto;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 24px;
}

.page-header h2 {
  margin: 0 0 4px;
  font-size: 20px;
  font-weight: 600;
}

.page-header .subtitle {
  margin: 0;
  color: #909399;
  font-size: 14px;
}

.section-card {
  margin-bottom: 20px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.section-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 15px;
}

.quick-switch {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px dashed #ebeef5;
}

.quick-switch-label {
  font-size: 13px;
  color: #606266;
  white-space: nowrap;
}

.section-icon {
  font-size: 20px;
}

.empty-state {
  padding: 20px 0;
}

/* 配置卡片列表 */
.config-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.config-card {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 16px;
  transition: all 0.3s;
}

.config-card:hover {
  border-color: #c0c4cc;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.config-card.active {
  border-color: #67c23a;
  background: #f0f9eb;
}

.config-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.config-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.config-name {
  font-weight: 600;
  font-size: 15px;
  color: #303133;
}

.config-actions {
  display: flex;
  gap: 8px;
}

.config-card-body {
  padding-left: 4px;
}

.config-field {
  display: flex;
  align-items: center;
  margin-bottom: 4px;
  font-size: 13px;
}

.field-label {
  color: #909399;
  min-width: 120px;
}

.field-value {
  color: #606266;
  font-family: 'Consolas', 'Monaco', monospace;
  word-break: break-all;
}

.config-meta {
  margin-top: 8px;
  font-size: 12px;
  color: #c0c4cc;
}

/* 使用说明 */
.tips-card {
  background: #fafafa;
}

.tips-content {
  padding: 8px 0;
}

.tip-item {
  position: relative;
  padding-left: 40px;
}

.tip-step {
  position: absolute;
  left: 0;
  top: 0;
  width: 28px;
  height: 28px;
  background: #409EFF;
  color: white;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 14px;
}

.tip-item h4 {
  margin: 0 0 8px;
  font-size: 14px;
  color: #303133;
}

.tip-item p {
  margin: 4px 0;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}

.tip-item ul {
  margin: 4px 0;
  padding-left: 20px;
}

.tip-item li {
  font-size: 13px;
  color: #606266;
  margin: 4px 0;
}

.tip-item a {
  color: #409EFF;
  text-decoration: none;
}

.tip-item a:hover {
  text-decoration: underline;
}

/* 对话框 */
:deep(.el-divider__text) {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  font-size: 14px;
}
</style>

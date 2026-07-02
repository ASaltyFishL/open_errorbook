<template>
  <div class="admin-page">
    <div class="page-header">
      <div class="page-header-main">
        <h2 class="page-title">错题管理</h2>
        <p class="page-desc">统一查看全站错题数据</p>
      </div>
    </div>

    <el-card shadow="never" class="panel-card">
      <div class="toolbar">
        <el-input
          v-model="keyword"
          placeholder="搜索题目或用户"
          clearable
          style="width: 260px"
          @keyup.enter="loadData"
          @clear="loadData"
        />
        <el-switch
          v-model="showArchived"
          active-text="显示归档"
          @change="handleArchiveFilterChange"
        />
        <el-button type="primary" @click="loadData">查询</el-button>
      </div>

      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="question" label="题目内容" min-width="320" show-overflow-tooltip />
        <el-table-column label="所属用户" width="160">
          <template #default="{ row }">
            {{ row.nickname || row.username || '—' }}
          </template>
        </el-table-column>
        <el-table-column label="标签" min-width="180">
          <template #default="{ row }">
            <el-tag v-for="tag in row.tags || []" :key="tag" size="small" style="margin-right: 6px">{{ tag }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间" width="180" />
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="warning" plain @click="handleToggleArchive(row)">
              {{ showArchived ? '取消归档' : '归档' }}
            </el-button>
            <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除这条错题？" @confirm="handleDelete(row)">
              <template #reference>
                <el-button size="small" type="danger" plain>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="total"
        layout="slot, prev, pager, next"
        style="margin-top: 12px; justify-content: flex-end"
        @current-change="loadData"
      >
        <span class="pagination-total">共计 {{ total }}</span>
      </el-pagination>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="720px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="题目内容">
          <el-input v-model="form.question" type="textarea" :rows="4" />
        </el-form-item>
        <el-form-item label="正确答案">
          <el-input v-model="form.correct_answer" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="错误答案">
          <el-input v-model="form.user_wrong_answer" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="题目解析">
          <el-input v-model="form.analysis" type="textarea" :rows="4" />
        </el-form-item>
        <el-form-item label="难度">
          <el-select v-model="form.difficulty" style="width: 100%">
            <el-option label="简单" value="easy" />
            <el-option label="中等" value="medium" />
            <el-option label="困难" value="hard" />
          </el-select>
        </el-form-item>
        <el-form-item label="标签">
          <el-select v-model="form.tags" multiple filterable allow-create default-first-option style="width: 100%">
            <el-option v-for="item in tagOptions" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi } from '@/api'

const loading = ref(false)
const keyword = ref('')
const showArchived = ref(false)
const page = ref(1)
const pageSize = 10
const total = ref(0)
const list = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('编辑错题')
const saving = ref(false)
const tagOptions = ref([])
const form = ref({
  id: null,
  question: '',
  correct_answer: '',
  user_wrong_answer: '',
  analysis: '',
  difficulty: 'medium',
  tags: [],
})

const loadData = async () => {
  loading.value = true
  try {
    const res = await adminApi.getMistakeOverview({
      keyword: keyword.value || undefined,
      is_archived: showArchived.value || undefined,
      page: page.value,
      page_size: pageSize,
    })
    if (res.success) {
      list.value = [...(res.items || [])].sort((a, b) => a.id - b.id)
      total.value = res.total || 0
    }
  } finally {
    loading.value = false
  }
}

const handleArchiveFilterChange = () => {
  page.value = 1
  loadData()
}

const loadTagOptions = async () => {
  const res = await adminApi.getTagOverview({})
  if (res.success) {
    tagOptions.value = (res.items || []).map(item => item.name)
  }
}

const openEditDialog = async (row) => {
  const res = await adminApi.getMistakeDetail(row.id)
  if (!res.success) return
  const detail = res.mistake || {}
  form.value = {
    id: detail.id,
    question: detail.question || '',
    correct_answer: detail.correct_answer || '',
    user_wrong_answer: detail.user_wrong_answer || '',
    analysis: detail.analysis || '',
    difficulty: detail.difficulty || 'medium',
    tags: detail.tags || [],
  }
  dialogVisible.value = true
}

const handleSave = async () => {
  if (!form.value.id) return
  saving.value = true
  try {
    const res = await adminApi.updateMistake(form.value.id, form.value)
    if (res.success) {
      ElMessage.success('错题已更新')
      dialogVisible.value = false
      loadData()
    }
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  const res = await adminApi.deleteMistake(row.id)
  if (res.success) {
    ElMessage.success('错题已删除')
    loadData()
  }
}

const handleToggleArchive = async (row) => {
  const actionText = showArchived.value ? '取消归档' : '归档'
  try {
    await ElMessageBox.confirm(`确定要${actionText}这条错题吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = showArchived.value
      ? await adminApi.unarchiveMistake(row.id)
      : await adminApi.archiveMistake(row.id)

    if (res?.success) {
      ElMessage.success(`${actionText}成功`)
      loadData()
    } else {
      ElMessage.error(res?.error || `${actionText}失败`)
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error(`${actionText}失败`)
    }
  }
}

onMounted(async () => {
  await Promise.all([loadData(), loadTagOptions()])
})
</script>

<style scoped>
.admin-page { padding: 4px 0; }
.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 18px;
}
.page-header-main {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.page-title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  line-height: 1.2;
  color: #1f2937;
}
.page-desc {
  margin: 0;
  color: #6b7280;
  font-size: 13px;
}
.panel-card { border-radius: 8px; }
.toolbar { display: flex; gap: 10px; margin-bottom: 16px; }
.pagination-total { margin-right: auto; color: #606266; font-size: 13px; }
</style>
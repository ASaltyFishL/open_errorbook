<template>
  <div class="admin-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">标签管理</h2>
        <p class="page-desc">区分系统标签与用户标签</p>
      </div>
    </div>

    <el-card shadow="never" class="panel-card">
      <div class="toolbar">
        <el-input
          v-model="keyword"
          clearable
          placeholder="搜索标签名 / 归属用户"
          style="width: 240px"
          @clear="handleSearch"
          @keyup.enter="handleSearch"
        />
        <el-select v-model="type" clearable placeholder="标签类型" style="width: 180px" @change="handleSearch">
          <el-option label="全部" value="" />
          <el-option label="custom" value="custom" />
          <el-option label="question_type" value="question_type" />
          <el-option label="error_reason" value="error_reason" />
        </el-select>
        <el-button @click="handleSearch">查询</el-button>
        <el-button type="primary" @click="openCreateDialog">新增标签</el-button>
      </div>

      <el-table :data="list" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="name" label="标签名称" min-width="180" />
        <el-table-column prop="type" label="类型" width="140" />
        <el-table-column prop="owner_name" label="归属" width="140" />
        <el-table-column label="来源" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_system ? 'info' : 'success'" size="small">{{ row.is_system ? '系统' : '用户' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="usage_count" label="使用次数" width="100" />
        <el-table-column prop="parent_name" label="父标签" min-width="160" />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEditDialog(row)">编辑</el-button>
            <el-popconfirm title="确定删除这个标签？" @confirm="handleDelete(row)">
              <template #reference>
                <el-button size="small" type="danger" plain>删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="pagination.page"
        :total="pagination.total"
        :page-size="pagination.page_size"
        layout="total, prev, pager, next"
        class="table-pagination"
        @current-change="loadData"
      />
    </el-card>

    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="520px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="form.type" style="width: 100%" @change="loadParentTags">
            <el-option label="custom" value="custom" />
            <el-option label="question_type" value="question_type" />
            <el-option label="error_reason" value="error_reason" />
          </el-select>
        </el-form-item>
        <el-form-item label="父标签">
          <el-select v-model="form.parent_id" clearable style="width: 100%">
            <el-option v-for="item in parentOptions" :key="item.id" :label="item.name" :value="item.id" />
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
import { ElMessage } from 'element-plus'
import { adminApi } from '@/api'

const loading = ref(false)
const type = ref('')
const keyword = ref('')
const list = ref([])
const dialogVisible = ref(false)
const dialogTitle = ref('新增标签')
const saving = ref(false)
const parentOptions = ref([])
const form = ref({ id: null, name: '', type: 'custom', parent_id: null })
const pagination = ref({ page: 1, page_size: 10, total: 0 })

const loadData = async () => {
  loading.value = true
  try {
    const res = await adminApi.getTagOverview({
      type: type.value || undefined,
      keyword: keyword.value || undefined,
      page: pagination.value.page,
      page_size: pagination.value.page_size,
    })
    if (res.success) {
      list.value = res.items || []
      pagination.value.total = res.total || 0
    }
  } finally {
    loading.value = false
  }
}

const loadParentTags = async () => {
  const res = await adminApi.getTagParents({ type: form.value.type || undefined })
  if (res.success) {
    parentOptions.value = res.tags || []
  }
}

const openCreateDialog = async () => {
  dialogTitle.value = '新增标签'
  form.value = { id: null, name: '', type: type.value || 'custom', parent_id: null }
  await loadParentTags()
  dialogVisible.value = true
}

const openEditDialog = async (row) => {
  dialogTitle.value = '编辑标签'
  form.value = { id: row.id, name: row.name, type: row.type, parent_id: row.parent_id || null }
  await loadParentTags()
  dialogVisible.value = true
}

const handleSave = async () => {
  saving.value = true
  try {
    const payload = { name: form.value.name, type: form.value.type, parent_id: form.value.parent_id }
    const res = form.value.id
      ? await adminApi.updateTag(form.value.id, payload)
      : await adminApi.createTag(payload)
    if (res.success) {
      ElMessage.success(form.value.id ? '标签已更新' : '标签已创建')
      dialogVisible.value = false
      loadData()
    }
  } finally {
    saving.value = false
  }
}

const handleDelete = async (row) => {
  const res = await adminApi.deleteTag(row.id)
  if (res.success) {
    ElMessage.success('标签已删除')
    if (list.value.length === 1 && pagination.value.page > 1) {
      pagination.value.page -= 1
    }
    loadData()
  }
}

const handleSearch = () => {
  pagination.value.page = 1
  loadData()
}

onMounted(loadData)
</script>

<style scoped>
.admin-page { padding: 4px 0; }
.page-header { margin-bottom: 16px; }
.page-title { margin: 0; font-size: 18px; }
.page-desc { margin: 6px 0 0; color: #909399; }
.panel-card { border-radius: 8px; }
.toolbar { display: flex; gap: 10px; margin-bottom: 16px; flex-wrap: wrap; }
.table-pagination { margin-top: 16px; justify-content: flex-end; }
</style>
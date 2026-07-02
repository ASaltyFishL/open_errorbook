<template>
  <div class="admin-users">
    <div class="page-header">
      <div class="header-copy">
        <h2 class="page-title">用户管理</h2>
        <p class="page-desc">统一处理账号、角色与状态</p>
      </div>
      <div class="header-actions">
        <el-button class="ghost-btn" @click="openResetDialog">密码重置审批</el-button>
        <el-button type="primary" :icon="Plus" @click="openCreateDialog">新增用户</el-button>
      </div>
    </div>

    <!-- 搜索栏 -->
    <el-card class="search-card" shadow="never">
      <el-row :gutter="12" align="middle">
        <el-col :span="6" :md="6" :sm="12" :xs="24">
          <el-input v-model="search.keyword" placeholder="搜索账号/昵称/邮箱" clearable @clear="loadUsers" @keyup.enter="loadUsers">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-col>
        <el-col :span="4" :md="4" :sm="6" :xs="12">
          <el-select v-model="search.role" placeholder="角色筛选" clearable @change="loadUsers">
            <el-option label="普通用户" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-col>
        <el-col :span="4" :md="4" :sm="6" :xs="12">
          <el-select v-model="search.status" placeholder="状态筛选" clearable @change="loadUsers">
            <el-option label="启用" value="active" />
            <el-option label="禁用" value="inactive" />
          </el-select>
        </el-col>
        <el-col :span="4" :md="4" :sm="6" :xs="12">
          <div class="search-actions">
            <el-button type="primary" @click="loadUsers">搜索</el-button>
            <el-button @click="resetSearch">重置</el-button>
          </div>
        </el-col>
      </el-row>
    </el-card>

    <!-- 用户表格 -->
    <el-card shadow="never" class="table-card">
      <el-table :data="users" v-loading="loading" stripe class="user-table">
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="username" label="账号" width="120" />
        <el-table-column prop="nickname" label="昵称" />
        <el-table-column prop="email" label="邮箱" />
        <el-table-column label="角色" width="90">
          <template #default="{ row }">
            <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">
              {{ row.role === 'admin' ? '管理员' : '普通用户' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="88">
          <template #default="{ row }">
            <el-switch
              v-model="row.is_active"
              :before-change="() => confirmToggleStatus(row)"
              active-color="#67C23A"
              inactive-color="#F56C6C"
            />
          </template>
        </el-table-column>
        <el-table-column label="状态管理" width="110">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'" size="small" effect="light">
              {{ row.is_active ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="160">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <div class="row-actions">
              <el-button link type="primary" @click="router.push(`/admin/users/${row.id}`)">详情</el-button>
              <el-button link type="warning" @click="openEditDialog(row)">编辑</el-button>
              <el-popconfirm
                :title="`确定删除用户「${row.username}」？`"
                @confirm="handleDelete(row.id)"
              >
                <template #reference>
                  <el-button link type="danger">删除</el-button>
                </template>
              </el-popconfirm>
            </div>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="pagination.page"
        :total="pagination.total"
        :page-size="10"
        layout="slot, prev, pager, next"
        style="margin-top:12px;justify-content:flex-end"
        @current-change="loadUsers"
      >
        <span class="pagination-total">共计 {{ pagination.total }}</span>
      </el-pagination>
    </el-card>

    <!-- 新增/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="editingUser ? '编辑用户' : '新增用户'" width="400px">
      <el-form :model="editForm" :rules="editRules" ref="editFormRef" label-width="80px">
        <el-form-item label="账号" prop="username">
          <el-input v-model="editForm.username" :disabled="!!editingUser" />
        </el-form-item>
        <el-form-item label="昵称" prop="nickname">
          <el-input v-model="editForm.nickname" />
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="editForm.email" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="editForm.role">
            <el-option label="普通用户" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item label="密码" prop="password" v-if="!editingUser">
          <el-input v-model="editForm.password" type="password" show-password />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="resetDialogVisible" title="密码重置审批" width="760px">
      <div style="display:flex;gap:10px;align-items:center;margin-bottom:12px">
        <el-select v-model="resetFilter.status" style="width:160px" @change="loadResetRequests">
          <el-option label="待审批" value="pending" />
          <el-option label="已通过" value="approved" />
          <el-option label="已驳回" value="rejected" />
          <el-option label="全部" value="" />
        </el-select>
        <el-input v-model="resetFilter.keyword" placeholder="搜索账号/邮箱" clearable @keyup.enter="loadResetRequests" @clear="loadResetRequests" />
        <el-button @click="loadResetRequests">查询</el-button>
      </div>

      <el-table :data="resetRequests" v-loading="resetLoading" stripe>
        <el-table-column prop="username" label="用户名" width="120" />
        <el-table-column prop="email" label="邮箱" min-width="180" />
        <el-table-column prop="reason" label="申请说明" min-width="180" />
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'pending' ? 'warning' : row.status === 'approved' ? 'success' : 'info'" size="small">
              {{ row.status === 'pending' ? '待审批' : row.status === 'approved' ? '已通过' : '已驳回' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="requested_at" label="申请时间" width="160">
          <template #default="{ row }">{{ formatTime(row.requested_at) }}</template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button link type="success" :disabled="row.status !== 'pending'" @click="reviewReset(row, 'approve')">通过</el-button>
            <el-button link type="danger" :disabled="row.status !== 'pending'" @click="reviewReset(row, 'reject')">驳回</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { adminApi } from '@/api'

const router = useRouter()
const loading = ref(false)
const saving = ref(false)
const users = ref([])
const dialogVisible = ref(false)
const editingUser = ref(null)
const editFormRef = ref(null)
const resetDialogVisible = ref(false)
const resetLoading = ref(false)
const resetRequests = ref([])
const resetFilter = ref({ status: 'pending', keyword: '' })

const search = ref({ keyword: '', role: '', status: '' })
const pagination = ref({ page: 1, per_page: 10, total: 0 })

const editForm = ref({ username: '', nickname: '', email: '', role: 'user', password: '' })
const editRules = {
  username: [{ required: true, message: '账号不能为空', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }]
}

const formatTime = (t) => t ? new Date(t).toLocaleString('zh-CN', { hour12: false }) : '—'

const loadUsers = async () => {
  loading.value = true
  try {
    const params = {
      page: pagination.value.page,
      page_size: pagination.value.per_page,
      keyword: search.value.keyword || undefined
    }
    const res = await adminApi.listUsers(params)
    if (res.success) {
      let list = [...(res.users || [])].sort((a, b) => a.id - b.id)
      // 前端筛选角色和状态
      if (search.value.role) list = list.filter(u => u.role === search.value.role)
      if (search.value.status === 'active') list = list.filter(u => u.is_active)
      if (search.value.status === 'inactive') list = list.filter(u => !u.is_active)
      users.value = list
      pagination.value.total = res.total || list.length
    }
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  search.value = { keyword: '', role: '', status: '' }
  loadUsers()
}

const confirmToggleStatus = async (row) => {
  const action = row.is_active ? '禁用' : '启用'
  await ElMessageBox.confirm(`确定${action}用户「${row.username}」？`, '确认操作', { type: 'warning' })
  const res = await adminApi.setUserStatus(row.id, !row.is_active)
  if (res.success) {
    ElMessage.success(`已${action}`)
    return true
  } else {
    ElMessage.error(res.error || '操作失败')
    return false
  }
}

const handleDelete = async (id) => {
  const res = await adminApi.deleteUser(id)
  if (res.success) { ElMessage.success('删除成功'); loadUsers() }
  else ElMessage.error(res.error || '删除失败')
}

const openCreateDialog = () => {
  editingUser.value = null
  editForm.value = { username: '', nickname: '', email: '', role: 'user', password: '' }
  dialogVisible.value = true
}

const openEditDialog = (row) => {
  editingUser.value = row
  editForm.value = { username: row.username, nickname: row.nickname || '', email: row.email || '', role: row.role, password: '' }
  dialogVisible.value = true
}

const handleSave = async () => {
  const valid = await editFormRef.value?.validate().catch(() => false)
  if (!valid) return
  saving.value = true
  try {
    let res
    if (editingUser.value) {
      const payload = { nickname: editForm.value.nickname, email: editForm.value.email }
      res = await adminApi.updateUser(editingUser.value.id, payload)
      if (res.success && editForm.value.role !== editingUser.value.role) {
        await adminApi.setUserRole(editingUser.value.id, editForm.value.role)
      }
    } else {
      res = await adminApi.createUser(editForm.value)
    }
    if (res.success) {
      ElMessage.success(editingUser.value ? '保存成功' : '创建成功')
      dialogVisible.value = false
      loadUsers()
    } else {
      ElMessage.error(res.message || '操作失败')
    }
  } finally {
    saving.value = false
  }
}

const openResetDialog = () => {
  resetDialogVisible.value = true
  loadResetRequests()
}

const loadResetRequests = async () => {
  resetLoading.value = true
  try {
    const params = {
      status: resetFilter.value.status || undefined,
      keyword: resetFilter.value.keyword || undefined,
      page: 1,
      page_size: 50,
    }
    const res = await adminApi.listPasswordResetRequests(params)
    if (res?.success) {
      resetRequests.value = res.requests || []
    } else {
      ElMessage.error(res?.error || '加载审批列表失败')
    }
  } finally {
    resetLoading.value = false
  }
}

const reviewReset = async (row, action) => {
  const isApprove = action === 'approve'
  const note = await ElMessageBox.prompt(
    isApprove ? '可选填写审批备注（如：电话核验）' : '请填写驳回原因',
    isApprove ? '通过申请' : '驳回申请',
    {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      inputPlaceholder: isApprove ? '备注（可选）' : '驳回原因（建议填写）',
      inputValue: '',
    }
  ).catch(() => null)
  if (!note) return

  const res = await adminApi.reviewPasswordResetRequest(row.id, {
    action,
    review_note: note.value || undefined,
  })

  if (!res?.success) {
    ElMessage.error(res?.error || '审批失败')
    return
  }

  if (res.temp_password) {
    await ElMessageBox.alert(`已重置为默认密码：${res.temp_password}`, '审批成功', {
      confirmButtonText: '已记录',
      type: 'success',
    })
  } else {
    ElMessage.success(res.message || '已驳回')
  }

  loadResetRequests()
}

onMounted(loadUsers)
</script>

<style scoped>
.admin-users { padding: 8px 0 4px; }

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 18px;
}

.header-copy {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.page-title {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
  color: #1f2937;
}

.page-desc {
  margin: 0;
  color: #6b7280;
  font-size: 13px;
}

.header-actions {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.ghost-btn {
  background: #fff;
  border-color: #d7dce5;
  color: #374151;
}

.search-card,
.table-card {
  border-radius: 14px;
  border: 1px solid #e6e9f0;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.04);
}

.table-card {
  margin-top: 14px;
}

.search-actions {
  display: flex;
  gap: 10px;
}

.user-table :deep(.el-table__header th) {
  background: #f8fafc;
  color: #334155;
  font-weight: 700;
}

.user-table :deep(.el-table__row) {
  transition: background-color 0.24s ease;
}

.user-table :deep(.el-table__row:hover > td) {
  background: #f7faf7 !important;
}

.row-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.pagination-total {
  margin-right: auto;
  color: #606266;
  font-size: 13px;
}

@media (max-width: 992px) {
  .page-header {
    flex-direction: column;
    align-items: stretch;
  }

  .header-actions {
    width: 100%;
  }

  .search-actions {
    width: 100%;
  }
}

@media (max-width: 768px) {
  .row-actions {
    gap: 8px;
  }
}
</style>
